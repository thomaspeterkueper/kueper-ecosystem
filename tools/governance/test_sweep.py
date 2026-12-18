import importlib.util
import pathlib
import sys
import unittest

MODULE_PATH = pathlib.Path(__file__).with_name("sweep.py")
spec = importlib.util.spec_from_file_location("governance_sweep", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
# dataclasses resolves cls.__module__ via sys.modules during exec_module.
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

TASK_TEMPLATE = """---
id: {tid}
title: Beispielaufgabe
status: open
source: {source}
target: {target}
created: 2026-09-25
requested_by: T.P.K.
priority: low
affects: [ECO]
---

# {tid} — Beispielaufgabe

## Anlass

Beispiel.
"""


def task(tid, source, target):
    return TASK_TEMPLATE.format(tid=tid, source=source, target=target)


class StubGitHub:
    """Minimal GitHub stand-in: one repository with a fixed file listing."""

    def __init__(self, files):
        self.files = files
        self.requested = []

    def get(self, path):
        return 200, {"default_branch": "main"}

    def contents(self, repo, path, ref):
        if path == "external-tasks/open":
            return [{"name": name, "path": f"external-tasks/open/{name}"} for name in self.files]
        return None

    def text(self, repo, path, ref):
        return self.files.get(path.split("/")[-1])


REGISTRY = {
    "projects": [
        {
            "id": "ecosystem",
            "repository": "thomaspeterkueper/kueper-ecosystem",
            "enabled": True,
            "provider": "github",
        },
    ],
}


class EcoAddressedTaskTests(unittest.TestCase):
    def sweep(self, files):
        result = mod.SweepResult(generated_at="test")
        mod.check_repositories(result, REGISTRY, StubGitHub(files))
        return result.findings

    def test_cross_project_task_addressed_to_eco_is_reported(self):
        name = "EXT-KUE-ECO-20260924-001.md"
        findings = self.sweep({name: task("EXT-KUE-ECO-20260924-001", "KUE", "ECO")})
        self.assertEqual([f.category for f in findings], ["task_addressed_to_eco"])
        self.assertIn(name, findings[0].message)

    def test_self_addressed_escalation_task_is_not_reported(self):
        # EXT-ECO-ECO-<date>-001 files are the sweep's own escalation artifacts;
        # reporting them escalated the previous run's escalation every day.
        findings = self.sweep(
            {"EXT-ECO-ECO-20260925-001.md": task("EXT-ECO-ECO-20260925-001", "ECO", "ECO")}
        )
        self.assertEqual(findings, [])

    def test_task_addressed_elsewhere_is_not_reported(self):
        findings = self.sweep(
            {"EXT-ECO-KG-20260920-001.md": task("EXT-ECO-KG-20260920-001", "ECO", "KG")}
        )
        self.assertEqual(findings, [])

    def test_mixed_listing_keeps_only_cross_project_task(self):
        files = {
            "EXT-ECO-ECO-20260925-001.md": task("EXT-ECO-ECO-20260925-001", "ECO", "ECO"),
            "EXT-ECO-ECO-20260926-001.md": task("EXT-ECO-ECO-20260926-001", "ECO", "ECO"),
            "EXT-ENG-ECO-20261002-kueper-products-bootstrap.md": task(
                "EXT-ENG-ECO-20261002-001", "ENG", "ECO"
            ),
        }
        findings = self.sweep(files)
        self.assertEqual(len(findings), 1)
        self.assertIn("EXT-ENG-ECO-20261002-kueper-products-bootstrap.md", findings[0].message)


class IsEcoAddressedTaskTests(unittest.TestCase):
    def test_target_eco_other_source(self):
        self.assertTrue(mod.is_eco_addressed_task(task("EXT-NXU-ECO-20260921-001", "NXU", "ECO")))

    def test_self_addressed_is_excluded(self):
        self.assertFalse(mod.is_eco_addressed_task(task("EXT-ECO-ECO-20260925-001", "ECO", "ECO")))

    def test_other_target_is_excluded(self):
        self.assertFalse(mod.is_eco_addressed_task(task("EXT-ECO-KG-20260920-001", "ECO", "KG")))

    def test_missing_target_is_excluded(self):
        self.assertFalse(mod.is_eco_addressed_task("# Not a task file\n"))


class RollingTaskTests(unittest.TestCase):
    """ECO-OPS-20261028-sweep-dedup: genau eine rollierende Datei statt täglicher Duplikate."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.open_path = root / "open" / "ECO-OPS-governance-sweep.md"
        self.done_path = root / "done" / "ECO-OPS-governance-sweep.md"

    def tearDown(self):
        self.tmp.cleanup()

    def run_update(self, findings, today):
        return mod.update_rolling_task(findings, today, self.open_path, self.done_path)

    @staticmethod
    def finding(fid, msg="Etwas fehlt.", severity="warning"):
        return mod.Finding(fid, "governance_path_missing", severity, msg)

    def test_no_findings_and_no_file_does_nothing(self):
        self.assertEqual(self.run_update([], "2026-12-02"), "none")
        self.assertFalse(self.open_path.exists())
        self.assertFalse(self.done_path.exists())

    def test_first_findings_create_one_file(self):
        self.assertEqual(self.run_update([self.finding("aaa111")], "2026-12-02"), "written")
        text = self.open_path.read_text(encoding="utf-8")
        self.assertIn("id: ECO-OPS-governance-sweep", text)
        self.assertIn("(seit 2026-12-02)", text)
        self.assertIn("<!-- id:aaa111 -->", text)

    def test_same_findings_next_day_leave_file_untouched(self):
        self.run_update([self.finding("aaa111")], "2026-12-02")
        before = self.open_path.read_text(encoding="utf-8")
        self.assertEqual(self.run_update([self.finding("aaa111")], "2026-12-03"), "unchanged")
        self.assertEqual(self.open_path.read_text(encoding="utf-8"), before)

    def test_new_finding_updates_file_and_keeps_first_seen(self):
        self.run_update([self.finding("aaa111")], "2026-12-02")
        state = self.run_update([self.finding("aaa111"), self.finding("bbb222", "Neu.")], "2026-12-05")
        self.assertEqual(state, "written")
        text = self.open_path.read_text(encoding="utf-8")
        self.assertIn("(seit 2026-12-02): Etwas fehlt. <!-- id:aaa111 -->", text)
        self.assertIn("(seit 2026-12-05): Neu. <!-- id:bbb222 -->", text)
        self.assertIn("created: 2026-12-02", text)
        self.assertIn("Zuletzt geändert: 2026-12-05", text)

    def test_empty_sweep_moves_file_to_done(self):
        self.run_update([self.finding("aaa111")], "2026-12-02")
        self.assertEqual(self.run_update([], "2026-12-09"), "closed")
        self.assertFalse(self.open_path.exists())
        text = self.done_path.read_text(encoding="utf-8")
        self.assertIn("status: done", text)
        self.assertIn("Erledigt: 2026-12-09", text)

    def test_rolling_file_passes_external_task_linter(self):
        lint_path = MODULE_PATH.parents[1] / "lint-external-tasks" / "lint.py"
        lspec = importlib.util.spec_from_file_location("lint_external_tasks", lint_path)
        lint = importlib.util.module_from_spec(lspec)
        lspec.loader.exec_module(lint)
        self.run_update([self.finding("aaa111")], "2026-12-02")
        self.assertEqual(lint.lint_file(str(self.open_path)), [])


class GitHubRetryTests(unittest.TestCase):
    """Vorübergehende Netzfehler brechen den Sweep nicht mehr ab (Lauf 50295766906)."""

    def setUp(self):
        self._urlopen = mod.urllib.request.urlopen
        self._sleep = mod.time.sleep
        mod.time.sleep = lambda s: None

    def tearDown(self):
        mod.urllib.request.urlopen = self._urlopen
        mod.time.sleep = self._sleep

    def _response(self, payload):
        import io
        import json

        class Resp(io.BytesIO):
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        return Resp(json.dumps(payload).encode())

    def test_retries_remote_disconnected(self):
        calls = []

        def fake(req, timeout=None):
            calls.append(timeout)
            if len(calls) == 1:
                raise mod.http.client.RemoteDisconnected("closed")
            return self._response({"ok": True})

        mod.urllib.request.urlopen = fake
        st, data = mod.GitHub("t").get("/x")
        self.assertEqual((st, data), (200, {"ok": True}))
        self.assertEqual(len(calls), 2)
        self.assertIsNotNone(calls[0])

    def test_gives_up_after_retries(self):
        calls = []

        def fake(req, timeout=None):
            calls.append(1)
            raise ConnectionResetError("reset")

        mod.urllib.request.urlopen = fake
        with self.assertRaises(ConnectionResetError):
            mod.GitHub("t").get("/x")
        self.assertEqual(len(calls), mod.GitHub.RETRIES)

    def test_404_not_retried(self):
        calls = []

        def fake(req, timeout=None):
            calls.append(1)
            raise mod.urllib.error.HTTPError(req.full_url, 404, "nf", {}, None)

        mod.urllib.request.urlopen = fake
        self.assertEqual(mod.GitHub("t").get("/x"), (404, None))
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
