import subprocess, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
import run_agent as ra


class AgentGuardTests(unittest.TestCase):
    def test_env_scrubbed(self):
        env = ra.agent_env({
            "PATH": "/bin", "HOME": "/h", "KUEPER_BOT_TOKEN": "x", "SUPABASE_SECRET_KEY": "x",
            "GH_TOKEN": "x", "DEEPSEEK_API_KEY": "x", "AI_GATEWAY_API_KEY": "x",
            "ANTHROPIC_AUTH_TOKEN": "t", "ANTHROPIC_MODEL": "m", "CLAUDE_CODE_EFFORT_LEVEL": "max",
        })
        self.assertEqual(set(env), {"PATH", "HOME", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_MODEL", "CLAUDE_CODE_EFFORT_LEVEL"})

    def test_command_never_bypasses_permissions_or_allows_bash(self):
        for tools in ("local", "web"):
            cmd = ra.build_command(tools)
            self.assertNotIn("--dangerously-skip-permissions", cmd)
            allowed = cmd[cmd.index("--allowedTools") + 1].split(",")
            self.assertNotIn("Bash", allowed)
            self.assertIn("Bash", cmd[cmd.index("--disallowedTools") + 1].split(","))
        self.assertNotIn("WebFetch", ra.build_command("local")[ra.build_command("local").index("--allowedTools") + 1])
        self.assertIn("WebFetch", ra.build_command("web")[ra.build_command("web").index("--allowedTools") + 1])
        with self.assertRaises(ValueError):
            ra.build_command("all")

    def test_remote_credentials_stripped_and_restored(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            url = "https://x-access-token:SECRET@github.com/o/r.git"
            subprocess.run(["git", "-C", d, "remote", "add", "origin", url], check=True)
            original = ra.strip_remote_credentials(Path(d))
            self.assertEqual(original, url)
            cfg = (Path(d) / ".git" / "config").read_text()
            self.assertNotIn("SECRET", cfg)
            ra.restore_remote(Path(d), original)
            self.assertIn("SECRET", (Path(d) / ".git" / "config").read_text())

    def test_clean_remote_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            subprocess.run(["git", "-C", d, "remote", "add", "origin", "https://github.com/o/r.git"], check=True)
            self.assertIsNone(ra.strip_remote_credentials(Path(d)))


if __name__ == "__main__":
    unittest.main()
