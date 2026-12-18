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
EXIT_PROTECTED_PATH = 3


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
        if not git_dir.exists():
            return self
        url = _git(self.cwd, "remote", "get-url", "origin")
        if url and CRED_URL.match(url):
            self.original_url = url
            _git(self.cwd, "remote", "set-url", "origin", CRED_URL.sub(r"\1", url))
        listing = _git(self.cwd, "config", "--local", "--get-regexp", r"^http\..*extraheader$") or ""
        for line in listing.splitlines():
            key, _, value = line.partition(" ")
            self.extraheaders.append((key, value))
        for key, _ in self.extraheaders:
            _git(self.cwd, "config", "--local", "--unset-all", key)
        self.stash = Path(tempfile.mkdtemp(prefix="kueper-gitstash-"))
        os.chmod(self.stash, 0o700)
        shutil.move(str(git_dir), str(self.stash / ".git"))
        self.moved = True
        return self

    def __exit__(self, *exc) -> None:
        if self.moved and self.stash is not None:
            target = self.cwd / ".git"
            if target.exists():  # the agent must not have created one; never merge into it
                shutil.rmtree(target, ignore_errors=True) if target.is_dir() else target.unlink()
            shutil.move(str(self.stash / ".git"), str(target))
        if self.stash is not None:
            shutil.rmtree(self.stash, ignore_errors=True)
        if self.moved or self.original_url or self.extraheaders:
            if self.original_url:
                _git(self.cwd, "remote", "set-url", "origin", self.original_url)
            for key, value in self.extraheaders:
                _git(self.cwd, "config", "--local", "--add", key, value)


def revert_protected_changes(cwd: Path) -> list[str]:
    """Revert modifications of protected paths; return the paths that were changed."""
    status = _git(cwd, "status", "--porcelain", "--untracked-files=all", "-z", strip=False) or ""
    changed: list[str] = []
    for entry in status.split("\0"):
        if len(entry) < 4:
            continue
        path = entry[3:]
        if any(path == p.rstrip("/") or path.startswith(p) for p in PROTECTED_PREFIXES):
            changed.append(path)
    if changed:
        tracked = [p for p in changed if _git(cwd, "ls-files", "--error-unmatch", "--", p) is not None]
        if tracked:
            _git(cwd, "restore", "--source=HEAD", "--staged", "--worktree", "--", *tracked)
        untracked = [p for p in changed if p not in tracked]
        if untracked:
            _git(cwd, "clean", "-fdx", "--", *untracked)
            for p in untracked:  # drop now-empty parent directories (e.g. .github/workflows)
                try:
                    os.removedirs((cwd / p).parent)
                except OSError:
                    pass
    return changed


def _raise_exit(signum, _frame):  # turn termination into an exception so `finally` blocks run
    raise SystemExit(128 + signum)


def main(argv: list[str] | None = None, runner=subprocess.run) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True, choices=("local", "web"))
    ap.add_argument("prompt", nargs="*")
    args = ap.parse_args(argv)
    prompt = " ".join(args.prompt) if args.prompt else sys.stdin.read()
    cwd = Path.cwd()
    binary = shutil.which("claude")
    if not binary:
        print("run_agent: claude executable not found on PATH", file=sys.stderr)
        return 127
    signal.signal(signal.SIGTERM, _raise_exit)
    signal.signal(signal.SIGINT, _raise_exit)
    private = Path(tempfile.mkdtemp(prefix="kueper-agent-home-"))
    os.chmod(private, 0o700)
    (private / "home").mkdir()
    (private / "tmp").mkdir()
    env = agent_env()
    env["HOME"] = str(private / "home")
    env["TMPDIR"] = str(private / "tmp")
    try:
        with GitIsolation(cwd):
            cp = runner(build_command(args.tools, binary), input=prompt, cwd=str(cwd), env=env, text=True)
        rc = cp.returncode
        changed = revert_protected_changes(cwd)
        if changed:
            print("run_agent: protected paths were modified by the agent and have been reverted: "
                  + ", ".join(changed), file=sys.stderr)
            return EXIT_PROTECTED_PATH
        return rc
    finally:
        shutil.rmtree(private, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
