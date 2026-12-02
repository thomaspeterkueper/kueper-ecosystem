#!/usr/bin/env bash
# Kostenlose GitHub-Sicherheitsfunktionen für die öffentlichen Repos des
# Ökosystems einschalten (ECO-OPS-20261028-security-baseline).
#
#   tools/ops/enable-security.sh --dry-run          # nur Stand anzeigen, nichts ändern
#   tools/ops/enable-security.sh                    # einschalten, danach Stand anzeigen
#   tools/ops/enable-security.sh --repo owner/name  # nur ein Repo (mehrfach möglich)
#
# Je öffentlichem Repo aus registry/projects.json (enabled, provider github):
#   - Dependabot-Warnungen               PUT   /repos/{r}/vulnerability-alerts
#   - Dependabot-Sicherheitsupdates      PUT   /repos/{r}/automated-security-fixes
#   - Secret-Scanning + Push-Schutz      PATCH /repos/{r} (security_and_analysis)
#   - CodeQL-Standard-Setup              PATCH /repos/{r}/code-scanning/default-setup
# Private Repos werden nur gemeldet (dort sind diese Funktionen kostenpflichtig;
# Vorlagen für gitleaks und Dependabot-Versionsupdates liegen unter
# docs/templates/security-baseline/). Idempotent: bereits aktive Funktionen
# werden erneut auf denselben Wert gesetzt. Braucht ein `gh`, das mit
# Admin-Rechten auf die Repos angemeldet ist. Ausgabe als Markdown-Tabelle für
# docs/operations/SECURITY_BASELINE.md. Ändert keine privaten Repos und
# keine Workflows.
set -uo pipefail

dry_run=0
repos=()
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) dry_run=1 ;;
    --repo) shift; repos+=("${1:?--repo braucht owner/name}") ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "Unbekannte Option: $1" >&2; exit 2 ;;
  esac
  shift
done

root="$(cd "$(dirname "$0")/../.." && pwd)"
if [ "${#repos[@]}" -eq 0 ]; then
  mapfile -t repos < <(python3 - "$root/registry/projects.json" <<'PY'
import json, sys
for p in json.load(open(sys.argv[1], encoding="utf-8")).get("projects", []):
    if p.get("enabled") and p.get("provider") == "github":
        print(p["repository"])
PY
)
fi

state() {  # $1 repo -> eine Tabellenzeile mit dem aktuellen Stand
  local r="$1" vis da ds ss pp cq
  vis="$(gh api "repos/$r" --jq '.visibility' 2>/dev/null || echo '?')"
  if gh api "repos/$r/vulnerability-alerts" >/dev/null 2>&1; then da="an"; else da="aus"; fi
  ds="$(gh api "repos/$r/automated-security-fixes" --jq 'if .enabled then "an" else "aus" end' 2>/dev/null || echo '?')"
  ss="$(gh api "repos/$r" --jq '.security_and_analysis.secret_scanning.status // "–"' 2>/dev/null || echo '?')"
  pp="$(gh api "repos/$r" --jq '.security_and_analysis.secret_scanning_push_protection.status // "–"' 2>/dev/null || echo '?')"
  cq="$(gh api "repos/$r/code-scanning/default-setup" --jq '.state' 2>/dev/null || echo '–')"
  echo "| \`$r\` | $vis | $da | $ds | $ss | $pp | $cq |"
}

enable() {  # $1 repo
  local r="$1" failed=0
  gh api -X PUT "repos/$r/vulnerability-alerts" >/dev/null 2>&1 || { echo "  $r: Dependabot-Warnungen fehlgeschlagen" >&2; failed=1; }
  gh api -X PUT "repos/$r/automated-security-fixes" >/dev/null 2>&1 || { echo "  $r: Dependabot-Sicherheitsupdates fehlgeschlagen" >&2; failed=1; }
  gh api -X PATCH "repos/$r" \
    -f 'security_and_analysis[secret_scanning][status]=enabled' \
    -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled' >/dev/null 2>&1 \
    || { echo "  $r: Secret-Scanning/Push-Schutz fehlgeschlagen" >&2; failed=1; }
  # CodeQL-Standard-Setup lehnt Repos ohne unterstützte Sprache ab (HTTP 422) – kein Fehler.
  if ! out="$(gh api -X PATCH "repos/$r/code-scanning/default-setup" -f state=configured 2>&1)"; then
    case "$out" in
      *422*|*"no supported languages"*|*"not supported"*) echo "  $r: CodeQL – keine unterstützte Sprache, übersprungen" >&2 ;;
      *) echo "  $r: CodeQL-Standard-Setup fehlgeschlagen" >&2; failed=1 ;;
    esac
  fi
  return "$failed"
}

rc=0
if [ "$dry_run" = "0" ]; then
  for r in "${repos[@]}"; do
    vis="$(gh api "repos/$r" --jq '.visibility' 2>/dev/null || echo '?')"
    if [ "$vis" = "public" ]; then
      echo "Einschalten: $r" >&2
      enable "$r" || rc=1
    else
      echo "Übersprungen ($vis): $r" >&2
    fi
  done
else
  echo "Dry-Run: es wird nichts geändert." >&2
fi

echo "| Repo | Sichtbarkeit | Dependabot-Warnungen | Dependabot-Sicherheitsupdates | Secret-Scanning | Push-Schutz | CodeQL-Standard-Setup |"
echo "| --- | --- | --- | --- | --- | --- | --- |"
for r in "${repos[@]}"; do state "$r"; done
exit "$rc"
