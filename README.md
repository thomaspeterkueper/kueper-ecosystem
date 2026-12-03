# KUEPER Ecosystem

Übergreifendes Architektur- und Governance-Repository für das KUEPER-Projektsystem.

Dieses Repository ist nicht die Website, nicht der Knowledge Graph, nicht SSF und nicht NOXIA. Es beschreibt, wie diese Projekte zusammenhängen, welche Zuständigkeiten gelten und welche gemeinsamen Regeln für Zusammenarbeit, Datenflüsse, IDs, Dokumenttypen und Entscheidungen verbindlich sind.

## Zweck

`kueper-ecosystem` ist die Meta-Ebene des Projektverbunds.

Es beantwortet Fragen wie:

- Welche Repositories gibt es?
- Welche Rolle hat jedes Repository?
- Was ist Source of Truth wofür?
- Welche Verweisrichtungen gelten?
- Wie werden Änderungen behandelt, die andere Repositories betreffen?
- Welche gemeinsamen Architekturentscheidungen gelten systemweit?
- Welche ID-, Metadaten- und Dokumentstandards sind verbindlich?

## Nicht-Zweck

Dieses Repository enthält nicht:

- fachliche Grundlageninhalte wie Physik, Mathematik oder Biologie,
- Lernmodule,
- Spielmechaniken,
- Website-Implementierung,
- fiktionale Inhalte,
- produktive Exporte des Knowledge Graph.

Diese Inhalte bleiben in den jeweils zuständigen Repositories.

## Repository-Landkarte

| Repository | Rolle |
|---|---|
| `kueper-ecosystem` | Übergreifende Architektur, Governance, Zuständigkeiten, Systemvereinbarungen |
| `kueper.com` | Wissenschaftliches KUE-Archiv / öffentliche Wissens- und Grundlagenpublikation |
| `kueper-knowledge-graph` | Semantische Ebene: Entitäten, Relationen, Knowledge Domains, KXF-Exporte, Mappings |
| `solarsciencefoundation` | Lernplattform: Module, Lernpfade, Übungen, Fortschritt, API-Schicht |
| `noxiagame` | Spielerische Anwendung und Simulation |
| `thomas-kueper.de` | Autorenwebsite, Werke, Philosophie, öffentliche Autorendarstellung |
| `overtime-archive.org` | Werkbezogene Real/Fiction-Exploration und fiktionale Anwendungsschicht |

## Dokument-Reviews (KUE / OTA)

**Verbindlicher Einstieg für neue Chats, Agenten und Reviewer:** [Dokument-Review – Mechanismus und Betriebsstatus](docs/operations/document-review-mechanism.md). Regeln: [ECO-ARC-0037](decisions/ECO-ARC-0037-2026-DE.md). Fälligkeiten stehen im Originaldokument (`review.next`), nicht in einzelnen ChatGPT-Automationen. Der zentrale automatische Fälligkeitsscanner ist gesondert nachzuweisen.

## Startdokumente

- [`docs/system-map.md`](docs/system-map.md)
- [`docs/repository-roles.md`](docs/repository-roles.md)
- [`docs/source-of-truth.md`](docs/source-of-truth.md)
- [`docs/cross-repository-workflow.md`](docs/cross-repository-workflow.md)
- [`docs/onboarding-template.md`](docs/onboarding-template.md) — verbindliche Vorlage für neue Projekte
- [`docs/drive-exchange-standard.md`](docs/drive-exchange-standard.md) — verbindlicher Drive-Exchange- und Asset-Workshop-Standard (Exchange/Workshop, nicht Source of Truth; `ECO-ARC-0039`)
- [`docs/development-checkpoints.md`](docs/development-checkpoints.md) – auffindbarer Entwicklungsstand je Repository; Einstieg für dieses Repository: [`docs/development/README.md`](docs/development/README.md)
- [`docs/programs/README.md`](docs/programs/README.md) — registrierte Cross-Repository-Programme und ihre Zuständigkeitsverteilung
- [`decisions/README.md`](decisions/README.md)

## Grundsatz

Jedes Projekt bleibt Source of Truth nur für seinen eigenen Zuständigkeitsbereich.

Wenn eine Änderung ein anderes Repository betrifft, wird sie nicht direkt umgesetzt. Stattdessen wird im Ziel-Repository unter `external-tasks/open/` eine Markdown-Anforderung angelegt. Bearbeitete Anforderungen werden später nach `done/` beziehungsweise `rejected/` verschoben.

Das verbindliche Dateiformat dieser Anforderungen legt [`decisions/ECO-ARC-0006-2026-DE.md`](decisions/ECO-ARC-0006-2026-DE.md) fest (Vorlage: [`docs/templates/external-task-template.md`](docs/templates/external-task-template.md), Prüfung: `tools/lint-external-tasks/lint.py`). Der beobachtete Ist-Zustand aller Projekte liegt in [`status/snapshot.json`](status/snapshot.json), erzeugt von `tools/collector/collect.py`.

**Vor der Vergabe einer neuen `OTA-*`- oder `ENG-*`-Signatur muss [`registry/ota-signature-index.json`](registry/ota-signature-index.json) konsultiert werden** ([`decisions/ECO-ARC-0032-2026-DE.md`](decisions/ECO-ARC-0032-2026-DE.md)). Mehrfache unabhängig entstandene Kollisionen bei OTA-TEC-Signaturen (u. a. `0035`–`0037`, `0088`–`0097`) haben gezeigt, dass Stichproben-Suche allein nicht ausreicht. Der Google-Drive-Anteil des `overtime-archive`-Bestands ist noch nicht automatisiert erfasst und muss bis auf Weiteres von Hand aktuell gehalten werden.

## Status

Initialer Architektur-Grundstock. Noch nicht kanonisch vollständig.
