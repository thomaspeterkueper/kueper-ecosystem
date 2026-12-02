# Wiederherstellung aus der Offsite-Sicherung

```
Stand:   02.12.2026 – erste Fassung; Sicherung vorbereitet, Secrets noch nicht angelegt
Version: 1.0.0
Task:    ECO-OPS-20261028-offsite-backup
```

## Was gesichert wird

| Was | Wie | Wo | Workflow |
| --- | --- | --- | --- |
| Datenbanken noxiagame, kueper-knowledge-graph, solarsciencefoundation | `pg_dump --format=custom --no-owner --no-privileges` ohne Supabase-interne Schemas (`auth`, `storage`, `realtime`, `extensions`, `vault` u. a.); zusätzlich Nur-Daten-Dump von `auth` (Benutzerkonten), falls lesbar | `r2:<BACKUP_R2_BUCKET>/db/<noxia\|kg\|ssf>/{daily,weekly,monthly}/<projekt>-<datum>.{main,auth}.dump.age` | `offsite-backup.yml`, täglich 01:23 UTC |
| Alle aktiven Repos aus `registry/projects.json` (außer privaten Manuskriptquellen, ECO-ARC-0030) | Branches und Tags, `--prune` | Spiegel-Host aus `MIRROR_REMOTE_URL` | `git-mirror.yml`, täglich 02:53 UTC |
| Nachweis | Restore in ein frisches Postgres 17, Zeilenvergleich der fünf größten Tabellen in `public` | `status/restore-drill.md` | `restore-drill.yml`, monatlich am 4. |

Aufbewahrung: 14 tägliche, 8 wöchentliche (sonntags), 12 monatliche Stände (1. des Monats).

**Nicht** gesichert: Supabase-Storage-Dateien, Auth-/Projekt-Konfiguration (Provider, Redirect-URLs, Secrets der Edge Functions), Vercel-Umgebungen. Diese müssen beim Neuaufbau aus den Konten bzw. aus `docs/operations/SECRETS_INVENTORY.md` nachgezogen werden.

## Datenbank wiederherstellen

Voraussetzung: der **offline** aufbewahrte private age-Schlüssel (`age-keygen`-Datei) und `pg_restore` mindestens in der Hauptversion des Dumps (17).

1. Dump holen (z. B. mit rclone oder im Cloudflare-Dashboard herunterladen):
   `rclone copyto r2:<bucket>/db/noxia/daily/noxia-2026-12-02.main.dump.age .`
2. Entschlüsseln:
   `age --decrypt --identity schluessel.txt --output noxia.main.dump noxia-2026-12-02.main.dump.age`
3. Ziel vorbereiten:
   - **In ein Supabase-Projekt** (Regelfall): neues oder leeres Projekt; Rollen, Erweiterungen und `auth` sind dort schon vorhanden. Erweiterungen, die das alte Projekt zusätzlich nutzte, vorher im Dashboard aktivieren.
   - **In ein anderes Postgres** (Notfall, Prüfung): zuerst `tools/ops/backup/restore-prep.sql` einspielen (Stub-Rollen, `extensions`, minimales `auth`).
4. Einspielen:
   `pg_restore --dbname="<ziel-url>" --no-owner --no-privileges noxia.main.dump`
   Fehler bei Policies oder Funktionen, die Supabase-Interna brauchen, sind im Notfall-Ziel erwartbar; Tabellen und Daten kommen trotzdem an.
5. Benutzerkonten (nur Supabase-Ziel, nur wenn ein `auth`-Dump vorhanden ist):
   `pg_restore --dbname="<ziel-url>" --data-only noxia.auth.dump`
   Danach stichprobenhaft Anmeldung prüfen.
6. Prüfen: Zeilenzahlen der Kerntabellen gegen den letzten `status/restore-drill.md` vergleichen; Anwendung gegen das neue Projekt starten (Umgebungsvariablen in Vercel umstellen).

## Repository wiederherstellen

Vom Spiegel-Host klonen und bei GitHub neu anlegen:

```bash
git clone --mirror <spiegel>/<repo>.git
cd <repo>.git
git push --mirror https://github.com/thomaspeterkueper/<repo>.git
```

Issues, Pull Requests, Actions-Secrets und Repo-Einstellungen sind nicht im Git-Spiegel enthalten.

## Revisionen

| Version | Datum | Änderung |
| --- | --- | --- |
| 1.0.0 | 02.12.2026 | Erste Fassung mit dem Sicherungsformat der Workflows `offsite-backup.yml`, `restore-drill.yml`, `git-mirror.yml` (Thomas-Entscheidung 02.12.2026). |
