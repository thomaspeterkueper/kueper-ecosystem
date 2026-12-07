#!/usr/bin/env python3
"""Regression coverage for KUEPER Engineering ecosystem routing."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_engineering_is_a_canonical_followup_target() -> None:
    router = load_module(ROOT / "tools" / "loop" / "route_followups.py", "route_followups")
    by_id, by_code = router.registry()

    assert router.codes()["engineering"] == "ENG"
    assert by_id["engineering"]["repository"] == "thomaspeterkueper/kueper-engineering"
    assert by_code["ENG"]["id"] == "engineering"

    envelope = {
        "target": "ENG",
        "title": "Resolve engineering dependency",
        "reason": "A concrete technical dependency was found",
        "requested_change": "Define the engineering-owned technical contract",
        "expected_result": "A stable engineering result exists",
        "priority": "medium",
        "depth": 1,
    }
    assert router.validate(envelope, "NOXIA", by_code) == []


def test_worker_prompt_allows_eng_followups() -> None:
    worker = load_module(ROOT / "tools" / "worker" / "agent_worker_v72.py", "agent_worker_v72")
    assert "ENG" in {code.strip() for code in worker.TARGET_CODES.split(",")}


def test_affects_keeps_only_project_codes() -> None:
    router = load_module(ROOT / "tools" / "loop" / "route_followups.py", "route_followups")

    assert router.normalize_affects(["source-code", "target-code"], "NOXIA", "ENG") == ["NOXIA", "ENG"]
    assert router.normalize_affects(["docs/world/chronomap-erde/"], "NOXIA", "OTA") == ["NOXIA", "OTA"]
    assert router.normalize_affects(["kg", "ECO", "ENG"], "NOXIA", "ENG") == ["NOXIA", "ENG", "KG", "ECO"]
    assert router.normalize_affects(None, "KUE", "KG") == ["KUE", "KG"]

    envelope = {
        "title": "Resolve engineering dependency",
        "reason": "r",
        "requested_change": "c",
        "expected_result": "e",
        "affects": ["source-code", "target-code"],
    }
    text = router.markdown(envelope, "EXT-NOXIA-ENG-20261115-001", "NOXIA", "ENG", "abc", "2026-11-15")
    assert "affects: [NOXIA, ENG]" in text


def test_priority_normal_is_accepted_as_medium() -> None:
    router = load_module(ROOT / "tools" / "loop" / "route_followups.py", "route_followups")
    _, by_code = router.registry()
    envelope = {
        "target": "KUE",
        "title": "Ergänzung anfordern",
        "reason": "r",
        "requested_change": "c",
        "expected_result": "e",
        "priority": "normal",
    }
    assert router.validate(envelope, "OTA", by_code) == []
    assert router.normalize_priority("Normal") == "medium"
    assert router.normalize_priority(None) == "medium"
    assert "invalid-priority" in router.validate({**envelope, "priority": "urgent"}, "OTA", by_code)
    text = router.markdown(envelope, "EXT-OTA-KUE-20261207-001", "OTA", "KUE", "abc", "2026-12-07")
    assert "priority: medium" in text


def test_round_robin_interleaves_sources() -> None:
    router = load_module(ROOT / "tools" / "loop" / "route_followups.py", "route_followups")
    order = list(router.round_robin([["a1", "a2", "a3"], [], ["c1"], ["d1", "d2"]]))
    assert order == [(0, "a1"), (2, "c1"), (3, "d1"), (0, "a2"), (3, "d2"), (0, "a3")]
    assert list(router.round_robin([])) == []


def test_large_backlog_does_not_starve_later_sources() -> None:
    """A source with more envelopes than MAX_ROUTES must not block later sources."""
    import io
    import json as _json
    from contextlib import redirect_stdout

    router = load_module(ROOT / "tools" / "loop" / "route_followups.py", "route_followups")
    by_id = {
        "noxia": {"id": "noxia", "repository": "o/noxia"},
        "ota": {"id": "ota", "repository": "o/ota"},
    }
    outboxes = {
        "o/noxia": [{"type": "file", "name": f"n{i}.json", "path": f".kueper/outbox/n{i}.json"} for i in range(15)],
        "o/ota": [{"type": "file", "name": "a.json", "path": ".kueper/outbox/a.json"}],
    }
    routed_sources: list[str] = []

    router.registry = lambda: (by_id, {})
    router.repo_default = lambda token, repo: "main"
    router.list_dir = lambda token, repo, path, ref: outboxes[repo]
    router.get_file = lambda token, repo, path, ref: {"content": ""}
    router.decode = lambda payload: _json.dumps({"title": "t"})

    def fake_route(token, source_project, env, by_code):
        routed_sources.append(source_project["id"])
        return {"result": "routed"}

    router.route_envelope = fake_route
    router.MAX_ROUTES = 3
    import os as _os
    old = _os.environ.get("KUEPER_BOT_TOKEN")
    _os.environ["KUEPER_BOT_TOKEN"] = "x"
    try:
        with redirect_stdout(io.StringIO()) as out:
            router.main()
    finally:
        if old is None:
            _os.environ.pop("KUEPER_BOT_TOKEN", None)
        else:
            _os.environ["KUEPER_BOT_TOKEN"] = old
    assert routed_sources == ["noxia", "ota", "noxia"]
    assert _json.loads(out.getvalue())["routed"] == 3
