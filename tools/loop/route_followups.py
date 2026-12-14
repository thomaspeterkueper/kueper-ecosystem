#!/usr/bin/env python3
"""Route structured follow-up requests created by autonomous project agents.

A project agent may write JSON request envelopes to `.kueper/outbox/`. This router
validates the envelope against the ecosystem registry, applies recursion/deduplication
limits, and creates a canonical External Task in the target repository.

Known fingerprints and default branches are cached per repository for one run.
Reading every External Task of a target once per envelope exhausted the GitHub
API rate limit (Autonomous Loop failure 08.12.2026, run 48002646231). If the
limit is hit anyway, routing stops and reports what it managed to route: an
envelope stays in its outbox until the cleanup has found its fingerprint, so
the next run continues with the rest.
"""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "registry" / "projects.json"
MAX_DEPTH = int(os.environ.get("KUEPER_MAX_FOLLOWUP_DEPTH", "3"))
MAX_ROUTES = int(os.environ.get("KUEPER_MAX_FOLLOWUPS", "10"))
VALID_COST_POLICIES = {"immediate", "normal", "prefer_off_peak", "off_peak_only"}
VALID_EFFORT = {"low", "medium", "high"}
VALID_PRIORITIES = {"low", "medium", "high", "critical"}
# Agenten und Claude-Läufe schreiben häufig "normal" (wie in External Tasks üblich);
# der Task-Bus kennt nur low/medium/high/critical. Aliase werden vor der Prüfung
# abgebildet, statt den Umschlag zu verwerfen.
PRIORITY_ALIASES = {"normal": "medium"}


def normalize_priority(raw: Any) -> str:
    value = str(raw if raw is not None else "medium").strip().lower() or "medium"
    return PRIORITY_ALIASES.get(value, value)


class RateLimited(RuntimeError):
    """GitHub refused the request because a rate limit is exhausted."""


def is_rate_limit(code: int, payload: str) -> bool:
    if code not in (403, 429):
        return False
    lowered = payload.lower()
    return "rate limit" in lowered or "abuse detection" in lowered


def gh(token: str, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode(errors="replace")
        if is_rate_limit(exc.code, payload):
            raise RateLimited(f"GitHub {method} {path}: HTTP {exc.code}: {payload}") from exc
        raise RuntimeError(f"GitHub {method} {path}: HTTP {exc.code}: {payload}") from exc


def codes() -> dict[str, str]:
    return {
        "ecosystem": "ECO", "knowledge-graph": "KG", "ssf": "SSF", "noxia": "NOXIA",
        "engineering": "ENG", "noxia-universe": "NXU", "mishkenaz": "MISH", "omnizedenz": "OMNI",
        "avi-modell": "AVI", "contracomology": "CONTRA", "kueper-archive-schema": "ARCH",
        "endia": "ENDIA", "zereya": "ZEREYA", "davaru": "DAVARU",
        "fluide-hermeneutik": "FLHERM", "resonanz-ethik": "RESETH",
        "kueper-com": "KUE", "ota": "OTA", "products": "PROD", "research": "KRES", "resonanz-linguistik": "RESLING", "chronoglyphik": "CHG",
        "thomas-kueper-de": "TKD",
    }


def registry() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    by_id, by_code = {}, {}
    for p in data["projects"]:
        if p.get("enabled", True) and p["id"] in codes():
            q = dict(p)
            q["code"] = codes()[p["id"]]
            by_id[p["id"]] = q
            by_code[q["code"]] = q
    return by_id, by_code


def get_file(token: str, repo: str, path: str, ref: str) -> dict[str, Any] | None:
    p = "/".join(urllib.parse.quote(x, safe="") for x in path.split("/"))
    try:
        return gh(token, "GET", f"/repos/{repo}/contents/{p}?ref={urllib.parse.quote(ref, safe='')}")
    except RateLimited:
        raise
    except RuntimeError as exc:
        if "HTTP 404" in str(exc):
            return None
        raise


def list_dir(token: str, repo: str, path: str, ref: str) -> list[dict[str, Any]]:
    x = get_file(token, repo, path, ref)
    return x if isinstance(x, list) else []


@functools.lru_cache(maxsize=None)
def repo_default(token: str, repo: str) -> str:
    return gh(token, "GET", f"/repos/{repo}")["default_branch"]


def decode(payload: dict[str, Any]) -> str:
    import base64
    return base64.b64decode(payload.get("content", "")).decode()


def fingerprint(source: str, target: str, title: str, requested_change: str) -> str:
    norm = "|".join(x.strip().lower() for x in (source, target, title, requested_change))
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def validate(env: dict[str, Any], source_code: str, by_code: dict[str, dict[str, Any]]) -> list[str]:
    errors = []
    required = ("target", "title", "reason", "requested_change", "expected_result")
    for key in required:
        if not isinstance(env.get(key), str) or not env[key].strip():
            errors.append(f"missing:{key}")
    if env.get("target") not in by_code:
        errors.append("unknown-target")
    if env.get("target") == source_code:
        errors.append("same-source-target")
    depth = env.get("depth", 1)
    if not isinstance(depth, int) or depth < 1 or depth > MAX_DEPTH:
        errors.append("depth-limit")
    if normalize_priority(env.get("priority")) not in VALID_PRIORITIES:
        errors.append("invalid-priority")
    if env.get("cost_policy", "normal") not in VALID_COST_POLICIES:
        errors.append("invalid-cost-policy")
    if env.get("estimated_effort", "medium") not in VALID_EFFORT:
        errors.append("invalid-estimated-effort")
    return errors


def existing_fingerprints(token: str, target: dict[str, Any]) -> set[str]:
    """Fingerprints known in the target; the set is shared for the whole run."""
    return _existing_fingerprints(token, target["repository"])


@functools.lru_cache(maxsize=None)
def _existing_fingerprints(token: str, repository: str) -> set[str]:
    branch = repo_default(token, repository)
    found: set[str] = set()
    # rejected zählt mit (EXT-KRES-ECO-20261211-002): Eine Ablehnung ist endgültig für
    # denselben Umschlag; ein geänderter Request (Titel oder requested_change) hat
    # einen anderen Fingerabdruck und wird normal geroutet.
    for state in ("open", "parked", "done", "rejected"):
        for item in list_dir(token, repository, f"external-tasks/{state}", branch):
            if item.get("type") != "file" or not item.get("name", "").endswith(".md"):
                continue
            payload = get_file(token, repository, item["path"], branch)
            if isinstance(payload, dict):
                m = re.search(r"^routing_fingerprint:\s*['\"]?([0-9a-f]+)", decode(payload), re.M)
                if m:
                    found.add(m.group(1))
    return found


def next_id(token: str, source: str, target: dict[str, Any], date: str) -> tuple[str, str]:
    branch = repo_default(token, target["repository"])
    prefix = f"EXT-{source}-{target['code']}-{date.replace('-', '')}-"
    nums = []
    for state in ("open", "parked", "done", "rejected"):
        for item in list_dir(token, target["repository"], f"external-tasks/{state}", branch):
            name = item.get("name", "")
            m = re.match(re.escape(prefix) + r"(\d{3})\.md$", name)
            if m:
                nums.append(int(m.group(1)))
    ident = f"{prefix}{max(nums, default=0) + 1:03d}"
    return ident, branch


def normalize_affects(raw: Any, source: str, target: str) -> list[str]:
    """Keep only known project codes; source and target are always affected.

    Agents sometimes copy template placeholders ("source-code") or file paths into
    `affects`. Those are not project codes and must not reach the External Task.
    """
    allowed = set(codes().values())
    result: list[str] = []
    for code in [source, target, *(raw if isinstance(raw, list) else [])]:
        value = str(code).strip().upper()
        if value in allowed and value not in result:
            result.append(value)
    return result


def markdown(env: dict[str, Any], ident: str, source: str, target: str, fp: str, today: str) -> str:
    affects_s = ", ".join(normalize_affects(env.get("affects"), source, target))
    parent = str(env.get("parent_task") or "")
    depth = int(env.get("depth", 1))
    cost_policy = env.get("cost_policy", "normal")
    estimated_effort = env.get("estimated_effort", "medium")
    return f'''---
id: {ident}
title: {env['title'].strip()}
status: open
source: {source}
target: {target}
created: {today}
requested_by: autonomous-project-loop
priority: {normalize_priority(env.get('priority'))}
cost_policy: {cost_policy}
estimated_effort: {estimated_effort}
affects: [{affects_s}]
routing_fingerprint: {fp}
parent_task: {parent}
routing_depth: {depth}
---

## Anlass

{env['reason'].strip()}

## Gewünschte Änderung

{env['requested_change'].strip()}

## Begründung

Dieser Bedarf wurde im zuständigen Quellprojekt während der autonomen Bearbeitung erkannt und liegt fachlich im Ziel-Repository `{target}`.

## Betroffene Repositories

- `{source}`
- `{target}`

## Erwartetes Ergebnis

{env['expected_result'].strip()}

## Hinweise

Automatisch gerouteter Folge-Request. Parent: `{parent or 'none'}`. Routing-Tiefe: {depth}/{MAX_DEPTH}. Kostenpolicy: `{cost_policy}`. Aufwand: `{estimated_effort}`.
'''


def route_envelope(token: str, source_project: dict[str, Any], env: dict[str, Any], by_code: dict[str, dict[str, Any]]) -> dict[str, Any]:
    source = source_project["code"]
    errors = validate(env, source, by_code)
    if errors:
        return {"result": "rejected-envelope", "errors": errors}
    target = by_code[env["target"]]
    fp = fingerprint(source, target["code"], env["title"], env["requested_change"])
    known = existing_fingerprints(token, target)
    if fp in known:
        return {"result": "duplicate", "fingerprint": fp, "target": target["repository"]}
    today = dt.date.today().isoformat()
    ident, branch = next_id(token, source, target, today)
    path = f"external-tasks/open/{ident}.md"
    content = markdown(env, ident, source, target["code"], fp, today)
    gh(token, "PUT", f"/repos/{target['repository']}/contents/{path}", {
        "message": f"chore(tasks): route {ident}",
        "content": __import__("base64").b64encode(content.encode()).decode(),
        "branch": branch,
    })
    known.add(fp)
    return {"result": "routed", "id": ident, "target": target["repository"], "path": path, "fingerprint": fp}


def round_robin(queues: list[list[Any]]):
    """Yield items alternately from each queue until all are exhausted.

    The routing cap (MAX_ROUTES) used to be consumed in registry order, so a
    project with a large outbox backlog (e.g. noxiagame) starved every project
    listed after it. Interleaving gives each source a turn per round.
    """
    positions = [0] * len(queues)
    remaining = True
    while remaining:
        remaining = False
        for idx, queue in enumerate(queues):
            if positions[idx] < len(queue):
                yield idx, queue[positions[idx]]
                positions[idx] += 1
                remaining = True


def main() -> int:
    token = os.environ.get("KUEPER_BOT_TOKEN")
    if not token:
        raise SystemExit("KUEPER_BOT_TOKEN is required")
    by_id, by_code = registry()
    results = []
    routed = 0
    sources: list[tuple[dict[str, Any], str]] = []
    queues: list[list[dict[str, Any]]] = []
    stopped = None
    try:
        for source_project in by_id.values():
            repo = source_project["repository"]
            branch = repo_default(token, repo)
            items = [
                item for item in list_dir(token, repo, ".kueper/outbox", branch)
                if item.get("type") == "file" and item.get("name", "").endswith(".json")
            ]
            sources.append((source_project, branch))
            queues.append(items)
        for idx, item in round_robin(queues):
            if routed >= MAX_ROUTES:
                break
            source_project, branch = sources[idx]
            repo = source_project["repository"]
            payload = get_file(token, repo, item["path"], branch)
            if not isinstance(payload, dict):
                continue
            try:
                env = json.loads(decode(payload))
            except Exception as exc:
                results.append({"source": repo, "file": item["path"], "result": "invalid-json", "error": str(exc)})
                continue
            result = route_envelope(token, source_project, env, by_code)
            result.update({"source": repo, "file": item["path"]})
            results.append(result)
            if result["result"] == "routed":
                routed += 1
    except RateLimited as exc:
        stopped = {"reason": "rate-limit", "detail": str(exc)[:500]}
    report = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "routed": routed, "results": results}
    if stopped is not None:
        report["stopped"] = stopped
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
