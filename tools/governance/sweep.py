#!/usr/bin/env python3
"""KUEPER governance sweep — read-only drift detector.

Checks the control plane (decisions/, registry/) and every registered
repository's external-tasks/open/ for exactly the pattern of drift found
manually during interactive governance sessions: decisions missing from
the index, superseded decisions without a backlink, near-duplicate
decision titles (the ECO-ARC-0029/0033 incident), registry entries whose
'code' field disagrees with the ECO-ARC-0006 code table, dangling
integration targets, missing governance paths, and tasks addressed to ECO
sitting unprocessed.

This tool never decides anything and never edits decisions or the
registry. It only reports. See ECO-ARC-0027/0034: governance judgement
calls stay with the owner, this is Execution Infrastructure surfacing
what needs a look, not making the call itself.

Output: status/governance-sweep.json (machine-readable) and
status/governance-sweep.md (human-readable), both always overwritten.
A finding is only turned into an External Task in this repository's own
inbox if its stable id was not already present in the previous run's
report -- repeat sweeps of an unresolved issue do not spam new tasks.

Since 02.12.2026 (ECO-OPS-20261028-sweep-dedup) the escalation path is one
rolling file, external-tasks/open/ECO-OPS-governance-sweep.md, which is
updated in place (``--rolling-task``) and moved to done/ once the sweep has no
findings left. Before that it was an EXT-ECO-ECO-<date>-001.md file in this
repository's open/ inbox, so the sweep must not report its own escalation
artifacts back to itself: each run would otherwise escalate the previous
run's escalation (observed as a daily chain from 2026-09-24 to 2026-10-10).
Self-addressed task files (source and target both ECO) are therefore
skipped by the task_addressed_to_eco check; see is_eco_addressed_task.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "registry" / "projects.json"
REGISTRY_SCHEMA = ROOT / "schemas" / "project-registry.schema.json"
DECISIONS = ROOT / "decisions"
STATUS_JSON = ROOT / "status" / "governance-sweep.json"
STATUS_MD = ROOT / "status" / "governance-sweep.md"
ROLLING_TASK_ID = "ECO-OPS-governance-sweep"
ROLLING_OPEN = ROOT / "external-tasks" / "open" / f"{ROLLING_TASK_ID}.md"
ROLLING_DONE = ROOT / "external-tasks" / "done" / f"{ROLLING_TASK_ID}.md"
FINDINGS_START = "<!-- sweep-findings:start -->"
FINDINGS_END = "<!-- sweep-findings:end -->"
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
CONTROL_PLANE_REPO = "thomaspeterkueper/kueper-ecosystem"
API = "https://api.github.com"

CODE_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*$")
DECISION_FILE_PATTERN = re.compile(r"^ECO-ARC-(\d{4})-2026-DE\.md$")


@dataclass
class Finding:
    id: str
    category: str
    severity: str  # "info" | "warning" | "error"
    message: str


@dataclass
class SweepResult:
    generated_at: str
    findings: list[Finding] = field(default_factory=list)

    def add(self, category: str, severity: str, message: str, key: str) -> None:
        fid = hashlib.sha1(f"{category}:{key}".encode("utf-8")).hexdigest()[:12]
        self.findings.append(Finding(fid, category, severity, message))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_valid_roles() -> set[str]:
    """Derive valid roles from the registry schema so the two cannot drift."""
    schema = load_json(REGISTRY_SCHEMA)
    return set(schema["$defs"]["project"]["properties"]["role"]["enum"])


VALID_ROLES = load_valid_roles()


def normalize_title(title: str) -> str:
    t = title.lower()
    t = re.sub(r"[^a-z0-9äöüß ]", " ", t)
    t = re.sub(r"\b(zusammenarbeit|am selben repository|konsolidierte fassung)\b", "", t)
    return re.sub(r"\s+", " ", t).strip()


def parse_decision(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    m = DECISION_FILE_PATTERN.match(path.name)
    number = m.group(1) if m else None
    title_match = re.search(r"^#\s*ECO-ARC-\d{4}-2026-DE\s*—\s*(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else path.stem
    status_match = re.search(r"^Status:\s*(\S+)", text, re.MULTILINE)
    status = status_match.group(1) if status_match else "unknown"
    return {"number": number, "title": title, "status": status, "text": text, "path": path}


def check_decisions(result: SweepResult) -> list[dict[str, Any]]:
    decision_files = sorted(DECISIONS.glob("ECO-ARC-*-2026-DE.md"))
    decisions = [parse_decision(p) for p in decision_files]
    index_text = (DECISIONS / "README.md").read_text(encoding="utf-8")

    # 1. every decision file appears in the index
    for d in decisions:
        marker = f"ECO-ARC-{d['number']}-2026-DE"
        if marker not in index_text:
            result.add(
                "decisions_index_missing", "warning",
                f"{marker} fehlt im Entscheidungs-Index (decisions/README.md).",
                key=marker,
            )

    # 2. superseded decisions should backlink to what superseded them
    for d in decisions:
        if d["status"] == "superseded" and "ECO-ARC-00" not in d["text"].split("superseded", 1)[-1][:400] \
                and not re.search(r"superseded.{0,300}?ECO-ARC-\d{4}", d["text"], re.IGNORECASE | re.DOTALL):
            result.add(
                "superseded_without_backlink", "warning",
                f"ECO-ARC-{d['number']} ist als 'superseded' markiert, aber ohne erkennbaren "
                f"Verweis auf die ablösende Entscheidung im Text.",
                key=d["number"],
            )

    # 3. near-duplicate titles among accepted/active decisions (the 0029/0033 pattern)
    active = [d for d in decisions if d["status"] not in ("superseded", "rejected")]
    seen: dict[str, str] = {}
    for d in active:
        norm = normalize_title(d["title"])
        if not norm:
            continue
        if norm in seen and seen[norm] != d["number"]:
            pair = tuple(sorted([seen[norm], d["number"]]))
            result.add(
                "duplicate_decision_topic", "warning",
                f"ECO-ARC-{pair[0]} und ECO-ARC-{pair[1]} haben nahezu identische Titel "
                f"('{d['title']}') und sind beide aktiv — möglicher Doppel-Kanonisierungsfall "
                f"wie ECO-ARC-0029/0033.",
                key=f"{pair[0]}-{pair[1]}",
            )
        else:
            seen[norm] = d["number"]

    return decisions


def extract_code_table(decisions: list[dict[str, Any]]) -> dict[str, str]:
    codes: dict[str, str] = {}
    zero_six = next((d for d in decisions if d["number"] == "0006"), None)
    if not zero_six:
        return codes
    for line in zero_six["text"].splitlines():
        m = re.match(r"^\|\s*`([A-Z][A-Z0-9]*)`\s*\|\s*`([^`]+)`\s*\|", line)
        if m:
            codes[m.group(1)] = m.group(2)
    return codes


def check_registry(result: SweepResult, code_table: dict[str, str]) -> dict[str, Any]:
    registry = load_json(REGISTRY)
    projects = registry.get("projects", [])
    ids = {p["id"] for p in projects}

    project_codes: dict[str, str] = {}
    for p in projects:
        pid = p["id"]
        if p.get("role") not in VALID_ROLES:
            result.add(
                "registry_invalid_role", "error",
                f"Projekt '{pid}' hat eine unbekannte Rolle: {p.get('role')!r}.",
                key=pid,
            )
        code = p.get("code")
        if code:
            if not CODE_PATTERN.match(code):
                result.add(
                    "registry_invalid_code_format", "error",
                    f"Projekt '{pid}' hat einen Code, der nicht dem Muster entspricht: {code!r}.",
                    key=pid,
                )
            project_codes[pid] = code
        for it in p.get("integrations", []):
            if it.get("target") not in ids:
                result.add(
                    "registry_dangling_integration", "error",
                    f"Projekt '{pid}' referenziert ein nicht existierendes Ziel "
                    f"'{it.get('target')}' in seinen Integrationen.",
                    key=f"{pid}->{it.get('target')}",
                )

    # code table (ECO-ARC-0006) vs registry cross-check
    repo_by_code = {}
    for p in projects:
        c = p.get("code")
        if c:
            repo_by_code[c] = p["repository"].split("/")[-1]
    for code, repo_name in code_table.items():
        actual = repo_by_code.get(code)
        if actual is None:
            result.add(
                "code_table_not_registered", "info",
                f"Code '{code}' ({repo_name}) steht in der ECO-ARC-0006-Tabelle, "
                f"aber kein Registry-Eintrag trägt diesen Code.",
                key=code,
            )
        elif actual != repo_name:
            result.add(
                "code_table_mismatch", "warning",
                f"Code '{code}' zeigt in ECO-ARC-0006 auf '{repo_name}', in der Registry "
                f"aber auf '{actual}'.",
                key=code,
            )
    for pid, code in project_codes.items():
        if code not in code_table:
            result.add(
                "registry_code_not_in_table", "warning",
                f"Projekt '{pid}' trägt Code '{code}', der nicht in der "
                f"ECO-ARC-0006-Codetabelle steht.",
                key=pid,
            )

    return registry


class GitHub:
    def __init__(self, token: str) -> None:
        self.token = token

    # Vorübergehende Netzfehler (z. B. RemoteDisconnected, Lauf 50295766906
    # am 18.12.2026) und 5xx-Antworten werden mit kurzem Backoff wiederholt,
    # statt den ganzen Sweep abbrechen zu lassen.
    RETRIES = 3
    BACKOFF_SECONDS = 2.0
    TIMEOUT_SECONDS = 30

    def get(self, path: str) -> tuple[int, Any]:
        attempt = 0
        while True:
            attempt += 1
            req = urllib.request.Request(API + path)
            req.add_header("Authorization", f"Bearer {self.token}")
            req.add_header("Accept", "application/vnd.github+json")
            try:
                with urllib.request.urlopen(req, timeout=self.TIMEOUT_SECONDS) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                if e.code >= 500 and attempt < self.RETRIES:
                    time.sleep(self.BACKOFF_SECONDS * attempt)
                    continue
                return e.code, None
            except (urllib.error.URLError, http.client.HTTPException,
                    ConnectionError, TimeoutError):
                if attempt < self.RETRIES:
                    time.sleep(self.BACKOFF_SECONDS * attempt)
                    continue
                raise

    def contents(self, repo: str, path: str, ref: str) -> Any:
        st, data = self.get(f"/repos/{repo}/contents/{path}?ref={ref}")
        return data if st == 200 else None

    def text(self, repo: str, path: str, ref: str) -> str | None:
        data = self.contents(repo, path, ref)
        if isinstance(data, dict) and data.get("content"):
            return base64.b64decode(data["content"]).decode("utf-8", "replace")
        return None


def is_eco_addressed_task(text: str) -> bool:
    """True if the file is a task addressed to ECO from another project.

    Self-addressed files (source *and* target ECO) return False: ECO-ARC-0006
    requires source != target, and in the control plane these are exactly the
    sweep's own escalation artifacts. Reporting them made every run escalate
    the previous run's escalation (the EXT-ECO-ECO-<date>-001 daily chain).
    """
    if not re.search(r"^target:\s*ECO\s*$", text, re.MULTILINE):
        return False
    return re.search(r"^source:\s*ECO\s*$", text, re.MULTILINE) is None


def check_repositories(result: SweepResult, registry: dict[str, Any], gh: GitHub) -> None:
    for p in registry.get("projects", []):
        if not p.get("enabled") or p.get("provider") != "github":
            continue
        repo = p["repository"]
        pid = p["id"]
        st, info = gh.get(f"/repos/{repo}")
        if st != 200:
            result.add(
                "repository_unreachable", "error",
                f"Repository '{repo}' (Projekt '{pid}') nicht erreichbar (HTTP {st}).",
                key=pid,
            )
            continue
        branch = info["default_branch"]

        for req_path in p.get("governance", {}).get("required_paths", []):
            if gh.contents(repo, req_path, branch) is None:
                result.add(
                    "governance_path_missing", "warning",
                    f"Projekt '{pid}' fehlt der Pflichtpfad '{req_path}'.",
                    key=f"{pid}:{req_path}",
                )

        listing = gh.contents(repo, "external-tasks/open", branch)
        if isinstance(listing, list):
            for f in listing:
                if not f["name"].endswith(".md"):
                    continue
                text = gh.text(repo, f["path"], branch)
                if text and is_eco_addressed_task(text):
                    result.add(
                        "task_addressed_to_eco", "info",
                        f"Offener, an ECO adressierter Task in '{pid}': {f['name']}",
                        key=f"{pid}:{f['name']}",
                    )


def render_markdown(result: SweepResult) -> str:
    lines = [
        "# Governance-Sweep — Bericht",
        "",
        f"Erzeugt: {result.generated_at}",
        "",
        f"**{len(result.findings)} Fund(e)** — "
        f"{sum(1 for f in result.findings if f.severity == 'error')} error, "
        f"{sum(1 for f in result.findings if f.severity == 'warning')} warning, "
        f"{sum(1 for f in result.findings if f.severity == 'info')} info",
        "",
    ]
    if not result.findings:
        lines.append("Keine Auffälligkeiten.")
        return "\n".join(lines) + "\n"
    by_category: dict[str, list[Finding]] = {}
    for f in result.findings:
        by_category.setdefault(f.category, []).append(f)
    for category, items in sorted(by_category.items()):
        lines.append(f"## {category} ({len(items)})")
        for it in items:
            lines.append(f"- **[{it.severity}]** {it.message}")
        lines.append("")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Rollierende Sammel-Task (ECO-OPS-20261028-sweep-dedup)
# --------------------------------------------------------------------------

def _first_seen(existing: str | None) -> dict[str, str]:
    """Map finding id -> date first listed, read from an existing rolling file."""
    seen: dict[str, str] = {}
    if not existing:
        return seen
    for m in re.finditer(r"\(seit (\d{4}-\d{2}-\d{2})\).*<!-- id:([0-9a-f]+) -->", existing):
        seen[m.group(2)] = m.group(1)
    return seen


def _findings_block(text: str | None) -> str | None:
    if not text or FINDINGS_START not in text or FINDINGS_END not in text:
        return None
    return text.split(FINDINGS_START, 1)[1].split(FINDINGS_END, 1)[0].strip()


def render_findings_block(findings: list[Finding], existing: str | None, today: str) -> str:
    seen = _first_seen(existing)
    ordered = sorted(findings, key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.category, f.message))
    return "\n".join(
        f"- **[{f.severity}] {f.category}** (seit {seen.get(f.id, today)}): {f.message} <!-- id:{f.id} -->"
        for f in ordered
    )


def render_rolling_task(block: str, created: str, today: str, status: str = "open") -> str:
    lines = [
        "---",
        f"id: {ROLLING_TASK_ID}",
        "title: Governance-Sweep – offene Funde (rollierend)",
        f"status: {status}",
        f"created: {created}",
        "requested_by: tools/governance/sweep.py",
        "priority: low",
        "type: operations / governance",
        "---",
        "",
        f"# {ROLLING_TASK_ID} – Governance-Sweep: offene Funde",
        "",
        "## Anlass",
        "",
        "Rollierende Sammel-Task des täglichen Governance-Sweeps (`tools/governance/sweep.py`, "
        "ECO-ARC-0027/0034: reine Beobachtung, keine automatische Entscheidung). Sie wird bei "
        "jedem Lauf aktualisiert statt neu angelegt und nach `external-tasks/done/` verschoben, "
        "sobald der Sweep keine Funde mehr meldet (ECO-OPS-20261028-sweep-dedup).",
        "",
        f"Zuletzt geändert: {today}. Vollständiger Bericht: `status/governance-sweep.md`.",
        "",
        "## Gewünschte Änderung",
        "",
        "Jeden Punkt prüfen und beheben, bewusst zurückstellen oder als Falschmeldung "
        "erkennen (dann den Check in `tools/governance/sweep.py` anpassen):",
        "",
        FINDINGS_START,
        block,
        FINDINGS_END,
        "",
        "## Erwartetes Ergebnis",
        "",
        "Der Sweep meldet keine Funde mehr; die Datei wandert dann von selbst nach `done/`.",
        "",
    ]
    return "\n".join(lines)


def update_rolling_task(findings: list[Finding], today: str,
                        open_path: Path = ROLLING_OPEN, done_path: Path = ROLLING_DONE) -> str:
    """Pflegt genau eine rollierende Datei. Rückgabe: written | unchanged | closed | none."""
    existing = open_path.read_text(encoding="utf-8") if open_path.exists() else None
    if not findings:
        if existing is None:
            return "none"
        created = re.search(r"^created:\s*(\S+)", existing, re.MULTILINE)
        text = render_rolling_task(_findings_block(existing) or "", created.group(1) if created else today,
                                   today, status="done")
        text += f"\n## Erledigt\n\nStatus: done\nErledigt: {today} (Governance-Sweep: keine Funde mehr)\n"
        done_path.parent.mkdir(parents=True, exist_ok=True)
        done_path.write_text(text, encoding="utf-8")
        open_path.unlink()
        return "closed"
    block = render_findings_block(findings, existing, today)
    if existing is not None and _findings_block(existing) == block:
        return "unchanged"
    created = today
    if existing:
        m = re.search(r"^created:\s*(\S+)", existing, re.MULTILINE)
        created = m.group(1) if m else today
    open_path.parent.mkdir(parents=True, exist_ok=True)
    open_path.write_text(render_rolling_task(block, created, today), encoding="utf-8")
    return "written"


def main() -> int:
    result = SweepResult(generated_at=datetime.now(timezone.utc).isoformat())

    decisions = check_decisions(result)
    code_table = extract_code_table(decisions)
    registry = check_registry(result, code_table)

    token = os.environ.get("KUEPER_BOT_TOKEN")
    if token:
        gh = GitHub(token)
        check_repositories(result, registry, gh)
    else:
        result.add(
            "sweep_incomplete", "info",
            "KUEPER_BOT_TOKEN nicht gesetzt — Repository-/Task-Prüfungen übersprungen, "
            "nur lokale Kontrollen (Entscheidungen, Registry) ausgeführt.",
            key="no-token",
        )

    previous_ids: set[str] = set()
    if STATUS_JSON.exists():
        try:
            prev = load_json(STATUS_JSON)
            previous_ids = {f["id"] for f in prev.get("findings", [])}
        except Exception:
            previous_ids = set()

    new_findings = [f for f in result.findings if f.id not in previous_ids]

    STATUS_JSON.parent.mkdir(parents=True, exist_ok=True)
    STATUS_JSON.write_text(
        json.dumps(
            {
                "generated_at": result.generated_at,
                "findings": [f.__dict__ for f in result.findings],
                "new_since_last_run": [f.__dict__ for f in new_findings],
            },
            indent=2, ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    STATUS_MD.write_text(render_markdown(result), encoding="utf-8")

    print(f"{len(result.findings)} Fund(e), davon {len(new_findings)} neu seit letztem Lauf.")
    if "--rolling-task" in sys.argv[1:]:
        state = update_rolling_task(result.findings, result.generated_at[:10])
        print(f"Rollierende Task {ROLLING_TASK_ID}: {state}")
    for f in new_findings:
        print(f"  NEU [{f.severity}] {f.category}: {f.message}")

    # Signal to the workflow whether a new-findings task should be filed.
    gha_output = os.environ.get("GITHUB_OUTPUT")
    if gha_output:
        with open(gha_output, "a", encoding="utf-8") as fh:
            fh.write(f"has_new_findings={'true' if new_findings else 'false'}\n")
    if new_findings:
        (ROOT / ".governance-sweep-new-findings.json").write_text(
            json.dumps([f.__dict__ for f in new_findings], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
