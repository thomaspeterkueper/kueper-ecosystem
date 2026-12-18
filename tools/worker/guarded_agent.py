"""Single entry point for starting a model agent from the V7 workers (KUEPER-SEC-0001).

Replaces the former direct call `claude -p --dangerously-skip-permissions <prompt>` with an
inherited full environment. The worker process itself may hold Supabase/GitHub/provider
secrets; the agent process is started only through tools/security/run_agent.py, which
filters the environment to explicit model-endpoint variables, isolates git credentials,
disables project-side agent configuration and hooks, and denies Bash.

The agent has no shell: tests, builds and lint are not run by the agent. The calling
worker's PR (and its CI) is the verification step.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

WRAPPER = Path(__file__).resolve().parents[1] / "security" / "run_agent.py"
NO_SHELL_NOTICE = "You have no shell: do not try to run tests, builds or linters; the pull request's CI verifies your change."


def run_agent(prompt: str, root: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(WRAPPER), "--tools", "local"],
        input=prompt, cwd=str(root), env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
