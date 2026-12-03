---
id: EXT-ECO-ECO-20261203-001
title: Fälligkeitsscanner für dokumenteigene KUE/OTA-Reviews prüfen und gegebenenfalls anbinden
status: open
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
