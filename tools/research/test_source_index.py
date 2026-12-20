#!/usr/bin/env python3
"""Tests für den nur lesenden Quellenindex (EXT-KRES-ECO-20261211-001)."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("source_index", ROOT / "tools/research/source_index.py")
assert spec and spec.loader
SI = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SI)


def candidate(rid: str, project: str, urls: list[str], extra: str = "") -> str:
    lines = "\n".join(f"- [Q{i}] {u}" for i, u in enumerate(urls, 1))
    return (f"# Titel {rid}\n\nResearch ID: `{rid}`  \nSource project: `{project}`  \n"
            f"Status: `candidate / non-canonical`\n\n## Claim-Source-Mapping\n{extra}\n\n## Quellen\n{lines}\n\n## Offene Fragen\nhttps://ignored.example.org/x\n")


class NormalizeTests(unittest.TestCase):
    def test_doi_variants(self):
        for raw in ("https://doi.org/10.3389/FEART.2025.1587650", "https://dx.doi.org/10.3389/feart.2025.1587650/",
                    "https://www.frontiersin.org/articles/10.3389/feart.2025.1587650/full",
                    "http://www.frontiersin.org/journals/x/articles/10.3389/feart.2025.1587650/pdf"):
            self.assertEqual(SI.normalize_url(raw), "doi:10.3389/feart.2025.1587650", raw)
        self.assertEqual(SI.normalize_doi("doi:10.1038/s41586-020-2649-2."), "10.1038/s41586-020-2649-2")
        self.assertEqual(SI.normalize_url("https://onlinelibrary.wiley.com/doi/full/10.1002/2017GL076742"), "doi:10.1002/2017gl076742")

    def test_identifier_order(self):
        self.assertEqual(SI.normalize_url("https://arxiv.org/abs/2101.01234v2"), "arxiv:2101.01234v2")
        self.assertEqual(SI.normalize_url("https://arxiv.org/pdf/2101.01234"), "arxiv:2101.01234")
        self.assertEqual(SI.normalize_url("https://pubmed.ncbi.nlm.nih.gov/31234567/"), "pmid:31234567")
        self.assertEqual(SI.normalize_url("https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6789012/"), "pmcid:PMC6789012")
        self.assertEqual(SI.normalize_url("https://zenodo.org/records/123456"), "zenodo:123456")

    def test_url_normalization(self):
        a = SI.normalize_url("https://www.Example.org/a/b/?utm_source=x&b=2&a=1#frag")
        b = SI.normalize_url("http://example.org/a/b?a=1&b=2&fbclid=zz")
        self.assertEqual(a, "url:example.org/a/b?a=1&b=2")
        self.assertEqual(a, b)
        self.assertIsNone(SI.normalize_url("https://github.com/thomaspeterkueper/kueper-ecosystem/blob/main/x.md"))

    def test_extract_markdown_and_bare_doi(self):
        text = "Siehe [Paper](https://doi.org/10.1000/abc), (https://example.net/p). Außerdem doi:10.2000/XYZ; und 10.1000/abc."
        self.assertEqual(SI.extract_sources(text), {"doi:10.1000/abc", "doi:10.2000/xyz", "url:example.net/p"})

    def test_source_section_only(self):
        md = candidate("RES-1", "ota", ["https://a.org/1"], extra="https://mapping.org/only")
        self.assertEqual(SI.extract_sources(SI.source_section(md)), {"url:a.org/1"})


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.queue_dir = base / "queue"
        self.cand_dir = base / "kg/research/candidates"
        self.queue_dir.mkdir()
        self.cand_dir.mkdir(parents=True)
        s = [f"https://doi.org/10.1000/s{i}" for i in range(1, 6)]
        common = "https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html"
        cands = {
            "RES-20261201-AAAAAAAA": ("ota", s + [common]),
            "RES-20261202-BBBBBBBB": ("zereya", s + [common, "https://x.org/b"]),
            "RES-20261203-CCCCCCCC": ("ota", [s[0], s[1].replace("doi.org", "dx.doi.org") + "/full", common]),
        }
        for i in range(20):
            cands[f"RES-20261210-000000{i:02d}"] = ("endia", [f"https://filler.org/{i}"])
        for rid, (project, urls) in cands.items():
            (self.cand_dir / f"{rid}.md").write_text(candidate(rid, project, urls), encoding="utf-8")
        entries = [
            {"id": "RES-20261201-AAAAAAAA", "source_project": "ota", "created": "2026-12-01T00:00:00+00:00", "related_research_ids": []},
            {"id": "RES-20261202-BBBBBBBB", "source_project": "zereya", "created": "2026-12-02T00:00:00+00:00",
             "related_research_ids": ["RES-20261201-AAAAAAAA"], "real_world_anchor": "Wang et al. 2019 eNeuro"},
            {"id": "RES-20261221-DDDDDDDD", "source_project": "ota", "created": "2026-12-21T08:00:00+00:00",
             "question": "Prüfe 10.1000/s2, 10.1000/s3 und https://doi.org/10.1000/s4/full", "real_world_anchor": "Wang et al. 2019, eNeuro",
             "related_research_ids": []},
        ]
        for e in entries:
            (self.queue_dir / f"{e['id']}.json").write_text(json.dumps(e), encoding="utf-8")
        self.queue = SI.load_queue(self.queue_dir)
        self.cands = SI.load_candidates(self.cand_dir, self.queue)

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_index(self):
        data = SI.build_index(self.queue, self.cands, kg_ref="abc")
        self.assertEqual(data["inputs"], {"queue_entries": 3, "candidates": 23, "kg_ref": "abc"})
        self.assertEqual(data["index"]["doi:10.1000/s2"], ["RES-20261201-AAAAAAAA", "RES-20261202-BBBBBBBB", "RES-20261203-CCCCCCCC"])
        self.assertEqual(self.cands["RES-20261202-BBBBBBBB"]["project"], "zereya")
        # Quellen in mehr als 10 % der Candidates (hier 3 von 23) sind Grundlagenquellen und zählen nicht.
        self.assertEqual([f["source"] for f in data["foundational"]],
                         ["doi:10.1000/s1", "doi:10.1000/s2", "url:nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html"])

    def test_overlap_threshold_and_linking(self):
        data = SI.build_index(self.queue, self.cands)
        self.assertEqual(len(data["overlaps"]), 1)
        ab = data["overlaps"][0]
        self.assertEqual(ab["ids"], ["RES-20261201-AAAAAAAA", "RES-20261202-BBBBBBBB"])
        self.assertTrue(ab["cross_project"])
        self.assertTrue(ab["linked"])
        self.assertEqual(ab["shared"], ["doi:10.1000/s3", "doi:10.1000/s4", "doi:10.1000/s5"])
        self.assertEqual(ab["shared_count"], 3)
        # A/C teilen nur Grundlagenquellen – keine Meldung.

    def test_precheck_reports_only(self):
        data = SI.build_index(self.queue, self.cands)
        foundational = {f["source"] for f in data["foundational"]}
        entry = self.queue["RES-20261221-DDDDDDDD"]
        self.assertEqual(SI.precheck(entry, self.queue, self.cands, foundational=foundational)["hits"],
                         [{"id": "RES-20261202-BBBBBBBB", "project": "zereya", "reason": "same-real-world-anchor", "linked": False}])
        result = SI.precheck(entry, self.queue, self.cands, foundational=set())
        self.assertEqual(result["mode"], "report-only")
        by = {(h["id"], h["reason"]) for h in result["hits"]}
        self.assertIn(("RES-20261201-AAAAAAAA", "shared-sources"), by)
        self.assertIn(("RES-20261202-BBBBBBBB", "shared-sources"), by)
        self.assertIn(("RES-20261202-BBBBBBBB", "same-real-world-anchor"), by)
        self.assertNotIn("RES-20261203-CCCCCCCC", {h["id"] for h in result["hits"]})
        hit = next(h for h in result["hits"] if h["id"] == "RES-20261201-AAAAAAAA")
        self.assertEqual(hit["would_require"], ["related_research_ids", "novelty_reason"])
        # Nur Vorgänger zählen: A (01.12.) meldet den späteren Candidate B nicht.
        early = SI.precheck(self.queue["RES-20261201-AAAAAAAA"], self.queue, self.cands, foundational=set())
        self.assertNotIn("RES-20261202-BBBBBBBB", {h["id"] for h in early["hits"]})

    def test_build_is_deterministic_and_lists_trial_prechecks(self):
        out = Path(self.tmp.name) / "index.json"
        args = ["build", "--kg", str(Path(self.tmp.name) / "kg"), "--queue", str(self.queue_dir), "--out", str(out)]
        self.assertEqual(SI.main(args), 0)
        first = out.read_bytes()
        self.assertEqual(SI.main(args), 0)
        self.assertEqual(first, out.read_bytes())
        data = json.loads(first)
        self.assertEqual(data["trial"]["mode"], "report-only")
        self.assertEqual([p["id"] for p in data["precheck"]], ["RES-20261221-DDDDDDDD"])
        # Queue-Dateien bleiben unverändert (nur lesend).
        self.assertNotIn("source_precheck", json.loads((self.queue_dir / "RES-20261221-DDDDDDDD.json").read_text()))


if __name__ == "__main__":
    unittest.main()
