#!/usr/bin/env python3
"""Guarded launcher for Claude Code agent runs (KUEPER-SEC-0001, gate 4).

Used as the agent command in scheduled workflows instead of
`claude -p --dangerously-skip-permissions`:

    python3 tools/security/run_agent.py --tools local|web [prompt words...]

What it enforces, independent of the calling script:
  * environment allowlist: no KUEPER_BOT_TOKEN, SUPABASE_*, GH_TOKEN, ... reach the model process;
    only generic variables plus ANTHROPIC_* / CLAUDE_CODE_* (model endpoint configuration)
  * the working clone's git remote URL is stripped of embedded credentials while the agent runs
    and restored afterwards (the calling script still needs it to push)
  * explicit tool allowlist, Bash disallowed, no permission bypass
The prompt is read from the remaining argv words if given, otherwise from stdin.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ENV_ALLOWLIST = (
    "PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TZ", "NODE_OPTIONS",
    "SSL_CERT_FILE", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
)
ENV_PREFIXES = ("ANTHROPIC_", "CLAUDE_CODE_")
LOCAL_TOOLS = ("Read", "Write", "Edit", "Glob", "Grep")
WEB_TOOLS = LOCAL_TOOLS + ("WebSearch", "WebFetch")
DENIED_TOOLS = ("Bash", "NotebookEdit")
CRED_URL = re.compile(r"^(https?://)[^/@\s]+@")


def agent_env(source: dict[str, str] | None = None) -> dict[str, str]:
    src = os.environ if source is None else source
    return {k: v for k, v in src.items() if k in ENV_ALLOWLIST or k.startswith(ENV_PREFIXES)}


def build_command(tools: str) -> list[str]:
    if tools not in ("local", "web"):
        raise ValueError(f"unknown tool set: {tools}")
    allowed = LOCAL_TOOLS if tools == "local" else WEB_TOOLS
    return [
        "claude", "-p",
        "--permission-mode", "acceptEdits",
        "--allowedTools", ",".join(allowed),
        "--disallowedTools", ",".join(DENIED_TOOLS),
    ]


def _git(cwd: Path, *args: str) -> str | None:
    cp = subprocess.run(["git", *args], cwd=str(cwd), text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return cp.stdout.strip() if cp.returncode == 0 else None


def strip_remote_credentials(cwd: Path) -> str | None:
    """Return the original origin URL if it carried credentials (and replace it with a clean one)."""
    url = _git(cwd, "remote", "get-url", "origin")
    if url and CRED_URL.match(url):
        _git(cwd, "remote", "set-url", "origin", CRED_URL.sub(r"\1", url))
        return url
    return None


def restore_remote(cwd: Path, original: str | None) -> None:
    if original:
        _git(cwd, "remote", "set-url", "origin", original)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True, choices=("local", "web"))
    ap.add_argument("prompt", nargs="*")
    args = ap.parse_args(argv)
    prompt = " ".join(args.prompt) if args.prompt else sys.stdin.read()
    cwd = Path.cwd()
    original = strip_remote_credentials(cwd)
    try:
        cp = subprocess.run(build_command(args.tools), input=prompt, cwd=str(cwd), env=agent_env(), text=True)
        return cp.returncode
    finally:
        restore_remote(cwd, original)


if __name__ == "__main__":
    sys.exit(main())
