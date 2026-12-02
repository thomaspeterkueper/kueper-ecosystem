#!/usr/bin/env bash
# Tägliche Offsite-Sicherung (ECO-OPS-20261028-offsite-backup).
#
# Erwartet in der Umgebung: BACKUP_R2_ACCOUNT_ID, BACKUP_R2_ACCESS_KEY_ID,
# BACKUP_R2_SECRET_ACCESS_KEY, BACKUP_R2_BUCKET, BACKUP_AGE_RECIPIENT und je
# Projekt optional BACKUP_DB_URL_NOXIA, BACKUP_DB_URL_KG, BACKUP_DB_URL_SSF.
# Gibt nie Verbindungsdaten aus. Klartext-Dumps liegen nur im temporären
# Verzeichnis des Runners und werden nach dem Verschlüsseln gelöscht.
set -euo pipefail

: "${BACKUP_R2_ACCOUNT_ID:?}" "${BACKUP_R2_ACCESS_KEY_ID:?}" "${BACKUP_R2_SECRET_ACCESS_KEY:?}"
: "${BACKUP_R2_BUCKET:?}" "${BACKUP_AGE_RECIPIENT:?}"

# rclone-Remote "r2" nur über Umgebungsvariablen, keine Konfigurationsdatei.
export RCLONE_CONFIG_R2_TYPE=s3
export RCLONE_CONFIG_R2_PROVIDER=Cloudflare
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="$BACKUP_R2_ACCESS_KEY_ID"
export RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="$BACKUP_R2_SECRET_ACCESS_KEY"
export RCLONE_CONFIG_R2_ENDPOINT="https://${BACKUP_R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
export RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true

# Supabase-interne Schemas, die beim Restore in ein anderes Postgres stören.
EXCLUDE_SCHEMAS=(auth storage realtime _realtime supabase_functions supabase_migrations
  extensions graphql graphql_public pgsodium pgsodium_masks vault net pgbouncer
  _analytics cron pgtle information_schema)

# BACKUP_AGE_RECIPIENT darf mehrere öffentliche age-Schlüssel enthalten
# (durch Leerzeichen, Komma oder Zeilenumbruch getrennt), z. B. den
# Offline-Hauptschlüssel und einen eigenen Schlüssel für den Restore-Drill.
recipients=()
for r in $(echo "$BACKUP_AGE_RECIPIENT" | tr ',' ' '); do recipients+=(--recipient "$r"); done

today="$(date -u +%Y-%m-%d)"
dow="$(date -u +%u)"   # 7 = Sonntag
dom="$(date -u +%d)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

failed=0
done_any=0
for project in NOXIA KG SSF; do
  var="BACKUP_DB_URL_${project}"
  url="${!var:-}"
  slug="$(echo "$project" | tr '[:upper:]' '[:lower:]')"
  if [ -z "$url" ]; then
    echo "$project: $var nicht gesetzt – übersprungen."
    continue
  fi
  excl=()
  for s in "${EXCLUDE_SCHEMAS[@]}"; do excl+=(--exclude-schema="$s"); done

  main="$work/$slug-$today.main.dump"
  if pg_dump --dbname="$url" --format=custom --no-owner --no-privileges "${excl[@]}" --file="$main" 2>"$work/err.log"; then
    echo "$project: Hauptdump $(du -h "$main" | cut -f1)."
  else
    echo "::error::$project: pg_dump fehlgeschlagen."
    sed -E 's#postgres(ql)?://[^ ]*#<url>#g' "$work/err.log" | tail -5 >&2
    failed=1
    continue
  fi
  auth="$work/$slug-$today.auth.dump"
  if ! pg_dump --dbname="$url" --format=custom --data-only --schema=auth --file="$auth" 2>/dev/null; then
    echo "$project: Schema auth nicht lesbar – nur Hauptdump."
    rm -f "$auth"
  fi

  for f in "$main" "$auth"; do
    [ -f "$f" ] || continue
    age --encrypt "${recipients[@]}" --output "$f.age" "$f"
    rm -f "$f"
    name="$(basename "$f").age"
    rclone copyto "$f.age" "r2:$BACKUP_R2_BUCKET/db/$slug/daily/$name" --s3-no-check-bucket
    [ "$dow" = "7" ] && rclone copyto "$f.age" "r2:$BACKUP_R2_BUCKET/db/$slug/weekly/$name" --s3-no-check-bucket
    [ "$dom" = "01" ] && rclone copyto "$f.age" "r2:$BACKUP_R2_BUCKET/db/$slug/monthly/$name" --s3-no-check-bucket
    rm -f "$f.age"
  done
  done_any=1

  # Aufbewahrung: 14 tägliche, 8 wöchentliche, 12 monatliche Stände.
  rclone delete "r2:$BACKUP_R2_BUCKET/db/$slug/daily" --min-age 14d || true
  rclone delete "r2:$BACKUP_R2_BUCKET/db/$slug/weekly" --min-age 56d || true
  rclone delete "r2:$BACKUP_R2_BUCKET/db/$slug/monthly" --min-age 365d || true
done

if [ "$done_any" = "0" ] && [ "$failed" = "0" ]; then
  echo "Kein BACKUP_DB_URL_* gesetzt – nichts gesichert."
fi
exit "$failed"
