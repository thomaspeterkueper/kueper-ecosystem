---
id: ECO-OPS-20270101-outbox-zustellung
title: Umschläge in .kueper/outbox werden seit dem 18.12.2026 nicht mehr zugestellt
status: parked
created: 2027-01-01
requested_by: Claude (Ökosystem-Kreislauf)
priority: high
---

# ECO-OPS-20270101-outbox-zustellung – Umschläge werden nicht mehr zugestellt

Claude-Status: wartet auf Thomas

## Anlass

Der Workflow „KUEPER Autonomous Ecosystem Loop“ ist seit dem 18.12.2026, 06:28 Uhr von Hand abgeschaltet, zusammen mit Agent Worker, Recherche-Workflows und Canon Conflict Loop; das automatische PR-Review schon seit dem 17.12. Der Loop hat auch die Umschläge aus `.kueper/outbox/` als Tasks in die Ziel-Repos gelegt. Das übernimmt seitdem niemand. Die Claude-Läufe legen weiter Umschläge ab, wie ihr Auftrag es verlangt.

Abgleich am 01.01.2027 über die Kennung `routing_fingerprint`, in den Repos, die der Lauf lesen konnte:

| Stand | Anzahl |
| --- | --- |
| gültig, aber im Ziel nicht vorhanden | 26, davon 23 mit Datum ab 19.12.2026 |
| Ziel `kueper-research`, nicht prüfbar | 9 |
| Ziel unbekannt für den Router (`BW`, `ecosystem`) | 2 |

Nicht erfasst sind die Outboxen von `kueper-research`, `resonanz-linguistik` und `chronoglyphik`. Umschläge, die jemand von Hand unter anderem Namen übertragen hat, können in den 26 enthalten sein.

`docs/operations/claude-laeufe.md` sagt im Abschnitt „Arbeitsteilung“ noch, alle Workflows seien aktiv.

## Gewünschte Änderung

Die Zustellung wieder sicherstellen, ohne etwas einzuschalten, das Thomas bewusst abgeschaltet hat. Danach den Rückstand zustellen und `claude-laeufe.md` angleichen.

## Rückfrage

Wer stellt die Umschläge künftig zu?

1. **Claude-Lauf 1 (Empfehlung):** Der Lauf legt Umschläge selbst als Task ins Ziel-Repo, höchstens 10 je Lauf, mit derselben Kennung gegen Dubletten. DeepSeek bleibt aus.
2. **Loop wieder einschalten:** Dann laufen auch Ingest in den Task-Bus und Neubewertung geparkter Tasks wieder.
3. **Keine Umschläge mehr:** Claude-Läufe legen Requests direkt in `external-tasks/open/` des Ziel-Repos ab; der Rückstand wird einmal abgearbeitet.

## Geparkt

Geparkt am 01.01.2027 (Claude, Ökosystem-Kreislauf): Das Abschalten war eine Entscheidung des Owners, der Lauf ändert daran nichts.
