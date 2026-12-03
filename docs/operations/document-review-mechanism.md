# Dokument-Review: Fälligkeiten, Zuständigkeiten und operative Prüfung

**Stand:** 03.12.2026 · **Status:** verifizierter Architektur- und Implementierungsabgleich mit offener Ausführungslücke  
**Verbindliche Entscheidung:** [ECO-ARC-0037-2026-DE](../../decisions/ECO-ARC-0037-2026-DE.md)  
**Nicht verwechseln mit:** PR-Review, OTA-Evidence-Sweep, OTA-Workqueue-Recherche oder Governance-Sweep.

> **Für neue Chats und Agenten: zuerst diese Datei lesen.** Ein eigener ChatGPT-Termin pro Dokument/Fund ist ausdrücklich *nicht* die Architektur. Der Review-Termin gehört dem Dokument. Die automatisierte Fälligkeitsverarbeitung ist nach Prüfung des Repository-Codes **noch nicht als laufender End-to-End-Prozess nachgewiesen**. Architekturentscheidung ≠ Produktionsnachweis.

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
**Antwort:** Maßgeblich ist `ECO-ARC-0037`: Jeder Originaltext besitzt optional `review.last/next/reason/abgeschlossen`, fällige Texte werden zentral und in begrenzten Batches geprüft, mit datiertem Bericht in `kueper-ecosystem/reviews/` und aktualisiertem Dokumenttermin; bei Bedarf gehen Cross-Repo-Requests heraus. **Nicht** je Dokument eine Automation anlegen. Stand 03.12.2026: Metadaten und Regelwerk bestätigt, zentrale automatische Fälligkeitsermittlung und vollständiger End-to-End-Betrieb noch nicht belegt.
