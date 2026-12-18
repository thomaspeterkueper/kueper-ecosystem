"""Repository-wide regression guard (KUEPER-SEC-0001): no permission bypass, no unpinned agent install."""
import subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SELF = Path(__file__).name
# files that may mention the flag in prose/tests (documentation and this guard)
ALLOWED = {"guarded_agent.py", "run_agent.py"}  # prose mentions only; test files (test_*) hold fixtures and negative assertions


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, text=True, stdout=subprocess.PIPE).stdout.splitlines()
    return [ROOT / p for p in out if p.endswith((".py", ".mjs", ".js", ".ts", ".yml", ".yaml", ".sh"))]


class Guard(unittest.TestCase):
    def test_no_dangerously_skip_permissions(self):
        hits = [str(p.relative_to(ROOT)) for p in tracked() if p.name not in ALLOWED and not p.name.startswith("test_") and "dangerously-skip-permissions" in p.read_text(errors="ignore")]
        self.assertEqual(hits, [])

    def test_no_global_unpinned_or_lockless_claude_install(self):
        hits = []
        for p in (ROOT / ".github" / "workflows").glob("*.yml"):
            t = p.read_text()
            if "npm install --global @anthropic-ai/claude-code" in t or "npm i -g @anthropic-ai/claude-code" in t:
                hits.append(p.name)
        self.assertEqual(hits, [])

    def test_lockfile_pins_every_package_with_integrity(self):
        import json
        lock = json.loads((ROOT / "tools/security/claude-code/package-lock.json").read_text())
        for name, meta in lock["packages"].items():
            if name:
                self.assertTrue(meta.get("integrity", "").startswith("sha512-"), name)
                self.assertTrue(meta.get("resolved", "").startswith("https://registry.npmjs.org/"), name)
        self.assertEqual(lock["packages"]["node_modules/@anthropic-ai/claude-code"]["version"], "2.1.345")


if __name__ == "__main__":
    unittest.main()
