---
id: ECO-OPS-governance-sweep
title: Governance-Sweep – offene Funde (rollierend)
status: open
created: 2026-12-09
requested_by: tools/governance/sweep.py
priority: low
type: operations / governance
---

# ECO-OPS-governance-sweep – Governance-Sweep: offene Funde

## Anlass

Rollierende Sammel-Task des täglichen Governance-Sweeps (`tools/governance/sweep.py`, ECO-ARC-0027/0034: reine Beobachtung, keine automatische Entscheidung). Sie wird bei jedem Lauf aktualisiert statt neu angelegt und nach `external-tasks/done/` verschoben, sobald der Sweep keine Funde mehr meldet (ECO-OPS-20261028-sweep-dedup).

Zuletzt geändert: 2026-12-13. Vollständiger Bericht: `status/governance-sweep.md`.

## Gewünschte Änderung

Jeden Punkt prüfen und beheben, bewusst zurückstellen oder als Falschmeldung erkennen (dann den Check in `tools/governance/sweep.py` anpassen):

<!-- sweep-findings:start -->
- **[info] task_addressed_to_eco** (seit 2026-12-13): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261209-002.md <!-- id:1e303d7b5231 -->
- **[info] task_addressed_to_eco** (seit 2026-12-13): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261210-002.md <!-- id:98a35a11b5ef -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-001.md <!-- id:6b1088d58591 -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-002.md <!-- id:47db117d5881 -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-003.md <!-- id:7c533ceba32f -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-004.md <!-- id:d5d1058cdb05 -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-005.md <!-- id:a8e7f0dbb1f8 -->
- **[info] task_addressed_to_eco** (seit 2026-12-11): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261211-006.md <!-- id:5496e013abb6 -->
<!-- sweep-findings:end -->

## Erwartetes Ergebnis

Der Sweep meldet keine Funde mehr; die Datei wandert dann von selbst nach `done/`.
