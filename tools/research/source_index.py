#!/usr/bin/env python3
"""Nur lesender Quellenindex „Quelle → RES-Kennungen“ mit meldender Vorprüfung.

EXT-KRES-ECO-20261211-001 / EXT-KRES-ECO-20261219-001 (Thomas, 19.12.2026: „1 ECO, 2 ja,
3 Probephase“). Das Werkzeug liest die Queue (`research/queue/*.json`) und die KG-Candidates
(`kueper-knowledge-graph/research/candidates/*.md`) und schreibt `research/source-index.json`.

- Identität einer Quelle nach `docs/architecture/SSF_RESEARCH_WATCH.md`: DOI vor arXiv-ID
  (+ Version) vor PMID/PMCID vor Datensatz-ID vor normalisierter URL.
- DOI-Normalisierung: Kleinschreibung, `doi.org`-/`doi:`-Präfix und Verlagsendungen
  (`/full`, `/abstract`, `/pdf` …) entfernen; DOIs in Verlags-URLs werden erkannt.
- URL-Normalisierung: Host ohne `www.`, Schema egal, Pfad ohne abschließenden Schrägstrich,
  ohne Fragment und Tracking-Parameter, übrige Parameter sortiert.
- Grundlagenquellen (in mehr als 10 % der Candidates) zählen bei Überschneidungen nicht.
- Vorprüfung projektübergreifend, Schwelle drei gemeinsame Quellen, dazu gleicher
  `real_world_anchor` in anderen Projekten.

Probephase: Das Werkzeug meldet nur. Es lehnt nichts ab, erzwingt keine Angabe, schreibt
nichts in Queue oder KG und ist in keinen Workflow eingebunden. Kein Register, keine IDs,
kein Kanon. Die Ausgabe ist deterministisch (gleiche Eingabe, gleiche Datei).

Aufruf:
  python3 tools/research/source_index.py build --kg <KG-Klon> [--kg-ref <sha>]
  python3 tools/research/source_index.py check --kg <KG-Klon> <queue-eintrag.json>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from itertools import combinations
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = "0.1.0"
OVERLAP_THRESHOLD = 3
FOUNDATIONAL_SHARE = 0.10
TRIAL = {"start": "2026-12-20", "end": "2026-12-27", "mode": "report-only"}

DOI_RE = re.compile(r"10\.\d{4,9}/[^\s<>\"'`\]\)\[]+", re.I)
URL_RE = re.compile(r"https?://[^\s<>\"'`\]\)\[]+", re.I)
DOI_SUFFIXES = ("/full", "/abstract", "/pdf", "/epdf", "/fulltext", "/html", "/meta", "/summary", "/references", ".pdf")
ARXIV_RE = re.compile(r"^/(?:abs|pdf|html)/((?:\d{4}\.\d{4,5}|[a-z\-]+(?:\.[a-z]{2})?/\d{7})(?:v\d+)?)", re.I)
PMID_RE = re.compile(r"^/(?:pubmed/)?(\d{4,9})$")
PMC_RE = re.compile(r"/(PMC\d+)", re.I)
ZENODO_RE = re.compile(r"^/records?/(\d+)")
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|dclid|msclkid|mc_cid|mc_eid|igshid|_ga|_gl|ref|ref_src|ref_url)$", re.I)
SOURCE_HEADING = re.compile(r"^##\s+(Quellen|Quellenanker|Quellenverzeichnis|Sources|Literatur|References|Referenzen)\b", re.I | re.M)
PROJECT_HEADER = re.compile(r"^(?:Source project|Quellprojekt|Projekt)\s*:\s*`?([A-Za-z0-9._-]+)`?", re.I | re.M)
RES_ID_RE = re.compile(r"^(RES-[A-Z0-9-]+)\.md$")
OWN_HOSTS = ("github.com/thomaspeterkueper", "raw.githubusercontent.com/thomaspeterkueper")


def _strip_trailing(value: str) -> str:
    value = value.rstrip(".,;:!?*_")
    while value.endswith(")") and value.count("(") < value.count(")"):
        value = value[:-1].rstrip(".,;:!?*_")
    return value


def normalize_doi(value: str) -> str | None:
    """`10.x/y` in Kleinschreibung, ohne Präfix und Verlagsendung; None, wenn keine DOI."""
    raw = urllib.parse.unquote(value.strip())
    raw = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", raw, flags=re.I)
    raw = re.sub(r"^doi:\s*", "", raw, flags=re.I)
    m = DOI_RE.search(raw)
    if not m:
        return None
    doi = _strip_trailing(m.group(0).split("?")[0].split("#")[0]).lower()
    changed = True
    while changed:
        changed = False
        for suffix in DOI_SUFFIXES:
            if doi.endswith(suffix) and len(doi) > len(suffix) + 8:
                doi = doi[: -len(suffix)]
                changed = True
    doi = doi.rstrip("/")
    return doi if "/" in doi and len(doi.split("/", 1)[1]) > 0 else None


def normalize_url(url: str) -> str | None:
    """Stabile Quellenkennung für eine URL (Reihenfolge laut SSF_RESEARCH_WATCH.md)."""
    url = _strip_trailing(url.strip())
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    if not host or "." not in host:
        return None
    if host.startswith("www."):
        host = host[4:]
    path = urllib.parse.unquote(parts.path or "")
    if host in ("doi.org", "dx.doi.org") or DOI_RE.search(path):
        doi = normalize_doi(path.lstrip("/") if host.endswith("doi.org") else path)
        if doi:
            return f"doi:{doi}"
    if host in ("arxiv.org", "export.arxiv.org"):
        m = ARXIV_RE.match(path)
        if m:
            return f"arxiv:{m.group(1).lower().removesuffix('.pdf')}"
    if host == "pubmed.ncbi.nlm.nih.gov" or (host == "ncbi.nlm.nih.gov" and path.startswith("/pubmed/")):
        m = PMID_RE.match(path.rstrip("/"))
        if m:
            return f"pmid:{m.group(1)}"
    if host in ("ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov", "europepmc.org"):
        m = PMC_RE.search(path)
        if m:
            return f"pmcid:{m.group(1).upper()}"
    if host == "zenodo.org":
        m = ZENODO_RE.match(path)
        if m:
            return f"zenodo:{m.group(1)}"
    path = re.sub(r"/{2,}", "/", path).rstrip("/")
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if not TRACKING.match(k)]
    q = urllib.parse.urlencode(sorted(query)) if query else ""
    key = f"{host}{path}" + (f"?{q}" if q else "")
    if any(key.lower().startswith(own) for own in OWN_HOSTS):
        return None
    return f"url:{key}"


def extract_sources(text: str) -> set[str]:
    """Alle Quellenkennungen aus einem Text (URLs und frei stehende DOIs)."""
    keys: set[str] = set()
    for m in URL_RE.finditer(text or ""):
        key = normalize_url(m.group(0))
        if key:
            keys.add(key)
    stripped = URL_RE.sub(" ", text or "")
    for m in DOI_RE.finditer(stripped):
        doi = normalize_doi(m.group(0))
        if doi:
            keys.add(f"doi:{doi}")
    return keys


def source_section(markdown: str) -> str:
    """Quellenabschnitt eines Candidates (bis zur nächsten `##`-Überschrift); sonst ganzer Text."""
    m = SOURCE_HEADING.search(markdown)
    if not m:
        return markdown
    rest = markdown[m.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def normalize_anchor(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = re.sub(r"[^\w]+", " ", value.lower()).strip()
    return text if len(text) >= 12 and text not in ("null", "none") else None


def load_queue(queue_dir: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for f in sorted(queue_dir.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("id"), str):
            out[data["id"]] = data
    return out


def load_candidates(candidates_dir: Path, queue: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for f in sorted(candidates_dir.glob("*.md")):
        m = RES_ID_RE.match(f.name)
        if not m:
            continue
        rid = m.group(1)
        text = f.read_text(encoding="utf-8", errors="replace")
        header = PROJECT_HEADER.search(text)
        project = (queue.get(rid) or {}).get("source_project") or (header.group(1) if header else None) or "unknown"
        out[rid] = {"project": project, "sources": extract_sources(source_section(text))}
    return out


def _related(queue: dict[str, dict[str, Any]], a: str, b: str) -> bool:
    ra = (queue.get(a) or {}).get("related_research_ids") or []
    rb = (queue.get(b) or {}).get("related_research_ids") or []
    return b in ra or a in rb


def build_index(queue: dict[str, dict[str, Any]], candidates: dict[str, dict[str, Any]], *, kg_ref: str | None = None,
                threshold: int = OVERLAP_THRESHOLD, foundational_share: float = FOUNDATIONAL_SHARE) -> dict[str, Any]:
    index: dict[str, set[str]] = {}
    for rid, cand in candidates.items():
        for key in cand["sources"]:
            index.setdefault(key, set()).add(rid)
    limit = foundational_share * len(candidates)
    foundational = sorted(k for k, ids in index.items() if len(ids) > limit) if candidates else []
    fset = set(foundational)
    counted = {rid: c["sources"] - fset for rid, c in candidates.items()}

    overlaps = []
    for a, b in combinations(sorted(candidates), 2):
        shared = counted[a] & counted[b]
        if len(shared) >= threshold:
            pa, pb = candidates[a]["project"], candidates[b]["project"]
            overlaps.append({"ids": [a, b], "projects": [pa, pb], "cross_project": pa != pb,
                             "shared_count": len(shared), "linked": _related(queue, a, b), "shared": sorted(shared)})
    overlaps.sort(key=lambda o: (-o["shared_count"], o["ids"]))

    prechecks = [p for p in (precheck(item, queue, candidates, foundational=fset, threshold=threshold)
                             for rid, item in sorted(queue.items())
                             if str(item.get("created", ""))[:10] >= TRIAL["start"]) if p["hits"]]

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "tools/research/source_index.py",
        "request": ["EXT-KRES-ECO-20261211-001", "EXT-KRES-ECO-20261219-001"],
        "note": "Nur lesend, nicht kanonisch, kein Register. Probephase: meldet nur, lehnt nichts ab, erzwingt nichts.",
        "trial": TRIAL,
        "inputs": {"queue_entries": len(queue), "candidates": len(candidates), "kg_ref": kg_ref},
        "rules": {"overlap_threshold": threshold, "foundational_share_gt": foundational_share,
                  "identity_order": ["doi", "arxiv", "pmid/pmcid", "dataset (zenodo)", "url"]},
        "summary": {"sources": len(index), "foundational": len(foundational), "overlap_pairs": len(overlaps),
                    "overlap_pairs_linked": sum(o["linked"] for o in overlaps),
                    "overlap_pairs_cross_project": sum(o["cross_project"] for o in overlaps),
                    "precheck_entries_with_hits": len(prechecks)},
        "foundational": [{"source": k, "candidates": len(index[k])} for k in foundational],
        "overlaps": overlaps,
        "precheck": prechecks,
        "index": {k: sorted(index[k]) for k in sorted(index)},
    }


def precheck(item: dict[str, Any], queue: dict[str, dict[str, Any]], candidates: dict[str, dict[str, Any]], *,
             foundational: set[str], threshold: int = OVERLAP_THRESHOLD) -> dict[str, Any]:
    """Meldende Vorprüfung eines Queue-Eintrags gegen alle Projekte; lehnt nie ab."""
    rid = item.get("id")
    project = item.get("source_project")
    own = set(candidates.get(rid, {}).get("sources", set()))
    own |= extract_sources(" ".join(str(item.get(k) or "") for k in ("question", "real_world_anchor", "why_now")))
    own -= foundational
    related = set(item.get("related_research_ids") or [])
    hits = []
    created = str(item.get("created") or "")
    for other, cand in sorted(candidates.items()):
        if other == rid:
            continue
        other_created = str((queue.get(other) or {}).get("created") or "")
        if created and other_created and other_created > created:
            continue  # nur Vorgänger: was es beim Anlegen schon gab
        shared = own & (cand["sources"] - foundational)
        if len(shared) >= threshold:
            hits.append({"id": other, "project": cand["project"], "reason": "shared-sources", "shared_count": len(shared),
                         "linked": other in related, "would_require": [] if other in related else ["related_research_ids", "novelty_reason"]})
    anchor = normalize_anchor(item.get("real_world_anchor"))
    if anchor:
        for other, entry in sorted(queue.items()):
            if other != rid and entry.get("source_project") != project and normalize_anchor(entry.get("real_world_anchor")) == anchor:
                hits.append({"id": other, "project": entry.get("source_project"), "reason": "same-real-world-anchor",
                             "linked": other in related})
    return {"id": rid, "project": project, "created": item.get("created"), "mode": TRIAL["mode"], "hits": hits}


def _dump(data: Any) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False, sort_keys=False) + "\n"


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("build", "check"):
        p = sub.add_parser(name)
        p.add_argument("--kg", required=True, type=Path, help="Klon von kueper-knowledge-graph")
        p.add_argument("--queue", type=Path, default=ROOT / "research/queue")
        if name == "build":
            p.add_argument("--kg-ref", default=None)
            p.add_argument("--out", type=Path, default=ROOT / "research/source-index.json")
        else:
            p.add_argument("entry", type=Path, help="Queue-Eintrag (JSON)")
    args = parser.parse_args(list(argv) if argv is not None else None)
    queue = load_queue(args.queue)
    candidates = load_candidates(args.kg / "research/candidates", queue)
    if args.cmd == "build":
        data = build_index(queue, candidates, kg_ref=args.kg_ref)
        args.out.write_text(_dump(data), encoding="utf-8")
        print(json.dumps(data["summary"], ensure_ascii=False))
        return 0
    data = build_index(queue, candidates)
    entry = json.loads(args.entry.read_text(encoding="utf-8"))
    print(_dump(precheck(entry, queue, candidates, foundational={f["source"] for f in data["foundational"]})), end="")
    return 0  # Probephase: nie ablehnen


if __name__ == "__main__":
    sys.exit(main())
