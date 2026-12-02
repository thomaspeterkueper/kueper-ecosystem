---
id: ECO-OPS-20261028-offsite-backup
title: Externe Sicherung der drei Supabase-Projekte und Git-Spiegel aller Repos
status: parked
created: 2026-10-28
requested_by: T.P.K.
priority: medium
estimated_effort: medium
type: operations / backup
---

# ECO-OPS-20261028-offsite-backup — Externe Sicherung von Datenbanken und Code

**Origin:** Ressourcen- und Redundanz-Analyse (Chat 28.10.2026)
**Target:** kueper-ecosystem
**Status:** parked
**Created:** 2026-10-28
**Type:** operations / backup

## Anlass

- Supabase-Organisation „NoxiaSpace“ (Pro) mit drei Projekten: noxiagame (eu-west-1), kueper-knowledge-graph (eu-west-1), solarsciencefoundation (eu-central-1). Pro hält 7 Tage tägliche Snapshots – im selben Anbieter, nicht herunterladbar, ohne Storage-Dateien und ohne Auth-/Projekt-Konfiguration.
- Alle 23 Repositories liegen ausschließlich bei GitHub unter einem Konto.

## Owner-Handlung (nur Thomas)

1. Cloudflare-R2-Bucket anlegen (Free: 10 GB, 1 Mio. Schreib-/10 Mio. Leseoperationen im Monat, kein Egress). Zugangsdaten als Secrets `BACKUP_R2_*`.
2. Verschlüsselungsschlüssel (restic-Passwort oder age-Schlüssel) erzeugen, als Secret hinterlegen **und offline aufbewahren** – ohne ihn sind die Sicherungen wertlos.
3. Datenbank-Verbindungsstrings (nur lesend, eigener Backup-Nutzer) als Secrets.
4. Für den Git-Spiegel: Zielhost wählen (eigener Forgejo, GitLab.com für private Repos; Codeberg nur für öffentliche Repos) und Push-Zugang als Secret.

## Gewünschte Änderung

1. Workflow `offsite-backup.yml`, täglich nachts:
   - je Projekt `pg_dump --format=custom` (Schema + Daten, ohne Supabase-interne Schemas, die beim Restore stören), verschlüsseln, nach R2.
   - Storage-Buckets per `rclone` inkrementell nach R2.
   - Aufbewahrung: 14 tägliche, 8 wöchentliche, 12 monatliche Stände.
2. Workflow `restore-drill.yml`, monatlich: letzten Dump in ein temporäres Postgres im Runner einspielen, Zeilenzahlen einiger Kerntabellen gegen die Quelle prüfen, Ergebnis in `status/restore-drill.md`.
3. Workflow `git-mirror.yml`, täglich: alle Repos aus `registry/projects.json` mit `git push --mirror` zum Zielhost.
4. Alle drei melden sich über die Heartbeats aus ECO-OPS-20261028-heartbeats.
5. Kurze Wiederherstellungsanleitung `docs/operations/RESTORE.md`.

## Erwartetes Ergebnis

- Jeden Morgen ein verschlüsselter Stand aller drei Datenbanken außerhalb von Supabase.
- Monatlich ein nachgewiesener Wiederherstellungstest.
- Jedes Repo existiert zusätzlich auf einem zweiten Host.

## Hinweise

Supabase-PITR (kostenpflichtiges Add-on) erst erwägen, wenn diese Sicherung läuft.

## Stand 14.11.2026 (Ökosystem-Kreislauf, Claude)

Claude-Status: entschieden – Thomas-Entscheidung 02.12.2026

Geparkt ohne Umsetzung: Alle drei Workflows liegen unter `.github/` (reviewpflichtig nach `docs/autonomous-loops.md`) und brauchen Secrets, die nur Thomas anlegen kann (Owner-Handlung 1–4). Ohne Ziel und Schlüssel ließe sich nichts testen; ein Workflow mit Platzhaltern würde täglich rot laufen. `docs/operations/RESTORE.md` erst, wenn das Sicherungsformat feststeht.

## Rückfrage

1. Sind R2-Bucket und Verschlüsselungsschlüssel angelegt? Wenn ja: unter welchen Secret-Namen (Vorschlag `BACKUP_R2_ACCOUNT_ID`, `BACKUP_R2_ACCESS_KEY_ID`, `BACKUP_R2_SECRET_ACCESS_KEY`, `BACKUP_R2_BUCKET`, `BACKUP_AGE_RECIPIENT` – nur der öffentliche age-Schlüssel, der private bleibt offline)?
2. Datenbank-Zugang: je Projekt ein eigener lesender Backup-Nutzer als `BACKUP_DB_URL_NOXIA`, `BACKUP_DB_URL_KG`, `BACKUP_DB_URL_SSF` – einverstanden?
3. Git-Spiegel: welcher Zielhost (Forgejo, GitLab.com oder keiner vorerst)?
4. Darf der Ökosystem-Kreislauf danach `offsite-backup.yml`, `restore-drill.yml` und `git-mirror.yml` unter `.github/workflows/` anlegen?

## Teilweise erledigt

Teilweise erledigt: 2026-12-02 – Workflows, Skripte und Wiederherstellungsanleitung angelegt (Claude, mit Thomas). Thomas, 02.12.2026: Workflows mit den vorgeschlagenen Secret-Namen anlegen, ohne Secrets überspringen; Spiegel über ein generisches `MIRROR_REMOTE_URL`.

### Umgesetzt

- `.github/workflows/offsite-backup.yml` (täglich 01:23 UTC) mit `tools/ops/backup/offsite-backup.sh`: je Projekt mit gesetztem `BACKUP_DB_URL_NOXIA`/`_KG`/`_SSF` `pg_dump --format=custom --no-owner --no-privileges` ohne Supabase-interne Schemas, dazu Nur-Daten-Dump von `auth` (falls lesbar); Verschlüsselung mit age an `BACKUP_AGE_RECIPIENT` (mehrere öffentliche Schlüssel möglich), Ablage in R2 (`BACKUP_R2_ACCOUNT_ID`, `BACKUP_R2_ACCESS_KEY_ID`, `BACKUP_R2_SECRET_ACCESS_KEY`, `BACKUP_R2_BUCKET`) unter `db/<projekt>/{daily,weekly,monthly}/`; Aufbewahrung 14/8/12.
- `.github/workflows/restore-drill.yml` (monatlich am 4.) mit `tools/ops/backup/restore-drill.sh` und `restore-prep.sql`: prüft den jüngsten Stand in R2 (Alter, age-Kopf), spielt einen Dump in Postgres 17 im Runner ein, vergleicht die Zeilenzahlen der fünf größten Tabellen in `public` mit der Quelle (Toleranz 1 %), Ergebnis `status/restore-drill.md`. Weil der private age-Schlüssel offline bleibt, testet der Drill ohne das optionale Secret `BACKUP_AGE_DRILL_IDENTITY` einen frischen Dump mit denselben Parametern statt der gespeicherten Datei.
- `.github/workflows/git-mirror.yml` (täglich 02:53 UTC) mit `tools/ops/backup/git-mirror.sh`: alle aktiven GitHub-Repos aus `registry/projects.json` nach `MIRROR_REMOTE_URL/<repo>.git`, Branches und Tags mit `--prune` (ohne GitHub-PR-Referenzen). Repos mit `data_sensitivity: private-manuscript-source` (derzeit `buecherwelten`, ECO-ARC-0030) nur mit Repo-Variable `MIRROR_INCLUDE_PRIVATE_MANUSCRIPTS=true`.
- Alle drei laufen ohne ihre Secrets grün durch und tun nichts; Heartbeats `HEARTBEAT_OFFSITE_BACKUP`, `HEARTBEAT_RESTORE_DRILL`, `HEARTBEAT_GIT_MIRROR` nur nach einem echten Lauf.
- `docs/operations/RESTORE.md` 1.0.0 (Format, Ablage, Schritte für Datenbank und Repo); `docs/operations/SECRETS_INVENTORY.md` um alle neuen Secrets ergänzt.
- Lokal geprüft: Backup-Skript gegen ein lokales Postgres 16 mit Ersatz-rclone (verschlüsselter Dump entschlüsselbar, 2 Tabellen), Restore-Drill (500/500 und 1/1 Zeilen), Git-Spiegel gegen ein lokales Bare-Repo; `actionlint` und `shellcheck` ohne Befund.

### Restpunkte (Thomas)

1. Cloudflare-R2-Bucket und Zugangsschlüssel anlegen, Secrets `BACKUP_R2_*` setzen; age-Schlüsselpaar erzeugen, privaten Schlüssel offline aufbewahren, öffentlichen als `BACKUP_AGE_RECIPIENT`. Optional einen zweiten Drill-Schlüssel (öffentlich zusätzlich in `BACKUP_AGE_RECIPIENT`, privat als `BACKUP_AGE_DRILL_IDENTITY`), wenn der Drill die gespeicherten Dateien selbst prüfen soll.
2. Je Supabase-Projekt einen lesenden Backup-Nutzer anlegen und als `BACKUP_DB_URL_NOXIA`, `BACKUP_DB_URL_KG`, `BACKUP_DB_URL_SSF` hinterlegen (Leserecht auch auf `auth`, wenn Benutzerkonten mitgesichert werden sollen).
3. Spiegel-Host wählen, Ziel-Repos bzw. Push-to-Create einrichten und `MIRROR_REMOTE_URL` setzen; entscheiden, ob `buecherwelten` mitgespiegelt werden darf.
4. Noch nicht umgesetzt (eigener Schritt nach 1–3): Supabase-Storage-Buckets per rclone – braucht S3-Zugangsschlüssel je Projekt und eine Entscheidung zur Verschlüsselung der Dateien.
