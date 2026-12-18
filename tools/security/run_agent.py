#!/usr/bin/env python3
"""Guarded launcher for Claude Code agent runs (KUEPER-SEC-0001, gates 4 and 5).

Used as the only way to start a model agent from scheduled workflows and from the
agent workers, instead of `claude -p --dangerously-skip-permissions`:

    python3 tools/security/run_agent.py --tools local|web [prompt words...]

The prompt is read from the remaining argv words if given, otherwise from stdin.
The calling process may hold any secrets; this wrapper decides what the model
process gets. Enforced here, independent of the caller:

  * Environment: an explicit list of single variable names (no prefix groups,
    no NODE_OPTIONS, no GH_TOKEN/KUEPER_*/SUPABASE_*/...). HOME and TMPDIR are
    fresh private temp directories, so no user-level settings, hooks, tokens
    or caches of the caller are visible.
  * Git credentials: before the run, the origin URL is stripped of embedded
    credentials and `http.*.extraheader` entries are removed from the local
    config (values are only kept in this process' memory); the whole `.git`
    directory is then moved out of the working tree into a private 0700 stash
    and moved back (with the credentials) in `finally`, also on SIGTERM/SIGINT.
  * Project-side agent configuration is not loaded: `--setting-sources user`
    (empty private HOME => no settings, hooks, plugins), `--strict-mcp-config`
    (no .mcp.json), `--disable-slash-commands` (no project skills/commands),
    CLAUDE_CODE_DISABLE_CLAUDE_MDS=1 (no CLAUDE.md files).
  * Tools: explicit allowlist (Read/Write/Edit/Glob/Grep, optionally WebSearch/
    WebFetch), Bash and NotebookEdit denied, reading `.git` denied, permission
    mode `acceptEdits`. `--dangerously-skip-permissions` is never used.
  * After the run, any change to protected paths (CI workflows, agent/editor
    configuration, hooks, this directory) is reverted and the run fails with
    exit code 3, so a prompt-injected agent cannot smuggle workflow or hook
    changes into the commit the calling script is about to push.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

# Explicit single variables. Never prefixes, never NODE_OPTIONS / LD_* / GIT_*.
ENV_ALLOWLIST = (
    "PATH", "LANG", "LC_ALL", "TZ",
    "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
    "https_proxy", "http_proxy", "no_proxy",
    # model endpoint configuration (DeepSeek via Anthropic-compatible API)
    "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_EFFORT_LEVEL",
)
# Set by the wrapper itself; never taken from the caller.
FORCED_ENV = {
    "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
    "DISABLE_AUTOUPDATER": "1",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
}
LOCAL_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep")
WEB_TOOLS = LOCAL_TOOLS + ("WebSearch", "WebFetch")
DENIED_TOOLS = ("Bash", "NotebookEdit", "Read(**/.git/**)", "Edit(**/.git/**)", "Write(**/.git/**)")
PROTECTED_PREFIXES = (
    ".github/", ".claude/", ".cursor/", ".vscode/", ".gemini/", ".husky/", ".githooks/",
    "tools/security/", ".mcp.json", ".gitmodules", ".gitattributes", ".npmrc",
)
CRED_URL = re.compile(r"^(https?://)[^/@\s]+@")
CRED_ANYWHERE = re.compile(r"(?i)://[^/\s@]+@|extraheader|authorization")
EXIT_PROTECTED_PATH = 3
EXIT_ISOLATION_FAILED = 4  # could not isolate or restore git state
EXIT_GIT_CHECK_FAILED = 5  # git could not tell us whether protected paths changed


class GuardError(Exception):
    exit_code = EXIT_ISOLATION_FAILED


class GitCheckError(GuardError):
    exit_code = EXIT_GIT_CHECK_FAILED


def agent_env(source: dict[str, str] | None = None) -> dict[str, str]:
    src = os.environ if source is None else source
    env = {k: v for k, v in src.items() if k in ENV_ALLOWLIST}
    env.update(FORCED_ENV)
    return env


def build_command(tools: str, binary: str = "claude") -> list[str]:
    if tools not in ("local", "web"):
        raise ValueError(f"unknown tool set: {tools}")
    allowed = LOCAL_TOOLS if tools == "local" else WEB_TOOLS
    return [
        binary, "-p",
        "--permission-mode", "acceptEdits",
        "--setting-sources", "user",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--allowedTools", ",".join(allowed),
        "--disallowedTools", ",".join(DENIED_TOOLS),
    ]


def _git(cwd: Path, *args: str, strip: bool = True) -> str | None:
    cp = subprocess.run(["git", *args], cwd=str(cwd), text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if cp.returncode != 0:
        return None
    return cp.stdout.strip() if strip else cp.stdout


def _git_checked(cwd: Path, *args: str, strip: bool = True) -> str:
    out = _git(cwd, *args, strip=strip)
    if out is None:
        raise GitCheckError(f"git {' '.join(args[:2])} failed in {cwd}")
    return out


def _protected(path: str) -> bool:
    return any(path == p.rstrip("/") or path.startswith(p) for p in PROTECTED_PREFIXES)


def protected_dirty(cwd: Path) -> list[str]:
    """Paths under protection that differ from HEAD. Raises GitCheckError if git cannot answer."""
    status = _git_checked(cwd, "status", "--porcelain", "--untracked-files=all", "-z", strip=False)
    entries = status.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(entries):
        e = entries[i]
        i += 1
        if len(e) < 4:
            continue
        paths.append(e[3:])
        if e[0] in "RC":  # rename/copy entries carry the origin path as an extra field
            if i < len(entries) and entries[i]:
                paths.append(entries[i])
            i += 1
    return sorted({p for p in paths if _protected(p)})


class GitIsolation:
    """Remove git credentials from the agent's reach and put them back afterwards."""

    def __init__(self, cwd: Path):
        self.cwd = cwd
        self.original_url: str | None = None
        self.extraheaders: list[tuple[str, str]] = []
        self.stash: Path | None = None
        self.moved = False

    def __enter__(self) -> "GitIsolation":
        git_dir = self.cwd / ".git"
        if not git_dir.is_dir() or git_dir.is_symlink():
            raise GuardError(".git is missing or not a plain directory; refusing to run an agent here")
        url = _git_checked(self.cwd, "remote", "get-url", "origin")
        if CRED_URL.match(url):
            _git_checked(self.cwd, "remote", "set-url", "origin", CRED_URL.sub(r"\1", url))
            self.original_url = url  # only after the strip succeeded; nothing to restore otherwise
        listing = _git(self.cwd, "config", "--local", "--get-regexp", r"^http\..*extraheader$") or ""
        found: list[tuple[str, str]] = []
        for line in listing.splitlines():
            key, _, value = line.partition(" ")
            found.append((key, value))
        for key in dict.fromkeys(k for k, _ in found):  # each key once; --unset-all drops all of its values
            _git_checked(self.cwd, "config", "--local", "--unset-all", key)
            # only entries that were really removed are restored later (no duplicates after a partial failure)
            self.extraheaders.extend((k, v) for k, v in found if k == key)
        # verify: nothing credential-like may remain anywhere in the local config
        leftovers = CRED_ANYWHERE.findall((git_dir / "config").read_text(errors="replace"))
        if leftovers:
            raise GuardError("credential-like entries remain in .git/config after stripping; refusing to run")
        self.stash = Path(tempfile.mkdtemp(prefix="kueper-gitstash-"))
        os.chmod(self.stash, 0o700)
        shutil.move(str(git_dir), str(self.stash / ".git"))
        self.moved = True
        return self

    def __exit__(self, *exc) -> None:
        problems: list[str] = []
        if self.moved and self.stash is not None:
            target = self.cwd / ".git"
            try:
                if target.exists() or target.is_symlink():  # the agent must not leave its own .git behind
                    shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()
                shutil.move(str(self.stash / ".git"), str(target))
            except Exception as e:  # noqa: BLE001
                problems.append(f"could not move .git back: {e!r} (stash kept at {self.stash})")
            else:
                self.moved = False
        if self.moved is False and (self.original_url or self.extraheaders or self.stash is not None):
            try:
                if self.original_url:
                    _git_checked(self.cwd, "remote", "set-url", "origin", self.original_url)
                    if _git_checked(self.cwd, "remote", "get-url", "origin") != self.original_url:
                        problems.append("origin URL not restored")
                for key, value in self.extraheaders:
                    present = _git(self.cwd, "config", "--local", "--get-all", key) or ""
                    if value not in present.splitlines():  # idempotent: never add a value twice
                        _git_checked(self.cwd, "config", "--local", "--add", key, value)
                if self.extraheaders:
                    have = _git_checked(self.cwd, "config", "--local", "--get-regexp", r"^http\..*extraheader$").splitlines()
                    for key, value in self.extraheaders:
                        if have.count(f"{key} {value}") != 1:
                            problems.append(f"{key} not restored exactly once")
            except GuardError as e:
                problems.append(str(e))
            if not problems and self.stash is not None:
                shutil.rmtree(self.stash, ignore_errors=True)
        if problems:
            raise GuardError("; ".join(problems))


def revert_protected_changes(cwd: Path) -> list[str]:
    """Revert modifications of protected paths and verify it worked; return what was changed.

    Raises GitCheckError if git cannot report status, GuardError if reverting did not take effect."""
    changed = protected_dirty(cwd)
    if changed:
        tracked, untracked = [], []
        for p in changed:
            (tracked if _git(cwd, "ls-files", "--error-unmatch", "--", p) is not None else untracked).append(p)
        if tracked:
            _git(cwd, "restore", "--source=HEAD", "--staged", "--worktree", "--", *tracked)
        if untracked:
            _git(cwd, "clean", "-fdx", "--", *untracked)
            for p in untracked:  # drop now-empty parent directories (e.g. .github/workflows)
                try:
                    os.removedirs((cwd / p).parent)
                except OSError:
                    pass
        left = protected_dirty(cwd)
        if left:
            raise GuardError("protected paths could not be reverted: " + ", ".join(left))
    return changed


def _raise_exit(signum, _frame):  # turn termination into an exception so `finally` blocks run
    raise SystemExit(128 + signum)


def main(argv: list[str] | None = None, runner=subprocess.run) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True, choices=("local", "web"))
    ap.add_argument("--allow-no-git", action="store_true",
                    help="tests/local use only: run in a directory without .git (no credential or protected-path checks). Workers never pass this.")
    ap.add_argument("prompt", nargs="*")
    args = ap.parse_args(argv)
    prompt = " ".join(args.prompt) if args.prompt else sys.stdin.read()
    cwd = Path.cwd()
    binary = shutil.which("claude")
    if not binary:
        print("run_agent: claude executable not found on PATH", file=sys.stderr)
        return 127
    old_handlers = {s_: signal.signal(s_, _raise_exit) for s_ in (signal.SIGTERM, signal.SIGINT)}
    private = Path(tempfile.mkdtemp(prefix="kueper-agent-home-"))
    os.chmod(private, 0o700)
    (private / "home").mkdir()
    (private / "tmp").mkdir()
    env = agent_env()
    env["HOME"] = str(private / "home")
    env["TMPDIR"] = str(private / "tmp")
    is_repo = (cwd / ".git").exists() or (cwd / ".git").is_symlink()
    if not is_repo and not args.allow_no_git:
        print("run_agent: no .git in the working directory; refusing to run (use --allow-no-git only for git-free test runs)",
              file=sys.stderr)
        shutil.rmtree(private, ignore_errors=True)
        for s_, h in old_handlers.items():
            signal.signal(s_, h)
        return EXIT_ISOLATION_FAILED
    rc: int | BaseException = 1
    pending: BaseException | None = None
    try:
        if is_repo:  # fail closed: git must be able to answer before the agent starts
            before = protected_dirty(cwd)
            if before:
                raise GuardError("protected paths already modified before the run: " + ", ".join(before))
        isolation = GitIsolation(cwd)
        try:
            if is_repo:
                isolation.__enter__()
            cp = runner(build_command(args.tools, binary), input=prompt, cwd=str(cwd), env=env, text=True)
            rc = cp.returncode
        except BaseException as e:  # incl. SystemExit from SIGTERM/SIGINT: cleanup below must still run
            pending = e
        finally:
            for s_ in old_handlers:  # nothing may interrupt restore and verification
                signal.signal(s_, signal.SIG_IGN)
            try:
                isolation.__exit__(None, None, None)
            except GuardError as e:
                print(f"run_agent: git state restore FAILED: {e}", file=sys.stderr)
                return e.exit_code
    except GuardError as e:
        print(f"run_agent: aborted: {e}", file=sys.stderr)
        return e.exit_code
    finally:
        for s_ in old_handlers:
            signal.signal(s_, signal.SIG_IGN)
        shutil.rmtree(private, ignore_errors=True)
    try:
        if is_repo:  # always runs after the agent: normal exit, agent failure, exception, signal
            changed = revert_protected_changes(cwd)
            if changed:
                print("run_agent: protected paths were modified by the agent and have been reverted: "
                      + ", ".join(changed), file=sys.stderr)
                return EXIT_PROTECTED_PATH
    except GuardError as e:
        print(f"run_agent: protected-path check FAILED: {e}", file=sys.stderr)
        return e.exit_code
    finally:
        shutil.rmtree(private, ignore_errors=True)
        for s_, h in old_handlers.items():
            signal.signal(s_, h)
    if isinstance(pending, GuardError):
        print(f"run_agent: aborted before the agent started: {pending}", file=sys.stderr)
        return pending.exit_code
    if pending is not None:
        raise pending
    return rc  # type: ignore[return-value]


if __name__ == "__main__":
    sys.exit(main())
