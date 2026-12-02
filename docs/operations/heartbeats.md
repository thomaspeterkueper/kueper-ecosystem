# Heartbeats und Erreichbarkeits-Monitore

```
Stand:   02.12.2026 – Heartbeat-Schritt in governance-sweep.yml, autonomous-loop.yml, ota-tech-object-audit.yml und den drei Backup-Workflows eingebaut (Thomas-Entscheidung 02.12.2026)
Version: 1.1.0
Task:    ECO-OPS-20261028-heartbeats
```

## Baustein

`tools/ops/heartbeat.sh <VARIABLENNAME> [success|fail]` ruft die URL aus der genannten Umgebungsvariablen auf. Fehlt sie, passiert nichts (Exit 0). Die URL wird nie ausgegeben; ein nicht erreichbarer Dienst bricht keinen Workflow ab. Tests: `tools/ops/test_heartbeat.py`.

Eingebaut als letzter Schritt des Jobs, mit `if: always()` – bei Erfolg Ping, bei Fehler `/fail`, bei Abbruch nichts:

```yaml
      - name: Heartbeat
        if: always()
        env:
          HEARTBEAT_GOVERNANCE_SWEEP: ${{ secrets.HEARTBEAT_GOVERNANCE_SWEEP }}
          JOB_STATUS: ${{ job.status }}
        run: |
          [ -f tools/ops/heartbeat.sh ] || exit 0
          case "$JOB_STATUS" in
            success) bash tools/ops/heartbeat.sh HEARTBEAT_GOVERNANCE_SWEEP ;;
            failure) bash tools/ops/heartbeat.sh HEARTBEAT_GOVERNANCE_SWEEP fail ;;
            *) echo "heartbeat: Job $JOB_STATUS – kein Ping" ;;
          esac
```

Die Backup-Workflows senden nur, wenn sie konfiguriert sind und tatsächlich gelaufen sind (`steps.cfg.outputs.enabled == 'true'`); ein übersprungener Lauf meldet nichts.

## Intervalle (Stand 02.12.2026)

Die Task nannte ursprünglich Agent Worker, PR Review und Knowledge Research Loop. Freigegeben hat Thomas am 02.12.2026 den Einbau in `governance-sweep.yml`, `autonomous-loop.yml` und `ota-tech-object-audit.yml`; die drei ursprünglich genannten Workflows (im Hybridbetrieb nach `claude-laeufe.md` wieder aktiv) haben noch keinen Heartbeat – ein Einbau dort braucht eine eigene Freigabe. Eingebaut:

| Heartbeat-Secret | Lauf | Takt | Grace-Zeit beim Dienst |
| --- | --- | --- | --- |
| `HEARTBEAT_GOVERNANCE_SWEEP` | `governance-sweep.yml` | täglich 06:05 UTC | 2 h |
| `HEARTBEAT_AUTONOMOUS_LOOP` | `autonomous-loop.yml` (nur noch Routing) | alle 15 Min. | 30 Min. |
| `HEARTBEAT_OTA_AUDIT` | `ota-tech-object-audit.yml` | täglich 04:47 UTC (zusätzlich bei Pushes auf die Audit-Pfade) | 2 h |
| `HEARTBEAT_OFFSITE_BACKUP` | `offsite-backup.yml` | täglich 01:23 UTC | 2 h |
| `HEARTBEAT_GIT_MIRROR` | `git-mirror.yml` | täglich 02:53 UTC | 2 h |
| `HEARTBEAT_RESTORE_DRILL` | `restore-drill.yml` | monatlich am 4., 03:37 UTC | 1 Tag |
| – | Claude-Läufe | – | **kein Heartbeat** (Thomas, 02.12.2026) – die URL stünde sonst im Lauf-Prompt |

Erreichbarkeits-Monitore (beim Dienst, ohne Code): noxiagame (Produktion), thomas-kueper.de, kueper.com, ecosystem-Dashboard, solarsciencefoundation (`https://solarsciencefoundation.vercel.app`).

## Status-Collector

`status/snapshot.json` trägt `generated_at: 2026-07-19`. Grund: `tools/collector/collect.py` wird von **keinem** Workflow aufgerufen; der Snapshot entstand einmalig von Hand. Der Live-Zustand kommt seither aus `app/api/status/route.ts`, das dieselben Prüfungen (Erreichbarkeit, Pflichtpfade, offene Tasks, Integrationen) bei jedem Aufruf direkt gegen die GitHub-API rechnet. `snapshot.json` ist damit ein historisches Artefakt; siehe Vermerk in `status/README.md`.

## Revisionen

| Version | Datum | Änderung |
| --- | --- | --- |
| 1.1.0 | 02.12.2026 | Heartbeat-Schritt in drei Workflows und den Backup-Workflows eingebaut; Claude-Läufe senden keinen Heartbeat (Thomas-Entscheidung 02.12.2026, ECO-OPS-20261028-heartbeats). |
| 1.0.0 | 13.11.2026 | Erste Fassung: Skript, Intervalle, Status-Collector. |
