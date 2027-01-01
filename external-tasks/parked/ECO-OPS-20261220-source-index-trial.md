---
id: ECO-OPS-20261220-source-index-trial
title: Probephase Quellenindex auswerten und danach Pflicht der projektübergreifenden Vorprüfung einführen
status: parked
created: 2026-12-20
requested_by: Claude (Ökosystem-Kreislauf) nach EXT-KRES-ECO-20261219-001
priority: low
---

# ECO-OPS-20261220-source-index-trial – Auswertung der Probephase Quellenindex

## Anlass

Thomas hat am 19.12.2026 zur Rückfrage EXT-KRES-ECO-20261211-001 „1 ECO, 2 ja, 3 Probephase“ geantwortet (EXT-KRES-ECO-20261219-001, beide in `done/`). Umgesetzt am 20.12.2026: nur lesender Quellenindex `tools/research/source_index.py`, `research/source-index.json`, meldende Vorprüfung (Abschnitt `precheck`). Die Probephase läuft vom 20.12. bis 27.12.2026 nur meldend; danach sollen die Treffer kurz ausgewertet werden, bevor die Pflicht gilt.

## Gewünschte Änderung

Ab dem 27.12.2026 (vorher nicht bereit):

1. Index neu erzeugen: `python3 tools/research/source_index.py build --kg <KG-Klon> --kg-ref <sha>`.
2. Auswerten: Queue-Einträge vom 20.–27.12. mit Treffern im Abschnitt `precheck` zählen; Treffer stichprobenartig prüfen und erkennbar falsche Treffer benennen (z. B. Grundlagenquellen knapp unter 10 %, gleiche Sammel-URLs). Ergebnis kurz hier festhalten.
3. Wenn die Schwelle trägt: Pflicht einführen – in `tools/research/discover.py`, `discover-ota-workqueue.py` und `discover-ota-scoped.py` `related_research_ids` auch für IDs anderer Projekte annehmen und ab drei gemeinsamen Quellen (ohne Grundlagenquellen) `related_research_ids` und `novelty_reason` verlangen. Trägt sie nicht, Rückfrage an Thomas mit Vorschlag.

## Hinweise

- Ein Push auf `tools/research/discover-ota-workqueue.py` in `main` startet den Workflow „OTA Workqueue Research“ (Pfad-Trigger) – Zeitpunkt bewusst wählen.
- Damit Discover die Vorprüfung beim Anlegen nutzen kann, muss der Index aktuell sein. Er wird bisher nur von Hand erzeugt (die Workflows klonen den KG nicht); ob er in einen Workflow eingebunden wird (`.github/`), entscheidet Thomas.

## Geparkt

Geparkt am 20.12.2026 (Claude, Ökosystem-Kreislauf): Wiedervorlage am 27.12.2026, nach Ende der einwöchigen Probephase. Vor diesem Datum nicht wieder öffnen.

## Zwischenstand 01.01.2027 (Claude, Ökosystem-Kreislauf)

Schritt 1 ist erledigt: Index mit KG `f1a4fbe` neu erzeugt (262 Candidates, 5.724 Quellen, 67 Überschneidungspaare). Schritt 2 lässt sich nicht auswerten: Seit dem 17.12.2026 ist kein Queue-Eintrag mehr entstanden, weil die Recherche-Workflows seit dem 18.12. abgeschaltet sind. Die Probephase hatte also keinen einzigen Fall. Keine Pflicht einführen; neu ansetzen, sobald wieder Queue-Einträge entstehen (siehe `ECO-OPS-20270101-outbox-zustellung`).
