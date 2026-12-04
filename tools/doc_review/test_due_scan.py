"""Tests für due_scan.py – ohne Netz, nur temporäre Verzeichnisse."""
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))

import due_scan as ds  # noqa: E402

TODAY = date(2026, 12, 4)


def doc(sig, review=None, status="AKTIV", key="signature"):
    lines = ["---", f'{key}: "{sig}"', f'status: "{status}"']
    if review is not None:
        lines.append("review:")
        for k, v in review.items():
            lines.append(f"  {k}: {v}")
    lines += ["---", "", "# Text", ""]
    return "\n".join(lines)


class Tree:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kue = os.path.join(self.tmp.name, "kue", "sci")
        self.ota = os.path.join(self.tmp.name, "ota")
        self.reviews = os.path.join(self.tmp.name, "reviews")
        for d in (self.kue, self.ota, self.reviews):
            os.makedirs(d)

    def add(self, folder, name, text):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def scan(self, today=TODAY):
        reports = ds.latest_reports(self.reviews)
        return (ds.scan_dir(os.path.dirname(self.kue), "KUE", today, reports)
                + ds.scan_dir(self.ota, "OTA", today, reports))

    def close(self):
        self.tmp.cleanup()


class ParseTests(unittest.TestCase):
    def test_review_block_and_quotes(self):
        meta = ds.parse_frontmatter(doc("OTA-SCI-0010-2025-DE", {
            "last": '"2026-12-01"', "next": '"2027-01-02"', "reason": '"Monatlich: Quellen"',
            "abgeschlossen": "false"}))
        self.assertEqual(meta["signature"], "OTA-SCI-0010-2025-DE")
        self.assertEqual(meta["review"]["next"], "2027-01-02")
        self.assertIs(meta["review"]["abgeschlossen"], False)

    def test_no_frontmatter(self):
        self.assertIsNone(ds.parse_frontmatter("# nur Text\n"))

    def test_kue_signatur_key(self):
        meta = ds.parse_frontmatter(doc("KUE-SCI-0064-2026-DE", key="signatur"))
        self.assertEqual(ds.signature_of(meta, "x.md"), "KUE-SCI-0064-2026-DE")


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.t = Tree()

    def tearDown(self):
        self.t.close()

    def states(self):
        return {it["signature"]: it["state"] for it in self.t.scan()}

    def test_missing_due_scheduled(self):
        self.t.add(self.t.ota, "a.md", doc("OTA-A"))
        self.t.add(self.t.ota, "b.md", doc("OTA-B", {"last": "2025-12-01", "next": "2026-12-04"}))
        self.t.add(self.t.ota, "c.md", doc("OTA-C", {"last": "2026-12-01", "next": '"2027-01-02"'}))
        self.assertEqual(self.states(), {"OTA-A": "missing", "OTA-B": "due", "OTA-C": "scheduled"})

    def test_jericho_example_not_brought_forward(self):
        # OTA-SCI-0010: Fälligkeit 2027-01-02 – vorher nicht fällig, am Stichtag fällig.
        self.t.add(self.t.ota, "OTA-SCI-0010-2025-DE.md", doc("OTA-SCI-0010-2025-DE", {
            "last": '"2026-12-01"', "next": '"2027-01-02"', "abgeschlossen": "false"}))
        self.assertEqual(self.t.scan()[0]["state"], "scheduled")
        self.assertEqual(self.t.scan(date(2027, 1, 2))[0]["state"], "due")

    def test_invalid_metadata_is_due(self):
        self.t.add(self.t.kue, "x.md", doc("KUE-X", {"last": "2026-01-01", "next": "bald"}))
        self.t.add(self.t.kue, "y.md", "kein Frontmatter\n")
        st = self.states()
        self.assertEqual(st["KUE-X"], "invalid")
        self.assertEqual(st["Y"], "missing")

    def test_closed_and_archived_excluded(self):
        self.t.add(self.t.kue, "c.md", doc("KUE-C", {"next": "2020-01-01", "abgeschlossen": "true"}))
        self.t.add(self.t.ota, "z.md", doc("OTA-Z", status="ARCHIVIERT"))
        self.assertEqual(self.states(), {"KUE-C": "closed", "OTA-Z": "archived"})
        self.assertEqual(ds.prioritize(self.t.scan()), [])

    def test_kue_archiviert_status_is_not_exempt(self):
        # Ausnahme ARCHIVIERT gilt laut ECO-ARC-0037 nur für OTA.
        self.t.add(self.t.kue, "k.md", doc("KUE-K", status="ARCHIVIERT"))
        self.assertEqual(self.states()["KUE-K"], "missing")

    def test_null_result_report_moves_nothing_but_new_dates_do(self):
        # Nullbefund: Bericht + fortgeschriebenes Frontmatter -> nicht mehr fällig.
        self.t.add(self.t.reviews, "2026-12-04-OTA-N.md", "Ergebnis: aktuell\n")
        self.t.add(self.t.ota, "n.md", doc("OTA-N", {"last": "2026-12-04", "next": "2027-12-04"}))
        self.assertEqual(self.states()["OTA-N"], "scheduled")

    def test_pending_report_prevents_double_assignment(self):
        # Bericht liegt vor, Frontmatter noch nicht gemergt -> in Arbeit, nicht erneut vergeben.
        self.t.add(self.t.reviews, "2026-12-03-OTA-P.md", "Bericht\n")
        self.t.add(self.t.ota, "p.md", doc("OTA-P"))
        self.t.add(self.t.reviews, "2026-12-03-OTA-Q.md", "Bericht\n")
        self.t.add(self.t.ota, "q.md", doc("OTA-Q", {"last": "2025-12-01", "next": "2026-12-01"}))
        st = self.states()
        self.assertEqual(st["OTA-P"], "pending")
        self.assertEqual(st["OTA-Q"], "pending")
        self.assertEqual(ds.prioritize(self.t.scan()), [])

    def test_old_report_does_not_block_new_generation(self):
        self.t.add(self.t.reviews, "2025-12-01-OTA-R.md", "alter Bericht\n")
        self.t.add(self.t.ota, "r.md", doc("OTA-R", {"last": "2025-12-01", "next": "2026-12-01"}))
        self.assertEqual(self.states()["OTA-R"], "due")

    def test_failed_run_keeps_due_and_key_stable(self):
        # Fehlgeschlagener Lauf: kein Bericht, kein Frontmatter-Update -> gleiche Einheit.
        self.t.add(self.t.ota, "f.md", doc("OTA-F", {"last": "2025-11-01", "next": "2026-11-01"}))
        first = ds.prioritize(self.t.scan())
        second = ds.prioritize(self.t.scan())
        self.assertEqual([i["key"] for i in first], ["OTA-F@2026-11-01"])
        self.assertEqual(first, second)

    def test_scan_is_read_only(self):
        self.t.add(self.t.ota, "a.md", doc("OTA-A"))
        path = os.path.join(self.t.ota, "a.md")
        before = (open(path, encoding="utf-8").read(), os.stat(path).st_mtime_ns)
        self.t.scan()
        self.assertEqual(before, (open(path, encoding="utf-8").read(), os.stat(path).st_mtime_ns))

    def test_duplicate_signature_yields_one_unit(self):
        self.t.add(self.t.ota, "d1.md", doc("OTA-D"))
        self.t.add(self.t.ota, "d2.md", doc("OTA-D"))
        self.assertEqual(len(ds.prioritize(self.t.scan())), 1)

    def test_priority_order(self):
        self.t.add(self.t.ota, "1.md", doc("OTA-1", {"next": "2026-06-01"}))
        self.t.add(self.t.ota, "2.md", doc("OTA-2", {"next": "2026-01-01"}))
        self.t.add(self.t.kue, "3.md", doc("KUE-3", {"next": "unklar"}))
        self.t.add(self.t.kue, "4.md", doc("KUE-4"))
        order = [i["signature"] for i in ds.prioritize(self.t.scan())]
        self.assertEqual(order, ["KUE-4", "KUE-3", "OTA-2", "OTA-1"])


if __name__ == "__main__":
    unittest.main()
