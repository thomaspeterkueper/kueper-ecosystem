# Dokument-Review: Fälligkeiten, Zuständigkeiten und operative Prüfung

**Stand:** 04.12.2026 · **Status:** verifiziert – Ausführung durch die geplante Claude-Aufgabe „KUE/OTA-Dokumente begutachten“, End-to-End-Lauf belegt (§4a); Fälligkeitslogik zusätzlich als lesender Scanner mit Tests (`tools/doc_review/due_scan.py`)  
**Verbindliche Entscheidung:** [ECO-ARC-0037-2026-DE](../../decisions/ECO-ARC-0037-2026-DE.md)  
**Nicht verwechseln mit:** PR-Review, OTA-Evidence-Sweep, OTA-Workqueue-Recherche oder Governance-Sweep.

> **Für neue Chats und Agenten: zuerst diese Datei lesen.** Ein eigener ChatGPT-Termin pro Dokument/Fund ist ausdrücklich *nicht* die Architektur. Der Review-Termin gehört dem Dokument. Die Fälligkeitsverarbeitung läuft **außerhalb der GitHub-Workflows** als geplante Claude-Aufgabe; am 04.12.2026 mit Aufruf, Logik und einem End-to-End-Lauf belegt (§4a). Der Stand vom 03.12.2026 in §4 hatte nur den Repository-Code geprüft.

## 1. Zuständigkeiten und Quellen der Wahrheit

| Gegenstand | Zuständiges Repository / Ort |
| --- | --- |
| Review-Regel, Intervalle, Änderungsbefugnisse | `kueper-ecosystem/decisions/ECO-ARC-0037-2026-DE.md` |
| Laufanleitung und Implementierungsstatus | **diese Datei** in `kueper-ecosystem` |
| Individuelle Fälligkeit und Ergebnisstatus | Frontmatter **jedes** KUE-/OTA-Dokuments, Block `review` |
| KUE-Dokumentkörper | `kueper.com/src/content/kue/<kategorie>/*.md` |
| OTA-Dokumentkörper | `overtime-archive.org/src/content/documents/*.md` sowie ggf. weitere relevante OTA-Dokumentbestände |
| Einzelner Prüfbericht | `kueper-ecosystem/reviews/YYYY-MM-DD-<signatur>.md` |
| Projektübergreifende Folgearbeiten | `external-tasks/open/` im **betroffenen Ziel-Repository** |

KUEPER/KG/OTA/NOXIA dürfen fremde Zuständigkeiten nicht als kanonische Fakten überschreiben. Primärquellen, Evidenzstufe und fiktionaler Transfer bleiben getrennt.

## 2. Bestehender Dokumentvertrag

Beide real inspizierten Dokumente verwenden diesen Block: `OTA-SCI-0010-2025-DE` im OTA-Repository und `KUE-SCI-0201-2026-DE` in KUEPER. Das Astro-Schema von KUEPER unter `src/content/config.ts` erlaubt `review.last`, `next`, `reason`, `abgeschlossen` optional. OTA behält daneben `provenance.reviewedAt` bei.

```yaml
review:
  last: "2026-12-01"       # tatsächlich ausgeführte letzte Prüfung, nicht bloß ein geplanter Lauf
  next: "2027-01-02"       # nächste dokumenteigene Fälligkeit (ISO yyyy-mm-dd)
  reason: "Quellen- und Datierungsabgleich zu einem neuen Fund"
  abgeschlossen: false     # true ausschließlich nach Thomas' Entscheidung
```

- **Ohne `review`-Block:** nach ECO-ARC-0037 sofort fällig und vorrangig zu erfassen.
- **Mit `review.next <= heute` und nicht abgeschlossen:** fällig.
- **`review.abgeschlossen: true`:** nicht automatisch einplanen; **nur Thomas** darf diesen Status setzen.
- OTA-Status `ARCHIVIERT` ist ausgenommen.
- Regelfall: spätestens **12 Monate**; dynamische Themen **3–6 Monate** oder anlassbezogen kürzer. ECO-ARC-0037 erwähnt auch „stabile Grundlagen bis 24 Monate“, steht aber zugleich unter der übergeordneten Pflicht „spätestens alle 12 Monate“: bis zur autorisierten Klärung **12 Monate als sichere Obergrenze** anwenden. Keine stillschweigende Verlängerung auf 24 Monate.
- `review.last` erst nach einem **tatsächlich durchgeführten** Review setzen, `review.next` samt begründetem Intervall neu berechnen. Ein Nullbefund ist ein echtes Review-Ergebnis, nicht dessen Auslassung.

## 3. Soll-Lebenszyklus laut ECO-ARC-0037

1. **Discovery:** Alle KUE-/OTA-Dokumente im jeweils zuständigen Repo anhand des Frontmatters erfassen; fehlende oder ungültige `review`-Metadaten transparent als fällig/prüfbedürftig markieren.
2. **Priorisierung:** Zuerst bisher unreviewte Dokumente, danach die am längsten überfälligen. Ressourcenbegrenzte, faire Abarbeitung; pro Dokument **keine eigene wiederkehrende Aufgabe**.
3. **Prüfung:** Neue Forschung seit `review.last`, widerlegte/überholte Aussagen, fehlende Aspekte und Folgen für KG, SSF, NOXIA, OTA/KUE und weitere Werke bestimmen. Quellen und Provenienz dokumentieren.
4. **Entscheidung:** Nichtkanonische KUE-Fakten dürfen nur gemäß ECO-ARC-0037 mit Versionssprung und Revisionsvermerk aktualisiert werden. Kanonische/publizierte KUE-Inhalte nur per Request. OTA-Realanker (R/T) und fiktionale Setzungen (F/W) nicht eigenmächtig inhaltlich umschreiben. `review.abgeschlossen` nur auf Anweisung von Thomas.
5. **Nachweis:** Für jede geprüfte Signatur `reviews/YYYY-MM-DD-<signatur>.md` mit Ergebnis, Primärquellen, ausgelösten Requests, nächster Fälligkeit erstellen – auch bei Nullbefund.
6. **Fortschreibung:** `review.last` und `review.next` im **Originaldokument** über Branch/PR aktualisieren. Wiederholte Läufe müssen für unveränderte Prüfstände idempotent sein.
7. **Verteilung:** Änderungen an anderen Projekten als gezielte `external-tasks/open/`-Aufträge verteilen. Keine neue wiederkehrende ChatGPT-Aufgabe für jeden Fund.

## 4. Was am 03.12.2026 im Code bestätigt ist

**Bestätigt:**
- Akzeptierte fachliche Entscheidung `ECO-ARC-0037` mit täglichem Claude-Review als geplantem Ausführungsmodell.
- `review`-Block existiert in echten KUE- und OTA-Dokumenten; KUE Astroseite validiert die Felder.
- `kueper-ecosystem/reviews/` enthält datierte tatsächliche Prüfberichte.
- Die zentrale Agent-Task-Infrastruktur existiert: `.github/workflows/agent-worker-v7.yml`, `tools/worker/agent_worker_v77.py`, Supabase-Taskbus.
- Dokumentenunabhängige Recherche existiert: `.github/workflows/ota-evidence-sweep.yml` (wöchentlich; `discover-ota-cooled.py`, derzeit mit 30-Tage-Reaudit-Cooldown) und `.github/workflows/ota-workqueue-research.yml` (täglich; `discover-ota-workqueue.py`).

**Nicht als implementiert nachgewiesen:**
- Ein dauerhaft aktiver, zentraler Scanner, der **alle** KUE-/OTA-Dokumente nach `review.next` beziehungsweise fehlendem `review`-Block auswählt.
- Eine bestätigte automatische Übergabe der gefundenen Signaturen in den Taskbus, gefolgt von Bericht und Frontmatter-Fortschreibung.
- Ein mit Logs oder Tests belegter End-to-End-Lauf `fälliges Dokument → Review → Bericht → neuer Termin`.

**Abgrenzung:** `pr-review-agent.yml` prüft Code-PRs (nicht redaktionelle Dokument-Wiedervorlagen). `governance-sweep.yml` prüft Governance-Funde (nicht dokumentlokale Review-Termine). Der OTA-Evidence-Sweep sucht Forschungslücken und nutzt einen 30-Tage-**Cooldown**; dieser ist **kein** `review.next`-Scheduler. Bestehende Review-Berichte beweisen die Bearbeitung einzelner Akten, aber **nicht** das permanente automatische Einsammeln aller fälligen Dokumente.

## 4a. Verifiziert am 04.12.2026 (EXT-ECO-ECO-20261203-001)

**Aufruf:** geplante Claude-Aufgabe „KUE/OTA-Dokumente begutachten“ (Konto thomaspeterkueper, angelegt 28.10.2026, zuletzt geändert 06.11.2026), täglich 02:59 Uhr Europe/Berlin. Letzter Lauf vor der Prüfung: 04.12.2026, 01:59–02:16 UTC, erfolgreich. Pausieren oder ändern nur in den geplanten Aufgaben von Claude – kein GitHub-Workflow, kein zweiter Scheduler.

**Fälligkeitslogik (aus dem Auftrag der Aufgabe):** ausgenommen OTA-Status `ARCHIVIERT`, `review.abgeschlossen: true` und `review.next` in der Zukunft. Reihenfolge: Dokumente mit neuem Drive-Eingangsmaterial, überfällige Wiedervorlagen in `reviews/` („Fällig: …“), Dokumente ohne `review`-Block mit schnell alternder Realgrundlage (KUE SCI/LSC/BIO/TEC/MET/OBS; OTA SCI/TEC/BIO/LSC mit Markern R/T), übrige ohne Block, dann ältestes `review.next`. Höchstens 4 Dokumente je Lauf. Doppel-Vergabe-Schutz: Remote-Branch `claude/review-<signatur>` jünger als 2 Tage oder vorhandener Prüfbericht in einem ungemergten Branch → überspringen. `abgeschlossen: true` setzt nur Thomas.

**Lauf- und Ergebnisspuren:** Prüfberichte `reviews/YYYY-MM-DD-<signatur>.md` (Commits „Claude Prüfbericht …“ bzw. „Claude Begutachtung …“, täglich gegen 02:10–02:25 UTC seit 28.11.2026); Frontmatter-Fortschreibung im Original über `claude/review-<datum>` nach Thomas' Push-Regel; Bericht an Thomas je Lauf.

**End-to-End-Beleg:** `OTA-TEC-0030-2091-DE` (bisher ohne `review`-Block, also fällig) → Prüfbericht [`reviews/2026-12-04-OTA-TEC-0030-2091-DE.md`](../../reviews/2026-12-04-OTA-TEC-0030-2091-DE.md) (Commit `70be799`) → Frontmatter in `overtime-archive.org` mit `review.last: 2026-12-04`, `next: 2027-12-04` (Commit `507ce2d`, 04.12.2026 02:10 UTC) → Folge-Request `OTA-REQ-20261204-004`. Beispiel Jericho/Thaniyah: `OTA-SCI-0010-2025-DE` steht unverändert auf `last 2026-12-01`, `next 2027-01-02` und ist bis dahin nicht fällig (nicht vorgezogen).

**Nachprüfbare Fälligkeit:** `tools/doc_review/due_scan.py` bildet dieselben Regeln deterministisch ab (fehlender Block, ungültiges `next`, fällig, geplant, abgeschlossen, archiviert, „in Arbeit“ bei Prüfbericht nach `review.last`), Arbeitseinheit je Signatur und Fälligkeitsgeneration (`<signatur>@<next>`), Datumsgrenze Europe/Berlin. Nur lesend, keine eigene Planung; Tests: `python3 -m unittest tools/doc_review/test_due_scan.py`. Stand 04.12.2026: 275 fällige Einheiten (KUE 6 ohne Block, 106 geplant; OTA 269 ohne Block, 93 geplant, 5 archiviert) – der Erstdurchlauf dauert wie in ECO-ARC-0037 vorgesehen mehrere Monate.

**Offen (bewusst nicht automatisiert):** Übergabe in den DeepSeek-Taskbus – die Begutachtung bleibt nach ECO-ARC-0037 ein Claude-Lauf. Die Abweichung „stabile Grundlagen bis 24 Monate“ im Auftrag der Aufgabe gegenüber der 12-Monats-Obergrenze in §2 klärt Thomas.

## 5. Offener Umsetzungs- und Abnahmeauftrag an den zentralen Betrieb

Der Betreiber/Worker von `kueper-ecosystem` muss die bestehende dokumentbasierte Queue auf folgende Kriterien abgleichen bzw. ergänzen:

- Beiderlei Repositories vollständig und versioniert lesen; sicher mit fehlendem/ungültigem Frontmatter umgehen; keine unkontrollierten Änderungen an Dokumenttexten.
- Fälligkeit deterministisch aus `review.next`, `review.abgeschlossen` und OTA-Archivstatus ableiten. Fehlenden Review vorziehen. ISO-Datumsgrenze im Betrieb definieren (UTC oder Europe/Berlin; konsistent).
- Einmalige, deduplizierte Arbeitseinheit je **Dokumentsignatur und Fälligkeitsgeneration** (nicht ein wiederkehrender Reminder). Mit Taskbus-/Budget-/Leases-/Retry-Regeln kompatibel.
- Einheitliche strukturierte Review-Berichte auch bei **Nullbefund** und sicherer Umgang mit Konflikten/PR-Reviews.
- Nach erfolgreicher Abnahme `last`/`next` aktualisieren; keine Verschiebung der Fälligkeit bei fehlgeschlagenem Review.
- Tests: fehlender Block, fällig/nicht fällig, Archivstatus, `abgeschlossen`, Nullbefund, Doppeleinreichung, abgebrochene/fehlgeschlagene Läufe, Folge-Requests, Datenherkunft.
- **Betriebsnachweis:** mindestens ein dokumentierter End-to-End-Probelauf mit GitHub-/Worker-Logs und links zum Review-Bericht und aktualisierten Dokument.
- Zentrale Dokumentation hier aktualisieren, sobald *wirklich* produktiv verifiziert; bis dahin keine Aussage „läuft automatisch“.

## 6. Aktuelles Beispiel: Khirbet Thaniyah/Jericho

- OTA-Dokument: `src/content/documents/OTA-SCI-0010-2025-DE.md`; `review.last=2026-12-01`, `review.next=2027-01-02` (geänderter künftiger Termin, kein zusätzlicher ausgeführter Review).
- Einmaliger Integrationsauftrag: `overtime-archive.org/external-tasks/open/OTA-REQ-20261202-jericho-thaniyah-monatsreview.md`.
- KUEPER-Grundlagenartikel: gesonderter Erstellungsauftrag `kueper.com/external-tasks/open/EXT-NOXIA-KUE-20261202-jericho-thaniyah-graeber.md`. **Erst nach Anlage** des fachlichen Artikels dessen eigenes `review.next` setzen.
- Archäologischer Befund und die Interpretation „Jerusalemer Aristokratie“ sind getrennte Evidenzebenen. Keine ungesicherten Familiennamen, Grabkoordinaten oder kanonischen Zuschreibungen.
- Kein zusätzlicher ChatGPT-Monatstermin angelegt oder erforderlich.

## 7. Kurzantwort für einen neuen Chat

**Frage:** „Wie funktionieren OTA/KUEPER-Dokument-Reviews?“  
**Antwort:** Maßgeblich ist `ECO-ARC-0037`: Jeder Originaltext besitzt optional `review.last/next/reason/abgeschlossen`, fällige Texte werden zentral und in begrenzten Batches geprüft, mit datiertem Bericht in `kueper-ecosystem/reviews/` und aktualisiertem Dokumenttermin; bei Bedarf gehen Cross-Repo-Requests heraus. **Nicht** je Dokument eine Automation anlegen. Stand 04.12.2026: läuft täglich als geplante Claude-Aufgabe „KUE/OTA-Dokumente begutachten“, End-to-End belegt (§4a); Fälligkeiten nachprüfbar mit `tools/doc_review/due_scan.py`.
