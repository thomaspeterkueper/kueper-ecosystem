#!/usr/bin/env python3
"""Fälligkeitsscanner für dokumenteigene KUE/OTA-Reviews (ECO-ARC-0037).

Nur lesend: ermittelt aus dem Frontmatter der KUE- und OTA-Dokumente, welche
Dokumente nach ECO-ARC-0037 fällig sind, und gibt eine priorisierte Liste aus.
Er plant nichts selbst ein und schreibt in keine Datei – die Ausführung bleibt
bei der geplanten Claude-Aufgabe „KUE/OTA-Dokumente begutachten“
(docs/operations/document-review-mechanism.md). Der Scanner ist deren
nachprüfbare Fälligkeitslogik und Restbestandszählung.

Regeln (ECO-ARC-0037, document-review-mechanism.md §2):
- kein `review`-Block                      -> fällig (missing), vorrangig
- `review` ohne gültiges `next`             -> fällig (invalid)
- `review.next <= heute`                    -> fällig (due)
- `review.next >  heute`                    -> nicht fällig (scheduled)
- `review.abgeschlossen: true`              -> ausgenommen (closed)
- OTA-Status `ARCHIVIERT`                   -> ausgenommen (archived)
- Prüfbericht `reviews/<datum>-<signatur>.md` mit Datum nach `review.last`
  (bzw. bei fehlendem Block überhaupt vorhanden), Dokument aber noch nicht
  fortgeschrieben                           -> in Arbeit (pending), nicht erneut
  vergeben (Doppel-Vergabe-Schutz)

Arbeitseinheit: genau eine je Signatur und Fälligkeitsgeneration,
Schlüssel `<signatur>@<review.next|none>`. Solange das Dokument nicht
fortgeschrieben ist, bleibt der Schlüssel gleich (idempotent); ein
fehlgeschlagener Lauf verschiebt die Fälligkeit nicht.

Datumsgrenze: Europe/Berlin (wie die geplanten Läufe), per --today
überschreibbar.

    python3 tools/doc_review/due_scan.py --kue ../kueper.com/src/content/kue \\
        --ota ../overtime-archive.org/src/content/documents --reviews reviews [--json] [--limit N]

Nur stdlib, kein Netzwerk.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REPORT_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)\.md$")
EXCLUDED = ("closed", "archived", "scheduled", "pending")
RANK = {"missing": 0, "invalid": 1, "due": 2}


def _scalar(raw: str):
    value = raw.strip()
    if " #" in value and not value.startswith(("'", '"')):
        value = value.split(" #", 1)[0].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    low = value.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("", "null", "~"):
        return None
    return value


def parse_frontmatter(text: str):
    """Liest Top-Level-Skalare und den Block `review` aus YAML-Frontmatter.

    Gibt None zurück, wenn kein Frontmatter vorhanden ist. Bewusst minimal:
    nur die Felder, die für die Fälligkeit nötig sind.
    """
    if not text.startswith("---"):
        return None
    lines = text.splitlines()
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None
    data: dict = {}
    current = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            current = None
            if ":" not in line:
                continue
            key, _, rest = line.partition(":")
            key = key.strip()
            if rest.strip() == "":
                data[key] = {}
                current = key
            else:
                data[key] = _scalar(rest)
        elif current is not None and ":" in line:
            key, _, rest = line.strip().partition(":")
            if isinstance(data.get(current), dict):
                data[current][key.strip()] = _scalar(rest)
    return data


def _parse_date(value):
    if isinstance(value, str) and ISO_DATE.match(value.strip()):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def signature_of(meta: dict | None, path: str) -> str:
    if meta:
        for key in ("signature", "signatur", "id"):
            value = meta.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return os.path.splitext(os.path.basename(path))[0].upper()


def latest_reports(reviews_dir: str | None) -> dict:
    """Signatur -> jüngstes Berichtsdatum aus reviews/<datum>-<signatur>.md."""
    out: dict = {}
    if not reviews_dir or not os.path.isdir(reviews_dir):
        return out
    for name in os.listdir(reviews_dir):
        m = REPORT_NAME.match(name)
        if not m:
            continue
        d = _parse_date(m.group(1))
        if d is None:
            continue
        sig = m.group(2).upper()
        if sig not in out or d > out[sig]:
            out[sig] = d
    return out


def classify(meta, sig: str, collection: str, today: date, reports: dict) -> dict:
    review = meta.get("review") if isinstance(meta, dict) else None
    status = meta.get("status") if isinstance(meta, dict) else None
    item = {"signature": sig, "collection": collection, "next": None, "last": None}

    if collection == "OTA" and isinstance(status, str) and status.strip().upper() == "ARCHIVIERT":
        item["state"] = "archived"
    elif not isinstance(review, dict) or not review:
        item["state"] = "missing"
    elif review.get("abgeschlossen") is True:
        item["state"] = "closed"
    else:
        nxt = _parse_date(review.get("next"))
        last = _parse_date(review.get("last"))
        item["next"] = nxt.isoformat() if nxt else None
        item["last"] = last.isoformat() if last else None
        if nxt is None:
            item["state"] = "invalid"
        elif nxt > today:
            item["state"] = "scheduled"
        else:
            item["state"] = "due"

    if item["state"] in RANK:
        report = reports.get(sig.upper())
        last = _parse_date(item["last"]) if item["last"] else None
        if report is not None and (last is None or report > last):
            item["state"] = "pending"
            item["report"] = report.isoformat()

    item["key"] = f"{sig}@{item['next'] or 'none'}"
    return item


def scan_dir(root: str, collection: str, today: date, reports: dict) -> list:
    items = []
    if not root or not os.path.isdir(root):
        return items
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith(".md") or name.lower() in ("readme.md", "index.md"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8", errors="replace") as fh:
                meta = parse_frontmatter(fh.read())
            sig = signature_of(meta, path)
            item = classify(meta or {}, sig, collection, today, reports)
            item["path"] = os.path.relpath(path, root)
            items.append(item)
    return items


def prioritize(items: list) -> list:
    """Fällige Arbeitseinheiten: fehlender Block, ungültig, dann ältestes next."""
    seen = set()
    due = []
    for it in items:
        if it["state"] not in RANK or it["key"] in seen:
            continue
        seen.add(it["key"])
        due.append(it)
    return sorted(due, key=lambda it: (RANK[it["state"]], it["next"] or "", it["signature"]))


def summarize(items: list) -> dict:
    counts: dict = {}
    for it in items:
        bucket = counts.setdefault(it["collection"], {})
        bucket[it["state"]] = bucket.get(it["state"], 0) + 1
    return counts


def berlin_today() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Europe/Berlin")).date()
    except Exception:  # pragma: no cover – Fallback ohne tzdata
        return date.today()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kue", help="Pfad zu kueper.com/src/content/kue")
    ap.add_argument("--ota", help="Pfad zu overtime-archive.org/src/content/documents")
    ap.add_argument("--reviews", help="Pfad zu kueper-ecosystem/reviews (Doppel-Vergabe-Schutz)")
    ap.add_argument("--today", help="Stichtag YYYY-MM-DD (Standard: heute, Europe/Berlin)")
    ap.add_argument("--limit", type=int, default=0, help="nur die ersten N fälligen Einheiten ausgeben")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    today = _parse_date(args.today) if args.today else berlin_today()
    if today is None:
        ap.error("--today muss YYYY-MM-DD sein")
    if not args.kue and not args.ota:
        ap.error("mindestens --kue oder --ota angeben")

    reports = latest_reports(args.reviews)
    items = scan_dir(args.kue, "KUE", today, reports) + scan_dir(args.ota, "OTA", today, reports)
    queue = prioritize(items)
    shown = queue[: args.limit] if args.limit else queue
    result = {"today": today.isoformat(), "counts": summarize(items), "due_total": len(queue), "due": shown}

    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        print(f"Stichtag {result['today']} – fällig: {len(queue)}")
        for coll, bucket in sorted(result["counts"].items()):
            print(f"  {coll}: " + ", ".join(f"{k}={v}" for k, v in sorted(bucket.items())))
        for it in shown:
            print(f"  {it['state']:8} {it['next'] or '-':10} {it['collection']} {it['signature']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
