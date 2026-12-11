# Secrets-Inventur

```
Stand:   11.12.2026 – `KUEPER_KG_READ_TOKEN` (Vercel-Projekt `kueper-com`) und seine optionale Credential-Prüfung ergänzt; 08.12.2026 – Zweck und Rechte von `KUEPER_WORKFLOW_TOKEN` korrigiert; 02.12.2026 – Heartbeat-, Backup- und Spiegel-Secrets ergänzt (Thomas-Entscheidung 02.12.2026); 13.11.2026 erste Fassung (ECO-OPS-20261028-secret-health)
Pflege:  bei jedem neuen, umbenannten oder entfernten Secret
```

Diese Datei listet **Namen, Zweck und Nutzer** aller Credentials der Control Plane. **Sie enthält niemals Werte** – auch keine gekürzten, maskierten oder Präfixe.

Quelle der Zuordnung: `secrets.*` in `.github/workflows/*.yml` und Umgebungsvariablen in `tools/` und `app/` (Stand `main`, 13.11.2026). Workflow-Zustand laut GitHub-API am selben Tag; seit 13.11.2026 sind sechs Sprachmodell-Workflows abgeschaltet und durch Claude-Läufe ersetzt (`docs/operations/claude-laeufe.md`).

Felder „Ablauf“ und „Rechteumfang“ sind nur dort eingetragen, wo sie aus dem Repository belegbar sind. Alles mit „offen – Thomas“ kann nur der Owner im jeweiligen Anbieter-Konto nachsehen.

## GitHub-Actions-Secrets (`kueper-ecosystem`)

| Secret | Zweck | Nutzende Workflows (aktiv) | Nutzende Workflows (abgeschaltet) | Anbieter | Rechteumfang | Ablauf | Erneuert durch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `KUEPER_BOT_TOKEN` | Schreib-/Lesezugriff auf die registrierten Repos (Routing, Sweep, Audit, Branch-Hygiene, Gesundheitsbericht, Spiegel) | `autonomous-loop.yml`, `governance-sweep.yml`, `branch-hygiene-dry-run.yml`, `ota-tech-object-audit.yml`, `scion-science-handoff-tests.yml`, `targeted-research.yml`, `weekly-health.yml`, `credential-health.yml`, `git-mirror.yml` | `agent-worker-v7.yml`, `canon-conflict-loop.yml`, `knowledge-research-loop.yml`, `ota-evidence-sweep.yml`, `ota-workqueue-research.yml`, `pr-review-agent.yml` | GitHub (PAT) | offen – Thomas (fine-grained? welche Repos?) | offen – Thomas | Thomas |
| `KUEPER_WORKFLOW_TOKEN` | Pushes des Agent Workers, die `.github/workflows/` ändern (`tools/worker/git_credentials.py`); ohne gültiges Token scheitern nur diese Änderungen | `agent-worker-v7.yml` | – | GitHub (PAT) | nötig: Contents: write und Workflows: write auf den Ziel-Repos; tatsächlicher Umfang offen – Thomas | am 08.12.2026 erneuert; GitHub meldet kein Ablaufdatum | Thomas |
| `DEEPSEEK_API_KEY` | Sprachmodell-Aufrufe (Worker, Review, Recherche) | `targeted-research.yml` (manuell) | `agent-worker-v7.yml`, `canon-conflict-loop.yml`, `knowledge-research-loop.yml`, `ota-evidence-sweep.yml`, `ota-workqueue-research.yml`, `pr-review-agent.yml` | DeepSeek | API-Schlüssel, Guthaben vorab | kein Ablauf, aber Guthaben (402 bei leerem Konto) | Thomas |
| `AI_GATEWAY_API_KEY` | Vercel AI Gateway (Recherche mit Exa, `tools/research/agent-with-exa.mjs`) | `exa-gateway-smoke.yml`, `targeted-research.yml` | `knowledge-research-loop.yml`, `ota-evidence-sweep.yml`, `ota-workqueue-research.yml` | Vercel | Gateway-Schlüssel, Guthaben vorab | kein Ablauf bekannt, aber Guthaben | Thomas |
| `SUPABASE_URL` | Adresse des Task-Bus-Projekts (`ecosystem.*`) | `autonomous-loop.yml` | `agent-worker-v7.yml`, `pr-review-agent.yml` | Supabase | kein Geheimnis im engeren Sinn, aber als Secret geführt | – | – |
| `SUPABASE_SECRET_KEY` | Server-Schlüssel für den Task-Bus | `autonomous-loop.yml` | `agent-worker-v7.yml`, `pr-review-agent.yml` | Supabase | volle Datenbankrechte (Secret Key umgeht RLS) | offen – Thomas | Thomas |

`credential-health.yml` (seit 02.12.2026) liest außerdem `KUEPER_WORKFLOW_TOKEN`, `DEEPSEEK_API_KEY`, `AI_GATEWAY_API_KEY`, `SUPABASE_URL` und `SUPABASE_SECRET_KEY`, nur zur Prüfung.

### Seit 02.12.2026 vorbereitet, noch nicht angelegt (Owner-Handlung)

Alle folgenden Secrets sind optional: Fehlt eines, überspringt der Workflow den betreffenden Schritt ohne Fehler.

| Secret | Zweck | Nutzende Workflows | Anbieter | Rechteumfang | Request |
| --- | --- | --- | --- | --- | --- |
| `HEARTBEAT_GOVERNANCE_SWEEP` | Heartbeat-URL | `governance-sweep.yml` | Heartbeat-Dienst | nur Ping | ECO-OPS-20261028-heartbeats |
| `HEARTBEAT_AUTONOMOUS_LOOP` | Heartbeat-URL | `autonomous-loop.yml` | Heartbeat-Dienst | nur Ping | ECO-OPS-20261028-heartbeats |
| `HEARTBEAT_OTA_AUDIT` | Heartbeat-URL | `ota-tech-object-audit.yml` | Heartbeat-Dienst | nur Ping | ECO-OPS-20261028-heartbeats |
| `HEARTBEAT_OFFSITE_BACKUP`, `HEARTBEAT_RESTORE_DRILL`, `HEARTBEAT_GIT_MIRROR` | Heartbeat-URLs | `offsite-backup.yml`, `restore-drill.yml`, `git-mirror.yml` | Heartbeat-Dienst | nur Ping | ECO-OPS-20261028-offsite-backup |
| `BACKUP_R2_ACCOUNT_ID`, `BACKUP_R2_ACCESS_KEY_ID`, `BACKUP_R2_SECRET_ACCESS_KEY`, `BACKUP_R2_BUCKET` | Ablage der Sicherungen | `offsite-backup.yml`, `restore-drill.yml` | Cloudflare R2 | Schreib-/Leserecht nur auf den Backup-Bucket | ECO-OPS-20261028-offsite-backup |
| `BACKUP_AGE_RECIPIENT` | öffentliche(r) age-Schlüssel für die Verschlüsselung; der private Hauptschlüssel bleibt offline | `offsite-backup.yml` | – | kein Geheimnis im engeren Sinn | ECO-OPS-20261028-offsite-backup |
| `BACKUP_AGE_DRILL_IDENTITY` | optional: privater Schlüssel eines eigenen Drill-Empfängers (sein öffentlicher Teil steht zusätzlich in `BACKUP_AGE_RECIPIENT`) | `restore-drill.yml` | – | entschlüsselt alle damit verschlüsselten Dumps | ECO-OPS-20261028-offsite-backup |
| `BACKUP_DB_URL_NOXIA`, `BACKUP_DB_URL_KG`, `BACKUP_DB_URL_SSF` | Verbindung je Supabase-Projekt mit eigenem lesendem Backup-Nutzer | `offsite-backup.yml`, `restore-drill.yml` | Supabase | nur lesend | ECO-OPS-20261028-offsite-backup |
| `MIRROR_REMOTE_URL` | Basis-URL des Spiegel-Hosts mit Push-Zugang | `git-mirror.yml` | Spiegel-Host (offen – Thomas) | Push auf die Spiegel-Repos | ECO-OPS-20261028-offsite-backup |

Automatisch von GitHub gestellt und nicht zu pflegen: `GITHUB_TOKEN`.

## Weitere Credentials außerhalb der Actions-Secrets

| Name | Ort | Zweck | Nutzer | Anbieter | Rechteumfang | Ablauf | Erneuert durch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `KUEPER_KG_READ_TOKEN` | Vercel-Umgebung des Projekts `kueper-com` (Production und Preview); optional als GitHub-Actions-Secret in `kueper-ecosystem` für den Credential-Check gespiegelt | Build liest `exports/document-references-0.1.json` aus `kueper-knowledge-graph` (`scripts/sync-legal.mjs` in `kueper.com`) | Vercel-Build von `kueper.com`, Credential-Check | GitHub (fine-grained PAT) | Contents: read auf `thomaspeterkueper/kueper-knowledge-graph` (Metadata: read vergibt GitHub automatisch) | am 08.12.2026 erneuert (ECO-OPS-20261206-kueper-com-kg-read-token); Ablaufdatum offen – Thomas | Thomas |
| `kueper_github_dispatch_token` | Supabase Vault | Externer Scheduler stößt GitHub-Workflows an (`docs/operations/external-scheduler.md`) | `public.kueper_enable_external_scheduler()` und Cron-Jobs | GitHub (PAT) | soll nur Workflow-Dispatch in `kueper-ecosystem` dürfen | offen – Thomas | Thomas |
| `SUPABASE_SERVICE_ROLE_KEY` bzw. `SUPABASE_SECRET_KEY` | Vercel-Umgebung des Dashboards | `app/api/traces`, `app/api/operations` | Control-Plane-Dashboard | Supabase | volle Datenbankrechte | offen – Thomas | Thomas |
| `SUPABASE_URL` | Vercel-Umgebung des Dashboards | wie oben | Control-Plane-Dashboard | Supabase | – | – | – |
| `VERCEL_OIDC_TOKEN` | Vercel-Laufzeit (automatisch) | Ersatz für `AI_GATEWAY_API_KEY` in `agent-with-exa.mjs`, wenn auf Vercel ausgeführt | Recherche-Agent | Vercel | kurzlebig, automatisch | automatisch | – |
| `OPENAI_API_KEY` | Umgebung beim manuellen Aufruf | `tools/loop/orchestrate.py` verlangt ihn; in keinem Workflow gesetzt | nur manuell | OpenAI | offen – Thomas | offen – Thomas | Thomas |

## Andere Projekte

Secrets der übrigen registrierten Repos (z. B. `noxiagame` mit Vercel- und Supabase-Umgebung, Cron-Routen) sind hier **nicht** erfasst; jedes Projekt führt seine Inventur selbst. Die Vercel-Umgebungsvariablen aller Projekte kann nur Thomas vollständig einsehen.

## Prüfung

`tools/ops/credential_health.py` prüft die Secrets der Control Plane ohne Werte auszugeben (Status, Ablaufdatum, Restguthaben) – siehe dort. Seit 02.12.2026 läuft es täglich über `.github/workflows/credential-health.yml`; bei einem Problem schlägt der Lauf fehl und pflegt `external-tasks/open/ECO-OPS-credential-alert.md`.

Seit 11.12.2026 prüft der Credential-Check zusätzlich `KUEPER_KG_READ_TOKEN` gegen `thomaspeterkueper/kueper-knowledge-graph`. Dafür muss derselbe Tokenwert einmalig als GitHub-Actions-Secret `KUEPER_KG_READ_TOKEN` in `kueper-ecosystem` hinterlegt werden (Owner-Handlung, optional); fehlt der Spiegel, meldet der Check nur `missing` und schlägt nicht fehl. So fällt ein ablaufendes Token vor dem nächsten roten Vercel-Build von `kueper.com` auf.

## Bekannte Altlasten

- `DEEPSEEK_API_KEY` und `SUPABASE_*` werden nach der Ablösung durch Claude-Läufe nur noch von `targeted-research.yml` bzw. `autonomous-loop.yml` gebraucht. Werden diese Workflows ebenfalls umgestellt, können die Secrets gelöscht werden.
- `OPENAI_API_KEY` (`tools/loop/orchestrate.py`) ist in keinem Workflow verdrahtet.
