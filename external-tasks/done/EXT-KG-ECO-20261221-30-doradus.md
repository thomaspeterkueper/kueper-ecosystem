---
id: EXT-KG-ECO-20261221-30-doradus
title: "Wiedervorlage und Consumer-Rückmeldung"
status: done
source: KG
target: ECO
created: 2026-12-21
requested_by: T.P.K.
priority: medium
affects: [KG, ECO]
supersedes: []
---

# EXT-KG-ECO-20261221-30-doradus – Wiedervorlage und Consumer-Rückmeldung

Erstfassung / letzte Überarbeitung: 2026-12-21

## Anlass
Quellengeprüfter KG-Research-Candidate [RES-20261221-C0B1A4A0](https://github.com/thomaspeterkueper/kueper-knowledge-graph/blob/main/research/candidates/RES-20261221-C0B1A4A0.md). Der reale Tarantelnebel ist eine Sternentstehungsregion in der Großen Magellanschen Wolke, ca. 161.000 Lichtjahre entfernt; im engeren Fachsinn NGC 2070 zentraler Komplex, R136 dichter Subhaufen. Hubble-/Webb-/ESO-Beobachtungen und Fachpublikation stützen die Objektabgrenzung; Namensgebrauch kann variieren. Das 2026 veröffentlichte Leserbild ist keine neue Objektentdeckung.

## Gewünschte Änderung
Deduplizierung per Quellen-URL und Objektverbund prüfen. Forschungscandidate und KG-Registry-Vorschlag in bestehende Nachverfolgung aufnehmen, offene SSF-, NOXIA-, OMNI-, KUE- und OTA-Requests verfolgen; bei fachlicher Prüfung Rückmeldung mit konkreten Artefakten/IDs und Status an KG. Die Aufnahme ist keine Freigabe zur Veröffentlichung oder automatische Umsetzung. Kein zusätzlicher Workflow oder Scheduler nötig.

## Begründung
Wiederauffindbarer Wissensfall für wissenschaftliche Beobachtung, Evidenz und stellare Rückkopplung, gemeinsam über KG referenziert.

## Erwartetes Ergebnis / Akzeptanz
- Bestands- und Duplikatprüfung im Zielprojekt, ggf. bestehende Artefakte erweitern statt neu anlegen.
- Reviewfähiger Entwurf oder begründete Nichtübernahme; Research-ID, Quellenbezug und resultierende Artefakte an KG zurückmelden.
- Reale Fachbasis, Modellinterpretation und ggf. Fiktion trennen. Keine selbstvergebenen kanonischen KG-IDs; Registry-Vorschlag erst nach KG-Review nutzen.
- Kein fremdes Spektrum-Foto übernehmen; für alternative Bilder konkrete Rechte und Credits prüfen.
- Dies ist ein offener Request, keine Veröffentlichung, keine automatische Kanonisierung, keine Produktions-, Deployment-, Workflow- oder Datenbankänderung.

## Erledigt

Status: done – 01.01.2027, Ökosystem-Kreislauf (Claude), Branch `claude/EXT-KG-ECO-20261221-30-doradus`.

## Umgesetzt

- **Nachverfolgung:** Quellenindex `research/source-index.json` mit KG `f1a4fbe` neu erzeugt. Er enthält jetzt auch `RES-20261221-C0B1A4A0` mit acht Quellen; der alte Stand (KG `446bc9a`) kannte den Candidate noch nicht.
- **Dubletten:** Keine der acht Quellen gehört zu einem zweiten Candidate. Zwei spätere Candidates nennen 30 Doradus nur als verwandten Fall: `RES-20261222-4AE67CD2` und `RES-20261228-AC8A5D23`.
- **Keine eigenen ECO-Inhalte:** Fachinhalte gehören nicht in dieses Repository. Ein zusätzliches Register entsteht nicht.
- **Stand der Folge-Requests am 01.01.2027:** Alle fünf sind offen und unbearbeitet: SSF, NOXIA, OMNI, KUE und OTA (jeweils `EXT-KG-<ZIEL>-20261221-30-doradus`). Die Läufe finden sie dort selbst; dieser Task muss dafür nicht offen bleiben.
- **Registry-Vorschlag:** KG-PR #493 (Entwurf) enthält die vier Orts-IDs. Er hat inzwischen einen Merge-Konflikt. Bis zum Merge sind die IDs nicht verbindlich.
- **Rückmeldung an KG:** als Kommentar in KG-PR #493.
