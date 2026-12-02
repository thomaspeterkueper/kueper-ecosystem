---
id: ECO-OPS-20261028-security-baseline
title: Kostenlose Sicherheitsprüfungen für alle Repos aktivieren
status: parked
created: 2026-10-28
requested_by: T.P.K.
priority: low
estimated_effort: low
type: operations / security
---

# ECO-OPS-20261028-security-baseline — Kostenlose Sicherheitsprüfungen

**Origin:** Ressourcen- und Redundanz-Analyse (Chat 28.10.2026)
**Target:** kueper-ecosystem
**Status:** parked
**Created:** 2026-10-28
**Type:** operations / security

## Anlass

17 der 23 Repos sind öffentlich. Für öffentliche Repos sind CodeQL-Code-Scanning, Secret-Scanning und Dependabot-Warnungen/-Sicherheitsupdates kostenlos; für private Repos nicht. Viele Workflows arbeiten mit mächtigen Tokens – ein versehentlich eingechecktes Secret wäre gravierend.

## Gewünschte Änderung

1. Öffentliche Repos: Dependabot-Warnungen und -Sicherheitsupdates, Secret-Scanning und CodeQL (Standard-Setup) aktivieren. Mit `gh api` als Skript `tools/ops/enable-security.sh`, das den Stand je Repo ausgibt (idempotent).
2. Private Repos (knowledge-graph, buecherwelten, kueper-engineering, kueper-products, noxia-universe, noxia-realtime): `gitleaks` als PR-Workflow und Renovate oder Dependabot-Versionsupdates.
3. Ergebnis je Repo als Tabelle in `docs/operations/SECURITY_BASELINE.md`.

## Erwartetes Ergebnis

- Jedes Repo hat Secret-Erkennung und Abhängigkeits-Warnungen.
- Neue Funde landen im wöchentlichen Gesundheitsbericht (ECO-OPS-20261028-weekly-health).

## Stand 14.11.2026 (Ökosystem-Kreislauf, Claude)

Claude-Status: entschieden – Thomas-Entscheidung 02.12.2026

Geparkt ohne Umsetzung: Punkt 1 ändert Repository-Einstellungen, Punkt 2 legt Workflows unter `.github/` an – beides darf der Claude-Lauf nicht ohne Freigabe. Lesend geprüft (nur die drei Repos, die der Lauf per API sieht):

| Repo | Sichtbarkeit | Secret-Scanning | Push-Schutz | Dependabot-Sicherheitsupdates |
| --- | --- | --- | --- | --- |
| kueper-ecosystem | öffentlich | an | an | aus |
| noxiagame | privat | – (nicht verfügbar) | – | – |
| kueper-knowledge-graph | privat | – (nicht verfügbar) | – | – |

Hinweis: In der Liste unter Punkt 2 fehlt `noxiagame`, das ebenfalls privat ist.

## Rückfrage

1. Darf `tools/ops/enable-security.sh` angelegt und einmal von dir (oder mit deiner Freigabe vom Claude-Lauf) ausgeführt werden – es schaltet in allen öffentlichen Repos Dependabot-Warnungen und -Sicherheitsupdates, Secret-Scanning mit Push-Schutz und CodeQL-Standard-Setup ein?
2. Private Repos: `gitleaks`-PR-Workflow plus Dependabot-Versionsupdates (`.github/dependabot.yml`) je Repo – ja? Gilt das auch für `noxiagame`, wo Lockfiles und CI besonders empfindlich sind?

## Teilweise erledigt

Teilweise erledigt: 2026-12-02 – Skript und Vorlagen angelegt, nichts ausgeführt (Claude, mit Thomas). Thomas, 02.12.2026: Rückfrage 1 – Skript anlegen, Ausführung durch Thomas; Rückfrage 2 – Vorlagen für die privaten Repos, **ohne `noxiagame`**.

### Umgesetzt

- `tools/ops/enable-security.sh` (nicht ausgeführt): je öffentlichem Repo aus `registry/projects.json` (Sichtbarkeit zur Laufzeit per API) Dependabot-Warnungen, Dependabot-Sicherheitsupdates, Secret-Scanning mit Push-Schutz und CodeQL-Standard-Setup per `gh api`; private Repos werden nur gemeldet. `--dry-run` zeigt nur den Stand, `--repo owner/name` grenzt ein; Ausgabe als Markdown-Tabelle; idempotent. Mit einem Ersatz-`gh` geprüft (Dry-Run ohne schreibende Aufrufe, privates Repo übersprungen); `shellcheck` ohne Befund.
- Vorlagen für die privaten Repos unter `docs/templates/security-baseline/github/`: `workflows/gitleaks.yml` (PR-Workflow, nur lesend) und `dependabot.yml` (wöchentliche Versionsupdates für github-actions, npm, pip – beim Verteilen auf die tatsächlich genutzten Ökosysteme kürzen). Vorgesehen für `kueper-knowledge-graph`, `buecherwelten`, `kueper-engineering`, `kueper-products`, `noxia-universe`, `noxia-realtime`; nicht für `noxiagame`.
- `docs/operations/SECURITY_BASELINE.md` 1.0.0 mit Ablauf, Vorlagen und bisherigem Stand.

### Restpunkte

1. Thomas: `tools/ops/enable-security.sh --dry-run`, dann ohne `--dry-run` ausführen (braucht Admin-Rechte) und die ausgegebene Tabelle in `docs/operations/SECURITY_BASELINE.md` („Stand je Repo“) übernehmen.
2. Verteilen der Vorlagen in die privaten Repos ist ein eigener Schritt (je Repo ein Branch und ein Workflow-Neuzugang unter `.github/`, also je Repo freigabepflichtig).
