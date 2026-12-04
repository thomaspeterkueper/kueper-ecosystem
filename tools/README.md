# Tools

Ausführbare Hilfsprogramme der Control Plane. Sie prüfen und normalisieren,
sie verändern keine Ziel-Repositories und geben keine Secrets aus.

## collector

`collector/collect.py` — GitHub-Collector v1 (ECO-ARC-0005, erster
Umsetzungsumfang). Vergleicht `registry/projects.json` (Soll) mit dem
GitHub-Ist-Zustand und schreibt einen normalisierten Snapshot.

```bash
GH_TOKEN=<token> python3 tools/collector/collect.py > status/snapshot.json
```

Geprüft werden: Erreichbarkeit, Default Branch, letzter Push, offene PRs,
Governance-Pflichtpfade, offene External Tasks, registrierte Integrationsziele.
Zustandswerte: `ok | warning | error | unknown | not_applicable`.
Gesamtstatus: `healthy | degraded | critical | unknown`. Ein grüner Gesamtstatus
wird nie aus fehlenden Daten abgeleitet.

## doc_review

`doc_review/due_scan.py` – Fälligkeitsscanner für dokumenteigene KUE/OTA-Reviews
(ECO-ARC-0037, EXT-ECO-ECO-20261203-001). Liest das Frontmatter der KUE- und
OTA-Dokumente und listet fällige Arbeitseinheiten (`<signatur>@<review.next>`):
fehlender Block zuerst, dann ungültige Metadaten, dann ältestes `review.next`.
Ausgenommen: `abgeschlossen: true`, OTA `ARCHIVIERT`, Dokumente mit Prüfbericht
nach `review.last` (in Arbeit). Nur lesend, plant nichts ein – ausgeführt wird
die Begutachtung von der geplanten Claude-Aufgabe
(`docs/operations/document-review-mechanism.md` §4a).

```bash
python3 tools/doc_review/due_scan.py --kue ../kueper.com/src/content/kue \
  --ota ../overtime-archive.org/src/content/documents --reviews reviews [--json] [--limit N]
python3 -m unittest tools/doc_review/test_due_scan.py
```

## lint-external-tasks

`lint-external-tasks/lint.py` — Linter für das kanonische External-Task-Format
(ECO-ARC-0006). Prüft Dateiname, Frontmatter gegen
`schemas/external-task.schema.json` und Pflicht-Sektionen.

```bash
python3 tools/lint-external-tasks/lint.py <datei.md> ...
python3 tools/lint-external-tasks/lint.py --all <repo-root>
```

Nur stdlib, kein Netzwerk, exit 1 bei Verstoß (CI-tauglich).

## ops

`ops/credential_health.py` — Credential-Check der Control Plane
(ECO-OPS-20261028-secret-health). Je Secret ein lesender Aufruf (GitHub,
DeepSeek-Guthaben, AI-Gateway-Guthaben, Supabase); Ausgabe nur Status,
Ablaufdatum und Restguthaben, niemals Werte. Fehlende Secrets gelten als
`missing`, nicht als Fehler.

```bash
python3 tools/ops/credential_health.py [--json] [--alert-file external-tasks/open/ECO-OPS-credential-alert.md]
python3 -m unittest discover -s tools/ops -p 'test_*.py'
```

Exit 1 bei `error`, `expiring` (< 14 Tage) oder `low`. Inventur:
`docs/operations/SECRETS_INVENTORY.md`.

`ops/weekly_health.py` — Wöchentlicher Gesundheitsbericht
(ECO-OPS-20261028-weekly-health). Je registriertem Repo Erfolgsquote je
Workflow (7 Tage), längste Rotphase, PRs nach Alter, Branches; dazu offene
External Tasks nach Alter und die Research-Queue (Status, Top-3-Fehlergründe,
Durchsatz je Woche, `needs-review` je Evidenzprofil). Vergleicht mit dem
letzten Bericht (↑/↓) und nennt höchstens drei Vorschläge aus Schwellwerten.
Nur lesend; ohne Token entfallen die GitHub-Kennzahlen („nicht erhoben“).

```bash
GH_TOKEN=<token> python3 tools/ops/weekly_health.py [--alert-file external-tasks/open/ECO-OPS-health-alert.md] [--no-github]
```

Schreibt `status/health-weekly.md` und `status/health-weekly.json`; die
Alert-Task wird überschrieben bzw. entfernt, sobald nichts mehr auffällt.

Workflows seit 02.12.2026: `.github/workflows/weekly-health.yml` (montags
05:17 UTC) und `.github/workflows/credential-health.yml` (täglich 05:41 UTC).

`ops/heartbeat.sh` – Heartbeat-Ping aus Workflows; ohne Secret wirkungslos
(`docs/operations/heartbeats.md`).

`ops/enable-security.sh` – schaltet in den öffentlichen Repos Dependabot,
Secret-Scanning mit Push-Schutz und CodeQL-Standard-Setup ein; `--dry-run`
zeigt nur den Stand (ECO-OPS-20261028-security-baseline,
`docs/operations/SECURITY_BASELINE.md`). Wird von Thomas ausgeführt.

`ops/backup/` – Offsite-Sicherung, Restore-Drill und Git-Spiegel
(ECO-OPS-20261028-offsite-backup, `docs/operations/RESTORE.md`), aufgerufen von
`offsite-backup.yml`, `restore-drill.yml` und `git-mirror.yml`.

## governance

`governance/sweep.py` – täglicher Governance-Sweep. Mit `--rolling-task` pflegt
er genau eine Sammel-Task `external-tasks/open/ECO-OPS-governance-sweep.md`
und verschiebt sie nach `done/`, sobald keine Funde mehr bestehen
(ECO-OPS-20261028-sweep-dedup).
