import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pr_review_agent as base  # noqa: E402


class ReviewerHardeningTests(unittest.TestCase):
    def test_reviewer_env_has_no_secrets(self):
        secrets = {
            "SUPABASE_SECRET_KEY": "s", "SUPABASE_URL": "u", "KUEPER_BOT_TOKEN": "t",
            "GITHUB_TOKEN": "g", "GH_TOKEN": "g2", "DEEPSEEK_API_KEY": "d",
            "ACTIONS_RUNTIME_TOKEN": "r", "PATH": "/usr/bin",
        }
        with mock.patch.dict(os.environ, secrets, clear=True):
            env = base.reviewer_env()
        self.assertEqual(env, {"PATH": "/usr/bin"})

    def test_reviewer_never_uses_skip_permissions(self):
        source = Path(base.__file__).read_text()
        self.assertNotIn("--dangerously-skip-permissions", source)
        self.assertIn('"--tools", ""', source)


if __name__ == "__main__":
    unittest.main()
