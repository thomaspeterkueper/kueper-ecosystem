#!/usr/bin/env bash
# Spiegelt alle aktiven GitHub-Repos aus registry/projects.json auf einen
# zweiten Host (ECO-OPS-20261028-offsite-backup). URLs und Tokens werden nie
# ausgegeben. Erwartet MIRROR_REMOTE_URL und SOURCE_TOKEN (Lesezugriff auf
# private Repos); optional MIRROR_INCLUDE_PRIVATE_MANUSCRIPTS=true.
set -uo pipefail
: "${MIRROR_REMOTE_URL:?}"

repos="$(python3 - <<'PY'
import json, os
reg = json.load(open("registry/projects.json", encoding="utf-8"))
include_private = os.environ.get("MIRROR_INCLUDE_PRIVATE_MANUSCRIPTS", "").lower() == "true"
for p in reg.get("projects", []):
    if not p.get("enabled") or p.get("provider") != "github":
        continue
    if p.get("data_sensitivity") == "private-manuscript-source" and not include_private:
        print(f"#skip {p['repository']}")
        continue
    print(p["repository"])
PY
)"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
base="${MIRROR_REMOTE_URL%/}"
failed=0
ok=0
while IFS= read -r repo; do
  [ -n "$repo" ] || continue
  if [ "${repo#\#skip }" != "$repo" ]; then
    echo "${repo#\#skip }: private Manuskriptquelle (ECO-ARC-0030) – nicht gespiegelt."
    continue
  fi
  name="${repo#*/}"
  dir="$work/$name.git"
  if [ -n "${SOURCE_TOKEN:-}" ]; then
    src="https://x-access-token:${SOURCE_TOKEN}@github.com/${repo}.git"
  else
    src="https://github.com/${repo}.git"
  fi
  if ! git clone --quiet --bare "$src" "$dir" >/dev/null 2>&1; then
    echo "::warning::$repo: Klonen fehlgeschlagen."
    failed=1; continue
  fi
  git -C "$dir" fetch --quiet "$src" '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*' >/dev/null 2>&1
  if git -C "$dir" push --quiet --prune "$base/$name.git" '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*' >/dev/null 2>&1; then
    echo "$repo: gespiegelt."
    ok=$((ok + 1))
  else
    echo "::warning::$repo: Push zum Spiegel fehlgeschlagen (Ziel-Repo vorhanden, Zugang gültig?)."
    failed=1
  fi
  rm -rf "$dir"
done <<< "$repos"

echo "$ok Repo(s) gespiegelt."
exit "$failed"
