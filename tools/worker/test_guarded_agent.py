"""Dry run of the worker -> wrapper path with a stub claude and fake secrets only."""
import os, stat, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import guarded_agent

STUB = """#!/bin/sh
{ env | sort; echo "GITDIR: $( [ -e .git ] && echo yes || echo no )"; echo "ARGS: $*"; echo "PROMPT: $(cat)"; } > "@OUT@"
echo "agent says hi"
"""


class GuardedAgentDryRun(unittest.TestCase):
    def test_worker_style_env_is_filtered(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            root = d / "clone"; root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "https://x-access-token:FAKEPUSHTOKEN@github.com/o/r.git"], check=True)
            out = d / "out"
            b = d / "bin"; b.mkdir()
            (b / "claude").write_text(STUB.replace("@OUT@", str(out))); (b / "claude").chmod(0o755)
            env = os.environ.copy()  # what agent_worker.py hands over
            env.update({
                "PATH": f"{b}:{env['PATH']}", "KUEPER_BOT_TOKEN": "FAKEBOT", "SUPABASE_SECRET_KEY": "FAKESB",
                "DEEPSEEK_API_KEY": "FAKEDS", "NODE_OPTIONS": "--require /evil.js", "GH_TOKEN": "FAKEGH",
                "ANTHROPIC_BASE_URL": "https://model.invalid", "ANTHROPIC_AUTH_TOKEN": "FAKEMODELTOKEN",
            })
            cp = guarded_agent.run_agent("task prompt", root, env)
            self.assertEqual(cp.returncode, 0, cp.stdout)
            self.assertIn("agent says hi", cp.stdout)
            seen = out.read_text()
            for secret in ("FAKEBOT", "FAKESB", "FAKEDS", "FAKEGH", "FAKEPUSHTOKEN", "--require /evil.js"):
                self.assertNotIn(secret, seen)
            self.assertIn("ANTHROPIC_AUTH_TOKEN=FAKEMODELTOKEN", seen)
            self.assertIn("GITDIR: no", seen)
            self.assertIn("PROMPT: task prompt", seen)
            cfg = (root / ".git" / "config").read_text()
            self.assertIn("FAKEPUSHTOKEN", cfg)  # restored for the worker's own push

    def test_no_worker_bypasses_the_wrapper(self):
        for f in Path(__file__).parent.glob("agent_worker*.py"):
            text = f.read_text()
            self.assertNotIn("dangerously-skip-permissions", text, f.name)
            self.assertNotIn('["claude"', text, f.name)


if __name__ == "__main__":
    unittest.main()
