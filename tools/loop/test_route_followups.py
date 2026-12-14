import base64
import contextlib
import io
import json
import unittest
import urllib.error
from unittest import mock

import route_followups as rf

TARGET = {"id": "knowledge-graph", "code": "KG", "repository": "o/kg"}
SOURCE = {"id": "noxia", "code": "NOXIA", "repository": "o/nox"}


def _file(text):
    return {"type": "file", "content": base64.b64encode(text.encode()).decode(), "sha": "x"}


def _envelope(title):
    return {"target": "KG", "title": title, "reason": "r", "requested_change": "c", "expected_result": "e"}


class FakeGitHub:
    def __init__(self, envelopes, limit_on_put=None, rejected=None):
        self.envelopes = envelopes
        self.limit_on_put = limit_on_put
        self.rejected = rejected
        self.reads = []
        self.puts = []

    def __call__(self, token, method, path, body=None):
        if method == "PUT":
            if self.limit_on_put is not None and len(self.puts) >= self.limit_on_put:
                raise rf.RateLimited("API rate limit exceeded")
            self.puts.append(path)
            return {}
        self.reads.append(path)
        if path in ("/repos/o/kg", "/repos/o/nox"):
            return {"default_branch": "main"}
        if path.startswith("/repos/o/nox/contents/.kueper/outbox?"):
            return [{"type": "file", "name": n, "path": f".kueper/outbox/{n}"} for n in self.envelopes]
        for name, env in self.envelopes.items():
            if path.startswith(f"/repos/o/nox/contents/.kueper/outbox/{name}?"):
                return _file(json.dumps(env))
        if path.startswith("/repos/o/kg/contents/external-tasks/done?"):
            return [{"type": "file", "name": "a.md", "path": "external-tasks/done/a.md"}]
        if path.startswith("/repos/o/kg/contents/external-tasks/done/a.md"):
            return _file("---\nrouting_fingerprint: abc123\n---\n")
        if self.rejected is not None and path.startswith("/repos/o/kg/contents/external-tasks/rejected?"):
            return [{"type": "file", "name": "r.md", "path": "external-tasks/rejected/r.md"}]
        if self.rejected is not None and path.startswith("/repos/o/kg/contents/external-tasks/rejected/r.md"):
            return _file(f"---\nrouting_fingerprint: {self.rejected}\n---\n")
        raise RuntimeError(f"GitHub GET {path}: HTTP 404: Not Found")


class RouterTest(unittest.TestCase):
    def setUp(self):
        rf.repo_default.cache_clear()
        rf._existing_fingerprints.cache_clear()

    def run_main(self, fake):
        out = io.StringIO()
        with mock.patch.object(rf, "gh", side_effect=fake), \
                mock.patch.object(rf, "registry", return_value=({"noxia": SOURCE}, {"KG": TARGET, "NOXIA": SOURCE})), \
                mock.patch.dict(rf.os.environ, {"KUEPER_BOT_TOKEN": "tok"}), \
                contextlib.redirect_stdout(out):
            self.assertEqual(rf.main(), 0)
        return json.loads(out.getvalue())

    def test_target_tasks_are_read_once_per_run(self):
        fake = FakeGitHub({f"{i}.json": _envelope(f"t{i}") for i in range(4)})
        report = self.run_main(fake)
        self.assertEqual(report["routed"], 4)
        self.assertNotIn("stopped", report)
        self.assertEqual(len([p for p in fake.reads if "external-tasks/done/a.md" in p]), 1)
        self.assertEqual(fake.reads.count("/repos/o/kg"), 1)

    def test_rejected_request_is_not_routed_again(self):
        fp = rf.fingerprint("NOXIA", "KG", "t", "c")
        fake = FakeGitHub({"1.json": _envelope("t"), "2.json": _envelope("anders")}, rejected=fp)
        report = self.run_main(fake)
        self.assertEqual([r["result"] for r in report["results"]], ["duplicate", "routed"])
        self.assertEqual(len(fake.puts), 1)

    def test_same_request_twice_in_one_run_is_a_duplicate(self):
        report = self.run_main(FakeGitHub({"1.json": _envelope("t"), "2.json": _envelope("t")}))
        self.assertEqual([r["result"] for r in report["results"]], ["routed", "duplicate"])

    def test_rate_limit_stops_and_keeps_the_report(self):
        fake = FakeGitHub({f"{i}.json": _envelope(f"t{i}") for i in range(3)}, limit_on_put=1)
        report = self.run_main(fake)
        self.assertEqual(report["routed"], 1)
        self.assertEqual(report["stopped"]["reason"], "rate-limit")

    def _gh_error(self, payload):
        error = urllib.error.HTTPError("https://api.github.com/x", 403, "Forbidden", {}, io.BytesIO(payload))
        with mock.patch.object(rf.urllib.request, "urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                rf.gh("tok", "GET", "/x")
        return caught.exception

    def test_only_rate_limits_are_tolerated(self):
        self.assertIsInstance(self._gh_error(b'{"message":"API rate limit exceeded"}'), rf.RateLimited)
        self.assertNotIsInstance(self._gh_error(b'{"message":"Resource not accessible"}'), rf.RateLimited)


if __name__ == "__main__":
    unittest.main()
