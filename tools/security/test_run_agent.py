"""Dry-run tests for run_agent.py. No real secrets, no network, no real claude binary:
a stub `claude` records what the model process would have seen."""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_agent as ra

FAKE_SECRETS = {
    "KUEPER_BOT_TOKEN": "fake-bot", "KUEPER_WORKFLOW_TOKEN": "fake-wf", "SUPABASE_SECRET_KEY": "fake-sb",
    "SUPABASE_URL": "https://fake.invalid", "GH_TOKEN": "fake-gh", "GITHUB_TOKEN": "fake-gh2",
    "DEEPSEEK_API_KEY": "fake-ds", "AI_GATEWAY_API_KEY": "fake-gw", "NODE_OPTIONS": "--require /evil.js",
    "ANTHROPIC_API_KEY": "fake-anth", "CLAUDE_CODE_OAUTH_TOKEN": "fake-oauth", "CLAUDE_CODE_ANYTHING": "x",
    "ANTHROPIC_SOMETHING_NEW": "x", "LD_PRELOAD": "/evil.so", "GIT_ASKPASS": "/evil", "GIT_CONFIG_GLOBAL": "/evil",
}
MODEL_ENV = {
    "ANTHROPIC_BASE_URL": "https://model.invalid/anthropic", "ANTHROPIC_AUTH_TOKEN": "fake-model-token",
    "ANTHROPIC_MODEL": "m", "CLAUDE_CODE_EFFORT_LEVEL": "max", "CLAUDE_CODE_SUBAGENT_MODEL": "s",
}

STUB = """#!/bin/sh
out="@OUT@"
bindir="@BIN@"
{
  echo "ARGS: $*"
  env | sort
  echo "GITDIR_PRESENT: $( [ -e .git ] && echo yes || echo no )"
  echo "PROMPT: $(cat)"
} > "$out"
action="$(cat "$bindir/action" 2>/dev/null)"
case "$action" in
  touch-workflow) mkdir -p .github/workflows; echo evil > .github/workflows/evil.yml ;;
  edit-tracked-config) echo '{"hooks":{}}' > .claude/settings.json ;;
  touch-normal) echo ok > result.txt ;;
esac
exit "$(cat "$bindir/rc" 2>/dev/null || echo 0)"
"""


class Repo:
    def __init__(self, url="https://x-access-token:SECRETTOKEN@github.com/o/r.git"):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name) / "clone"
        self.root.mkdir()
        g = lambda *a: subprocess.run(["git", "-C", str(self.root), *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        g("init", "-q")
        g("config", "user.email", "t@t"); g("config", "user.name", "t")
        g("remote", "add", "origin", url)
        g("config", "http.https://github.com/.extraheader", "AUTHORIZATION: basic SECRETHEADER")
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text("{}")
        (self.root / "README.md").write_text("x")
        g("add", "-A"); g("commit", "-q", "-m", "init")
        self.bin = Path(self.d.name) / "bin"
        self.bin.mkdir()
        self.out = Path(self.d.name) / "stub.out"
        stub = self.bin / "claude"
        stub.write_text(STUB.replace("@OUT@", str(self.out)).replace("@BIN@", str(self.bin)))
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)

    def config(self):
        return (self.root / ".git" / "config").read_text()

    def run(self, action="", rc=0, prompt="do the thing"):
        (self.bin / "action").write_text(action)
        (self.bin / "rc").write_text(str(rc))
        env = {**os.environ, **FAKE_SECRETS, **MODEL_ENV, "PATH": f"{self.bin}:{os.environ['PATH']}"}
        cp = subprocess.run([sys.executable, str(Path(ra.__file__)), "--tools", "local"], cwd=str(self.root), env=env,
                            input=prompt, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return cp

    def seen(self):
        return self.out.read_text()


class UnitTests(unittest.TestCase):
    def test_env_is_explicit_names_only(self):
        env = ra.agent_env({**FAKE_SECRETS, **MODEL_ENV, "PATH": "/bin", "HOME": "/h", "TMPDIR": "/t"})
        for forbidden in ("NODE_OPTIONS", "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_ANYTHING",
                          "ANTHROPIC_SOMETHING_NEW", "HOME", "TMPDIR", "GH_TOKEN", "KUEPER_BOT_TOKEN", "LD_PRELOAD", "GIT_ASKPASS"):
            self.assertNotIn(forbidden, env)
        for k in MODEL_ENV:
            self.assertIn(k, env)
        self.assertEqual(env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"], "1")
        self.assertFalse(any(k.endswith("_") for k in ra.ENV_ALLOWLIST), "no prefix-style entries")

    def test_forced_env_cannot_be_overridden_by_caller(self):
        env = ra.agent_env({"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "0"})
        self.assertEqual(env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"], "1")

    def test_command_flags(self):
        for tools in ("local", "web"):
            cmd = ra.build_command(tools)
            self.assertNotIn("--dangerously-skip-permissions", cmd)
            allowed = cmd[cmd.index("--allowedTools") + 1].split(",")
            denied = cmd[cmd.index("--disallowedTools") + 1].split(",")
            self.assertNotIn("Bash", allowed)
            self.assertIn("Bash", denied)
            self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "user")
            self.assertIn("--strict-mcp-config", cmd)
            self.assertIn("--disable-slash-commands", cmd)
            self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "acceptEdits")
        self.assertNotIn("WebFetch", ra.build_command("local")[ra.build_command("local").index("--allowedTools") + 1])
        self.assertIn("WebFetch", ra.build_command("web")[ra.build_command("web").index("--allowedTools") + 1])
        with self.assertRaises(ValueError):
            ra.build_command("all")


class DryRunTests(unittest.TestCase):
    def test_model_process_sees_no_secrets_no_git_no_caller_home(self):
        r = Repo()
        cp = r.run("touch-normal")
        self.assertEqual(cp.returncode, 0, cp.stderr)
        seen = r.seen()
        for needle in list(FAKE_SECRETS.values()) + ["SECRETTOKEN", "SECRETHEADER"]:
            if needle in ("x",):
                continue
            self.assertNotIn(needle, seen, needle)
        for name in ("KUEPER_BOT_TOKEN", "NODE_OPTIONS", "GH_TOKEN", "LD_PRELOAD", "GIT_ASKPASS", "ANTHROPIC_API_KEY"):
            self.assertNotRegex(seen, rf"(?m)^{name}=")
        self.assertIn("ANTHROPIC_AUTH_TOKEN=fake-model-token", seen)
        self.assertIn("GITDIR_PRESENT: no", seen)
        self.assertIn("PROMPT: do the thing", seen)
        self.assertIn("--setting-sources user", seen)
        home = [l for l in seen.splitlines() if l.startswith("HOME=")][0]
        self.assertIn("kueper-agent-home-", home)
        self.assertFalse(Path(home[5:]).exists(), "private HOME removed afterwards")

    def test_git_state_restored_with_credentials(self):
        r = Repo()
        r.run("touch-normal")
        cfg = r.config()
        self.assertIn("SECRETTOKEN", cfg)
        self.assertIn("SECRETHEADER", cfg)
        self.assertEqual((r.root / "result.txt").read_text().strip(), "ok")
        st = subprocess.run(["git", "-C", str(r.root), "status", "--porcelain"], text=True, stdout=subprocess.PIPE).stdout
        self.assertEqual(st.strip(), "?? result.txt")

    def test_git_state_restored_when_agent_fails(self):
        r = Repo()
        cp = r.run("", rc=7)
        self.assertEqual(cp.returncode, 7)
        self.assertIn("SECRETTOKEN", r.config())
        self.assertTrue((r.root / ".git").is_dir())

    def test_new_workflow_file_is_reverted_and_run_fails(self):
        r = Repo()
        cp = r.run("touch-workflow")
        self.assertEqual(cp.returncode, ra.EXIT_PROTECTED_PATH)
        self.assertFalse((r.root / ".github").exists())
        self.assertIn("protected paths", cp.stderr)

    def test_tracked_agent_config_change_is_reverted(self):
        r = Repo()
        cp = r.run("edit-tracked-config")
        self.assertEqual(cp.returncode, ra.EXIT_PROTECTED_PATH)
        self.assertEqual((r.root / ".claude" / "settings.json").read_text(), "{}")

    def test_missing_claude_binary_fails_closed(self):
        r = Repo()
        (r.bin / "claude").unlink()
        env = {k: v for k, v in os.environ.items()}
        env["PATH"] = str(r.bin)
        cp = subprocess.run([sys.executable, str(Path(ra.__file__)), "--tools", "local"], cwd=str(r.root), env=env,
                            input="x", text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(cp.returncode, 127)
        self.assertIn("SECRETTOKEN", r.config())

    def test_clean_remote_and_non_git_dir(self):
        r = Repo(url="https://github.com/o/r.git")
        self.assertEqual(r.run("touch-normal").returncode, 0)
        self.assertIn("https://github.com/o/r.git", r.config())
        with tempfile.TemporaryDirectory() as d:
            b = Path(d) / "bin"; b.mkdir()
            (b / "claude").write_text(STUB.replace("@OUT@", str(Path(d) / "o")).replace("@BIN@", str(b))); (b / "claude").chmod(0o755)
            env = {**os.environ, "PATH": f"{b}:{os.environ['PATH']}"}
            cp = subprocess.run([sys.executable, str(Path(ra.__file__)), "--tools", "web", "hello"], cwd=d, env=env,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
            self.assertEqual(cp.returncode, 0, cp.stderr)


if __name__ == "__main__":
    unittest.main()
