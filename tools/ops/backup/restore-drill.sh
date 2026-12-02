#!/usr/bin/env bash
# Monatlicher Wiederherstellungstest (ECO-OPS-20261028-offsite-backup).
#
# Je Projekt mit gesetztem BACKUP_DB_URL_*:
#  1. Prüft in R2, dass der jüngste tägliche Hauptdump existiert, jünger als
#     36 Stunden ist und ein age-Kopf hat.
#  2. Restore-Quelle: Ist BACKUP_AGE_DRILL_IDENTITY gesetzt (eigener
#     Drill-Schlüssel, siehe Request), wird dieser Dump entschlüsselt;
#     sonst wird ein frischer Dump mit denselben Parametern gezogen. Der
#     private Hauptschlüssel bleibt offline und wird hier nie gebraucht.
#  3. Spielt ihn in das Postgres des Runners (RESTORE_PG_URL) ein und vergleicht
#     die Zeilenzahlen der fünf größten Tabellen mit der Quelle.
# Ergebnis als Markdown in $1 (Standard status/restore-drill.md).
set -uo pipefail

out="${1:-status/restore-drill.md}"
: "${RESTORE_PG_URL:?}"

export RCLONE_CONFIG_R2_TYPE=s3
export RCLONE_CONFIG_R2_PROVIDER=Cloudflare
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="${BACKUP_R2_ACCESS_KEY_ID:-}"
export RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="${BACKUP_R2_SECRET_ACCESS_KEY:-}"
export RCLONE_CONFIG_R2_ENDPOINT="https://${BACKUP_R2_ACCOUNT_ID:-none}.r2.cloudflarestorage.com"

EXCLUDE_SCHEMAS=(auth storage realtime _realtime supabase_functions supabase_migrations
  extensions graphql graphql_public pgsodium pgsodium_masks vault net pgbouncer
  _analytics cron pgtle information_schema)
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
now="$(date -u +%s)"
failed=0

{
  echo "# Restore-Drill"
  echo
  echo "Stand: $(date -u +%Y-%m-%d) – erzeugt von \`.github/workflows/restore-drill.yml\` (ECO-OPS-20261028-offsite-backup)."
  echo
} > "$out"

for project in NOXIA KG SSF; do
  var="BACKUP_DB_URL_${project}"
  src="${!var:-}"
  slug="$(echo "$project" | tr '[:upper:]' '[:lower:]')"
  echo "## $project" >> "$out"
  echo >> "$out"
  if [ -z "$src" ]; then
    echo "Übersprungen: \`$var\` nicht gesetzt." >> "$out"; echo >> "$out"
    continue
  fi

  # 1. Jüngster Stand in R2
  latest="$(rclone lsf "r2:$BACKUP_R2_BUCKET/db/$slug/daily" --include '*.main.dump.age' --format tp --separator ';' 2>/dev/null | sort | tail -1)"
  if [ -z "$latest" ]; then
    echo "- R2: **kein Hauptdump gefunden**" >> "$out"; failed=1
  else
    ts="${latest%%;*}"; name="${latest#*;}"
    age_h=$(( (now - $(date -u -d "$ts" +%s)) / 3600 ))
    rclone copyto "r2:$BACKUP_R2_BUCKET/db/$slug/daily/$name" "$work/$name" 2>/dev/null
    if head -c 21 "$work/$name" | grep -q "age-encryption.org/v1"; then hdr="age-Kopf ok"; else hdr="**age-Kopf fehlt**"; failed=1; fi
    if [ "$age_h" -gt 36 ]; then fresh="**älter als 36 h ($age_h h)**"; failed=1; else fresh="$age_h h alt"; fi
    echo "- R2: \`$name\`, $fresh, $hdr" >> "$out"
  fi

  # 2. Restore-Quelle
  dump="$work/$slug.dump"
  if [ -n "${BACKUP_AGE_DRILL_IDENTITY:-}" ] && [ -n "$latest" ]; then
    printf '%s\n' "$BACKUP_AGE_DRILL_IDENTITY" > "$work/id.txt"
    if age --decrypt --identity "$work/id.txt" --output "$dump" "$work/$name" 2>/dev/null; then
      echo "- Restore-Quelle: gespeicherter Dump (entschlüsselt mit Drill-Schlüssel)" >> "$out"
    else
      echo "- Restore-Quelle: **Entschlüsselung fehlgeschlagen**" >> "$out"; failed=1; rm -f "$dump"
    fi
    rm -f "$work/id.txt"
  else
    excl=(); for s in "${EXCLUDE_SCHEMAS[@]}"; do excl+=(--exclude-schema="$s"); done
    if pg_dump --dbname="$src" --format=custom --no-owner --no-privileges "${excl[@]}" --file="$dump" 2>/dev/null; then
      echo "- Restore-Quelle: frischer Dump mit denselben Parametern (kein Drill-Schlüssel gesetzt)" >> "$out"
    else
      echo "- Restore-Quelle: **pg_dump fehlgeschlagen**" >> "$out"; failed=1; rm -f "$dump"
    fi
  fi
  [ -f "$dump" ] || { echo >> "$out"; continue; }

  # 3. Restore in eine frische Datenbank des Runners
  db="drill_$slug"
  psql "$RESTORE_PG_URL" -qc "DROP DATABASE IF EXISTS $db" -c "CREATE DATABASE $db" >/dev/null 2>&1
  target="${RESTORE_PG_URL%/*}/$db"
  psql "$target" -q -f "$here/restore-prep.sql" >/dev/null 2>&1
  pg_restore --dbname="$target" --no-owner --no-privileges "$dump" 2>"$work/restore.log"
  errors="$(grep -c '^pg_restore: error' "$work/restore.log" || true)"
  echo "- pg_restore: ${errors:-0} Fehler (Policies/Funktionen mit Supabase-Abhängigkeiten sind erwartbar)" >> "$out"

  # Zeilenzahlen der fünf größten Tabellen (nach Schätzung der Quelle)
  tables="$(psql "$src" -Atc "SELECT format('%I.%I', n.nspname, c.relname) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relkind = 'r' AND n.nspname = 'public' ORDER BY c.reltuples DESC LIMIT 5" 2>/dev/null)"
  if [ -z "$tables" ]; then
    echo "- Zeilenvergleich: keine Tabellen in \`public\` lesbar" >> "$out"
  else
    echo >> "$out"
    echo "| Tabelle | Quelle | Restore | Abweichung |" >> "$out"
    echo "| --- | ---: | ---: | --- |" >> "$out"
    while IFS= read -r t; do
      a="$(psql "$src" -Atc "SELECT count(*) FROM $t" 2>/dev/null || echo '?')"
      b="$(psql "$target" -Atc "SELECT count(*) FROM $t" 2>/dev/null || echo 'fehlt')"
      if [ "$a" = "$b" ]; then d="0"
      elif [[ "$a" =~ ^[0-9]+$ && "$b" =~ ^[0-9]+$ ]]; then
        d="$(python3 -c "a,b=$a,$b;print(f'{(b-a)/max(a,1):+.1%}')")"
        python3 -c "import sys;a,b=$a,$b;sys.exit(0 if abs(b-a)<=max(1,a*0.01) else 1)" || { d="**$d**"; failed=1; }
      else d="**nicht vergleichbar**"; failed=1; fi
      echo "| \`$t\` | $a | $b | $d |" >> "$out"
    done <<< "$tables"
  fi
  echo >> "$out"
  psql "$RESTORE_PG_URL" -qc "DROP DATABASE IF EXISTS $db" >/dev/null 2>&1
done

if [ "$failed" = "0" ]; then echo "Ergebnis: **bestanden**" >> "$out"; else echo "Ergebnis: **nicht bestanden**" >> "$out"; fi
cat "$out"
exit "$failed"
