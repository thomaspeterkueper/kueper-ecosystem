#!/usr/bin/env bash
# Installiert pg_dump/pg_restore 17 (PGDG), age und rclone auf einem
# Ubuntu-Runner (ECO-OPS-20261028-offsite-backup). pg_dump muss mindestens die
# Hauptversion des Servers haben; Supabase-Projekte laufen auf Postgres 15 oder 17.
set -euo pipefail
sudo apt-get update -qq
sudo apt-get install -y -qq postgresql-common age rclone >/dev/null
sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y >/dev/null
sudo apt-get install -y -qq postgresql-client-17 >/dev/null
export PATH="/usr/lib/postgresql/17/bin:$PATH"
echo "/usr/lib/postgresql/17/bin" >> "${GITHUB_PATH:-/dev/null}"
pg_dump --version
age --version
rclone version | head -1
