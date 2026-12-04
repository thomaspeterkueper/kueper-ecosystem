---
id: EXT-ECO-ECO-20261203-001
title: Fälligkeitsscanner für dokumenteigene KUE/OTA-Reviews prüfen und gegebenenfalls anbinden
status: done
Erledigt: 2026-12-04
source: ECO
target: ECO
created: 2026-12-03
requested_by: T.P.K.
priority: medium
cost_policy: prefer_off_peak
estimated_effort: medium
affects: [ECO, KUE, OTA]
supersedes: []
---

# Dokument-Reviews – zentrale Fälligkeitsverarbeitung nachweisen

## Anlass

Die akzeptierte Entscheidung `decisions/ECO-ARC-0037-2026-DE.md` definiert dokumenteigene `review.next`-Fälligkeiten und tägliche, begrenzte Begutachtung. Am 03.12.2026 konnten Metadaten, Reviews und Task-Infrastruktur bestätigt werden, jedoch kein vollständiger aktiver Fälligkeitsscanner für KUE/OTA und kein End-to-End-Betriebsnachweis. Die vorhandenen OTA-Evidence-/Workqueue-Sweeps und die PR-Review-Automation erfüllen diese Anforderung nicht.

## Gewünschte Änderung

1. Prüfe, ob außerhalb der hier bereits inspizierten GitHub-Workflows ein dedizierter Dokument-Review-Prozess (beispielsweise ein bestehender zentraler Claude-Auftrag) läuft. Bestehende Funktion bevorzugen; kein neues konkurrierendes Scheduler-System.
2. Falls vorhanden: dokumentiere Aufruf, Fälligkeitslogik, Logs und mindestens einen nachvollziehbaren End-to-End-Lauf. Falls nicht: integriere deterministische Due-Discovery in die bestehende Ökosystem-Task-Pipeline mit Kosten-/Lease-/Dedup-Schutz.
3. Berücksichtige Dokumente ohne Review-Block, `review.next`, `review.abgeschlossen` und OTA-Status `ARCHIVIERT`. Bericht unter `reviews/YYYY-MM-DD-<signatur>.md`, danach `review.last/next` im Originaldokument über Branch/PR fortschreiben.
4. Lege Tests für fällige/nicht fällige, fehlende Metadaten, Nullbefund, fehlgeschlagene Läufe und Duplicate-Prevention an.

## Abnahme

- Aktiver Mechanismus ist mit Codepfad, Zeitplan, Lauf- und Ergebnisspuren verifiziert.
- Beispiel mit Jericho/Thaniyah aus `overtime-archive.org/src/content/documents/OTA-SCI-0010-2025-DE.md` berücksichtigt (Fälligkeit 2027-01-02; nicht vorziehen und `review.last` nicht ohne Prüfung erhöhen).
- Keine eigene ChatGPT-Automation pro Dokument und kein unkontrolliertes Überschreiben des Kanons.
- Die autoritative Betriebsanleitung `docs/operations/document-review-mechanism.md` danach mit **verifiziertem** Status aktualisieren.

## Quellen

- `decisions/ECO-ARC-0037-2026-DE.md`
- `docs/operations/document-review-mechanism.md`
- `overtime-archive.org/external-tasks/open/OTA-REQ-20261202-jericho-thaniyah-monatsreview.md`

## Abschluss

Status: done  
Erledigt: 2026-12-04  
Umgesetzt: bestehenden Mechanismus bevorzugt und verifiziert – geplante Claude-Aufgabe „KUE/OTA-Dokumente begutachten“ (täglich 02:59 Europe/Berlin) mit Aufruf, Fälligkeitslogik, Spuren und End-to-End-Lauf dokumentiert in `docs/operations/document-review-mechanism.md` §4a; dazu lesender Fälligkeitsscanner `tools/doc_review/due_scan.py` mit 15 Tests (Claude-Lauf „Ökosystem-Kreislauf“).

- End-to-End: `OTA-TEC-0030-2091-DE` ohne `review`-Block → Prüfbericht `reviews/2026-12-04-OTA-TEC-0030-2091-DE.md` (`70be799`) → Frontmatter `last 2026-12-04`/`next 2027-12-04` in `overtime-archive.org` (`507ce2d`) → Folge-Request `OTA-REQ-20261204-004`.
- Jericho/Thaniyah (`OTA-SCI-0010-2025-DE`): `next 2027-01-02` unverändert, vom Scanner als nicht fällig geführt; Test deckt den Stichtag ab.
- Tests: fällig/nicht fällig, fehlender Block, ungültige Metadaten, abgeschlossen, archiviert, Nullbefund, fehlgeschlagener Lauf (stabile Einheit), Doppel-Vergabe (Bericht nach `review.last`), doppelte Signatur, Reihenfolge, nur lesend.
- Kein neuer Scheduler, keine Übergabe in den DeepSeek-Taskbus (Begutachtung bleibt Claude-Lauf nach ECO-ARC-0037), keine Änderung an Dokumenten.
- Offen für Thomas: 24-Monats-Intervall „stabile Grundlagen“ im Auftrag der Aufgabe gegenüber 12-Monats-Obergrenze in der Betriebsanleitung §2.
