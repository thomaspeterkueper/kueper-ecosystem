---
id: ECO-OPS-credential-alert
title: Credential-Warnung – Secret ungültig, läuft ab oder Guthaben niedrig
status: done
created: 2026-12-07
requested_by: tools/ops/credential_health.py
priority: high
type: operations / credentials
---

# ECO-OPS-credential-alert — Credential-Warnung

## Anlass

Letzte Prüfung: 2026-12-07. Diese Datei wird bei jedem Lauf überschrieben, nicht neu angelegt.

| Secret | Status | Befund | Ablauf | Guthaben |
| --- | --- | --- | --- | --- |
| `KUEPER_WORKFLOW_TOKEN` | error | 401 – Token ungültig oder abgelaufen | – | – |
| `DEEPSEEK_API_KEY` | low | Konto meldet is_available=false | – | -0.00 USD |

## Gewünschte Änderung

Owner-Handlung: Secret im jeweiligen Anbieter-Konto erneuern oder Guthaben aufladen, dann in GitHub unter Settings → Secrets aktualisieren. Siehe `docs/operations/SECRETS_INVENTORY.md`.

## Erledigt

Status: done
Erledigt: 2026-12-08 (Thomas: Workflow-Token erneuert, DeepSeek-Guthaben aufgeladen; Claude: geprüft)
Umgesetzt: Credential-Check 48054199596 grün, alle fünf Secrets ok.
