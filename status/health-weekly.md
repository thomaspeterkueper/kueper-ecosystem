# Wöchentlicher Gesundheitsbericht

Stand: 2026-12-07T16:56:27+00:00 – erzeugt von `tools/ops/weekly_health.py` (ECO-OPS-20261028-weekly-health). Pfeile vergleichen mit dem Bericht vom 2026-11-13.

## Was als Nächstes dran ist

1. thomaspeterkueper/kueper-ecosystem: Workflow „KUEPER Credential Health“ nur 0% grün (0/3), derzeit rot – Letzten roten Lauf von „KUEPER Credential Health“ in thomaspeterkueper/kueper-ecosystem ansehen; gleicher Fehler in Folge → Task anlegen.
2. thomaspeterkueper/kueper-ecosystem: Workflow „OTA Workqueue Research“ nur 57% grün (4/7), derzeit rot – Letzten roten Lauf von „OTA Workqueue Research“ in thomaspeterkueper/kueper-ecosystem ansehen; gleicher Fehler in Folge → Task anlegen.
3. thomaspeterkueper/kueper-ecosystem: 9 offene PR(s) älter als 30 Tage – Alte PRs in thomaspeterkueper/kueper-ecosystem sichten: übernehmen, neu aufsetzen oder schließen.

## Repositories (7 Tage)

| Repo | Workflows grün | längste Rotphase | PRs 0–7 / 8–30 / >30 | Branches |
| --- | --- | --- | --- | --- |
| thomaspeterkueper/kueper-ecosystem | 93% (154/165) | 113 h | 0 / 11 / 9 | 338 |
| thomaspeterkueper/noxiagame | nicht erhoben (HTTP 403) | – | – | – |
| thomaspeterkueper/kueper-engineering | nicht erhoben (HTTP 403) | – | – | – |
| thomaspeterkueper/solarsciencefoundation | 100% (25/25) | 0 h | 1 / 3 / 7 | 128 |
| thomaspeterkueper/kueper-knowledge-graph | nicht erhoben (HTTP 403) | – | – | – |
| thomaspeterkueper/overtime-archive.org | 95% (170/179) | 30 h | 1 / 3 / 6 | 426 |
| thomaspeterkueper/kueper.com | 100% (33/33) | 0 h | 2 / 4 / 6 | 169 |
| thomaspeterkueper/thomas-kueper.de | keine Läufe | 0 h | 0 / 1 / 1 | 51 |
| thomaspeterkueper/noxia-universe | nicht erhoben (HTTP 403) | – | – | – |
| thomaspeterkueper/mishkenaz.org | keine Läufe | 0 h | 0 / 1 / 2 | 22 |
| thomaspeterkueper/omnizedenz.org | keine Läufe | 0 h | 0 / 2 / 2 | 184 |
| thomaspeterkueper/avi-modell | keine Läufe | 0 h | 0 / 0 / 0 | 27 |
| thomaspeterkueper/contracomology | keine Läufe | 0 h | 0 / 0 / 1 | 14 |
| thomaspeterkueper/kueper-archive-schema | keine Läufe | 0 h | 0 / 0 / 0 | 1 |
| thomaspeterkueper/endia.de | keine Läufe | 0 h | 0 / 0 / 0 | 2 |
| thomaspeterkueper/zereya.de | keine Läufe | 0 h | 0 / 0 / 0 | 3 |
| thomaspeterkueper/davaru.de | keine Läufe | 0 h | 1 / 0 / 0 | 2 |
| thomaspeterkueper/fluide-hermeneutics.org | keine Läufe | 0 h | 0 / 0 / 0 | 2 |
| thomaspeterkueper/resonanceethics.org | keine Läufe | 0 h | 0 / 1 / 0 | 7 |
| thomaspeterkueper/buecherwelten | nicht erhoben (HTTP 403) | – | – | – |
| thomaspeterkueper/kueper-products | nicht erhoben (HTTP 403) | – | – | – |

Workflows unter 80 % grün:

- thomaspeterkueper/kueper-ecosystem – OTA Workqueue Research: 57% (4/7), längste Rotphase 52 h – derzeit rot
- thomaspeterkueper/kueper-ecosystem – KUEPER Credential Health: 0% (0/3), längste Rotphase 83 h – derzeit rot

## External Tasks (dieses Repo, `external-tasks/open`)

0–7 Tage: 2 · 8–30 Tage: 0 · über 30 Tage: 0 ↓

## Research-Queue

349 Einträge ↑, neuester vom 2026-12-04.

| Status | Anzahl | Vorwoche |
| --- | --- | --- |
| `candidate-pr` | 105 ↑ | 104 |
| `queued` | 73 ↑ | 37 |
| `consumer-requests` | 65 ↑ | 22 |
| `needs-review` | 59 ↑ | 51 |
| `validation-error` | 36 → | 36 |
| `reconciled` | 6 → | 6 |
| `validated-no-action` | 5 ↑ | 3 |

Häufigste Fehlergründe (`needs-review`, `validation-error`):

1. 46× `API Error: 402 Insufficient Balance`
2. 7× `candidate for philosophy-comparative lacks a strong source type marker`
3. 5× `[Errno 7] Argument list too long: 'node'`

Neue Einträge je ISO-Woche (seit 8 Wochen): 2026-W42: 20, 2026-W43: 15, 2026-W44: 11, 2026-W45: 23, 2026-W46: 31, 2026-W47: 24, 2026-W48: 31, 2026-W49: 19

| Evidenzprofil | Einträge | needs-review | Anteil |
| --- | --- | --- | --- |
| philosophy-comparative | 34 | 11 | 32% |
| science | 26 | 8 | 31% |
| ohne Profil | 22 | 6 | 27% |
| technical-scientific | 21 | 5 | 24% |
| general | 21 | 4 | 19% |
| avi-theoretical-cosmology | 16 | 3 | 19% |
| worldbuilding-scientific | 56 | 10 | 18% |
| ota-archive-evidence | 130 | 11 | 8% |
| historical-linguistic | 15 | 1 | 7% |

## Task-Bus

Entfällt – Thomas hat am 02.12.2026 entschieden, keine Kennzahlen-RPC für den Task-Bus anzulegen (ECO-OPS-20261028-weekly-health, Punkt 3).
