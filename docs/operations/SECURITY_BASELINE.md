# Sicherheits-Grundausstattung der Repos

```
Stand:   02.12.2026 – Skript und Vorlagen angelegt, noch nicht ausgeführt bzw. verteilt
Version: 1.0.0
Task:    ECO-OPS-20261028-security-baseline
```

## Öffentliche Repos

`tools/ops/enable-security.sh` schaltet je öffentlichem Repo aus `registry/projects.json` ein: Dependabot-Warnungen, Dependabot-Sicherheitsupdates, Secret-Scanning mit Push-Schutz und CodeQL-Standard-Setup (Repos ohne unterstützte Sprache werden dabei übersprungen). Die Sichtbarkeit wird zur Laufzeit abgefragt; private Repos werden nicht verändert.

```bash
tools/ops/enable-security.sh --dry-run    # nur Stand als Tabelle
tools/ops/enable-security.sh              # einschalten, danach Stand
```

Ausführen nur durch Thomas (Admin-Rechte; Änderung von Repo-Einstellungen). Die ausgegebene Tabelle gehört danach in den Abschnitt „Stand je Repo“.

## Private Repos

Vorlagen (Verteilung in die Repos ist ein eigener Schritt, je Repo ein Branch):

| Vorlage | Ziel im Repo | Zweck |
| --- | --- | --- |
| `docs/templates/security-baseline/github/workflows/gitleaks.yml` | `.github/workflows/gitleaks.yml` | Secret-Suche in den Commits jedes Pull Requests |
| `docs/templates/security-baseline/github/dependabot.yml` | `.github/dependabot.yml` | wöchentliche Versionsupdates; nur die Ökosysteme behalten, die das Repo nutzt |

Vorgesehen für: `kueper-knowledge-graph`, `buecherwelten`, `kueper-engineering`, `kueper-products`, `noxia-universe`, `noxia-realtime`. **Nicht** für `noxiagame` (Thomas, 02.12.2026: Lockfiles und CI dort besonders empfindlich).

## Stand je Repo

Lesend geprüft am 14.11.2026 (nur die drei Repos, die der damalige Lauf sah):

| Repo | Sichtbarkeit | Secret-Scanning | Push-Schutz | Dependabot-Sicherheitsupdates |
| --- | --- | --- | --- | --- |
| kueper-ecosystem | öffentlich | an | an | aus |
| noxiagame | privat | – (nicht verfügbar) | – | – |
| kueper-knowledge-graph | privat | – (nicht verfügbar) | – | – |

Vollständige Tabelle folgt nach dem ersten Lauf von `enable-security.sh`.

## Revisionen

| Version | Datum | Änderung |
| --- | --- | --- |
| 1.0.0 | 02.12.2026 | Erste Fassung: Skript, Vorlagen, Ausnahme `noxiagame` (Thomas-Entscheidung 02.12.2026). |
