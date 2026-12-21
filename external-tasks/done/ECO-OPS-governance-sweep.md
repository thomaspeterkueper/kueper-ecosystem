---
id: ECO-OPS-governance-sweep
title: Governance-Sweep – offene Funde (rollierend)
status: done
created: 2026-12-19
requested_by: tools/governance/sweep.py
priority: low
type: operations / governance
---

# ECO-OPS-governance-sweep – Governance-Sweep: offene Funde

## Anlass

Rollierende Sammel-Task des täglichen Governance-Sweeps (`tools/governance/sweep.py`, ECO-ARC-0027/0034: reine Beobachtung, keine automatische Entscheidung). Sie wird bei jedem Lauf aktualisiert statt neu angelegt und nach `external-tasks/done/` verschoben, sobald der Sweep keine Funde mehr meldet (ECO-OPS-20261028-sweep-dedup).

Zuletzt geändert: 2026-12-21. Vollständiger Bericht: `status/governance-sweep.md`.

## Gewünschte Änderung

Jeden Punkt prüfen und beheben, bewusst zurückstellen oder als Falschmeldung erkennen (dann den Check in `tools/governance/sweep.py` anpassen):

<!-- sweep-findings:start -->
- **[info] task_addressed_to_eco** (seit 2026-12-19): Offener, an ECO adressierter Task in 'ecosystem': EXT-KRES-ECO-20261219-001.md <!-- id:af18669492f1 -->
<!-- sweep-findings:end -->

## Erwartetes Ergebnis

Der Sweep meldet keine Funde mehr; die Datei wandert dann von selbst nach `done/`.

## Erledigt

Status: done
Erledigt: 2026-12-21 (Governance-Sweep: keine Funde mehr)
