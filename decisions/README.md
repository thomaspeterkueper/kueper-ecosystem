# Architecture Decisions

Status: draft  
Repository: `kueper-ecosystem`

## Zweck

Dieser Ordner sammelt systemweite Architekturentscheidungen des KUEPER-Ökosystems.

Eine Entscheidung gehört hierher, wenn sie mehrere Repositories betrifft oder Grundregeln des gesamten Systems festlegt.

## Abgrenzung

Nicht jede lokale Repository-Entscheidung gehört hierher.

Beispiele für lokale Entscheidungen:

- konkrete CSS-Struktur in `kueper.com`,
- konkrete Komponente in `solarsciencefoundation`,
- konkreter Gameplay-Wert in `noxiagame`,
- konkrete KG-Entität im Knowledge Graph.

Diese Entscheidungen bleiben im jeweiligen Repository.

## Schema

Empfohlenes Dateischema:

```text
ECO-ARC-0001-YYYY-DE.md
```

Beispiel:

```text
ECO-ARC-0001-2026-DE.md
```

## Statuswerte

Empfohlene Statuswerte:

- `draft` — Entwurf, noch nicht verbindlich
- `proposed` — vorgeschlagen zur Diskussion
- `accepted` — akzeptiert und systemweit gültig
- `superseded` — durch spätere Entscheidung ersetzt
- `rejected` — abgelehnt

## Minimale Struktur

```md
# ECO-ARC-0001-YYYY-DE — Titel

Status: draft  
Datum: YYYY-MM-DD  
Scope: systemweit  
Betroffene Repositories: ...

## Kontext
## Entscheidung
## Begründung
## Auswirkungen
## Nicht entschieden
## Folgeaufgaben
```

## Entscheidungen

- [ECO-ARC-0005-2026-DE — Status- und Monitoring-Control-Plane](./ECO-ARC-0005-2026-DE.md) — `accepted`
- [ECO-ARC-0006-2026-DE — Kanonisches External-Task-Format](./ECO-ARC-0006-2026-DE.md) — `accepted`
- [ECO-ARC-0007-2026-DE — Dokument-Architektur des KUEPER-Ökosystems](./ECO-ARC-0007-2026-DE.md) — `accepted`
- [ECO-ARC-0008-2026-DE — Noxia-Universum: Buchkanon, OTA-Grenze und SSF-Dualität](./ECO-ARC-0008-2026-DE.md) — `accepted`
- [ECO-ARC-0009-2026-DE — Mishkenaz: Sprachforschung und In-universe-Sprache Dvarakas](./ECO-ARC-0009-2026-DE.md) — `accepted`
- [ECO-ARC-0010-2026-DE — Omnizedenz: Überblick + Vertiefung](./ECO-ARC-0010-2026-DE.md) — `accepted`
- [ECO-ARC-0011-2026-DE — AVI-Modell: Überblick + Vertiefung](./ECO-ARC-0011-2026-DE.md) — `accepted`
- [ECO-ARC-0012-2026-DE — Kontrakomologie / Contracomology: Registrierung einer bestehenden Fassade](./ECO-ARC-0012-2026-DE.md) — `accepted`
- [ECO-ARC-0013-2026-DE — KUEPER Archive Core: gemeinsames Datenbankschema für Dokumentarchive](./ECO-ARC-0013-2026-DE.md) — `accepted`
- [ECO-ARC-0014-2026-DE — Kanonisches Domain-Präfix: KD, nicht KNOW](./ECO-ARC-0014-2026-DE.md) — `accepted`
- [ECO-ARC-0015-2026-DE — Präzisierung: levelfreie KD:<DOMAIN>-Form](./ECO-ARC-0015-2026-DE.md) — `accepted`
- [ECO-ARC-0016-2026-DE — Fünf neue Projekte: Endia, Zereya, Davaru, Fluíde Hermeneutik, Resonanz-Ethik](./ECO-ARC-0016-2026-DE.md) — `accepted`
- [ECO-ARC-0017-2026-DE — KD-Domain-Granularität und Präfixkollisionen (SSF-Import)](./ECO-ARC-0017-2026-DE.md) — `accepted`
- [ECO-ARC-0018-2026-DE — Geschützte Universe-Timeline als interner Consumer](./ECO-ARC-0018-2026-DE.md) — `proposed`
- [ECO-ARC-0019-2026-DE — Autonome Ecosystem- und Project-Loops](./ECO-ARC-0019-2026-DE.md) — `accepted`
- [ECO-ARC-0020-2026-DE — Autonomes Routing von Folge-Requests](./ECO-ARC-0020-2026-DE.md) — `accepted`
- [ECO-ARC-0021-2026-DE — Kontrollierte Knowledge Expansion und multilingualer Research-Loop](./ECO-ARC-0021-2026-DE.md) — `accepted`
- [ECO-ARC-0022-2026-DE — Research Candidate Validation und Canon-Conflict-Loop](./ECO-ARC-0022-2026-DE.md) — `accepted`
- [ECO-ARC-0023-2026-DE — Automatische Wiederaufnahme geparkter Tasks](./ECO-ARC-0023-2026-DE.md) — `accepted`
- [ECO-ARC-0024-2026-DE — Supabase Task Bus als operative State Plane](./ECO-ARC-0024-2026-DE.md) — `accepted`
- [ECO-ARC-0025-2026-DE — Execution Plane, Provider- und Kostenrouting](./ECO-ARC-0025-2026-DE.md) — `accepted`
- [ECO-ARC-0026-2026-DE — Provider Circuit Breaker für Billing- und Verfügbarkeitsfehler](./ECO-ARC-0026-2026-DE.md) — `accepted`
- [ECO-ARC-0027-2026-DE — Request, Task und Normierungsstelle](./ECO-ARC-0027-2026-DE.md) — `accepted`
- [ECO-ARC-0028-2026-DE — Systemweite KI-Transparenz für öffentliche Publikationen](./ECO-ARC-0028-2026-DE.md) — `accepted`
- [ECO-ARC-0029-2026-DE — Mehrfach-Agenten-Zusammenarbeit am selben Repository](./ECO-ARC-0029-2026-DE.md) — `superseded` (siehe ECO-ARC-0034)
- [ECO-ARC-0032-2026-DE — Cross-Repository Signatur-Registry](./ECO-ARC-0032-2026-DE.md) — `accepted`
- [ECO-ARC-0033-2026-DE — Mehrfach-Agenten-Zusammenarbeit](./ECO-ARC-0033-2026-DE.md) — `superseded` (siehe ECO-ARC-0034)
- [ECO-ARC-0034-2026-DE — Mehrfach-Agenten-Zusammenarbeit (konsolidierte Fassung)](./ECO-ARC-0034-2026-DE.md) — `accepted`
- [ECO-ARC-0030-2026-DE — Private Manuscript Repositories](./ECO-ARC-0030-2026-DE.md) — `accepted`
- [ECO-ARC-0031-2026-DE — Registry-Erweiterung, Buecherwelten, Engineering-Code](./ECO-ARC-0031-2026-DE.md) — `accepted`
- [ECO-ARC-0035-2026-DE — Registrierung KUEPER Products, Rolle productization und Code PROD](./ECO-ARC-0035-2026-DE.md) — `accepted`
- [ECO-ARC-0036-2026-DE — Herkunftsebene und Prüfstand von Aussagen](./ECO-ARC-0036-2026-DE.md) — `proposed`
- [ECO-ARC-0037-2026-DE — Wiederkehrende Begutachtung von KUE- und OTA-Dokumenten](./ECO-ARC-0037-2026-DE.md) — `accepted`
- [ECO-ARC-0038-2026-DE – Zuordnung realwissenschaftlicher Inhalte zwischen OTA und kueper.com](./ECO-ARC-0038-2026-DE.md) – `accepted`
- [ECO-ARC-0039-2026-DE — Google Drive als Exchange- und Workshop-Fläche, nicht als Source of Truth](./ECO-ARC-0039-2026-DE.md) — `accepted`
- [ECO-ARC-0040-2026-DE – Produkt-Identitäten in KUEPER Products: PROD-NNNN](./ECO-ARC-0040-2026-DE.md) – `accepted`
- [ECO-ARC-0041-2026-DE – Registrierung KUEPER Research, Rolle research-coordination und Code KRES](./ECO-ARC-0041-2026-DE.md) – `accepted`
- [ECO-ARC-0042-2026-DE – Registrierung Resonanzlinguistik (RESLING) und Chronoglyphik (CHG), Rolle research](./ECO-ARC-0042-2026-DE.md) – `accepted`
- [ECO-ARC-0043-2026-DE – Geschützte interne Forschungsübersicht /internal/research](./ECO-ARC-0043-2026-DE.md) – `accepted`
- [ECO-ARC-0044-2026-DE – Owner-Einträge mit Passkey-Signatur auf /internal/research](./ECO-ARC-0044-2026-DE.md) – `accepted`

## Erste mögliche Entscheidungen

Noch anzulegen:

- ECO-ARC-0001 — Repository-Rollen und Source-of-Truth-Regel
- ECO-ARC-0002 — Cross-Repository-Workflow
- ECO-ARC-0003 — ID- und Metadatenkonventionen, sofern systemweit
- ECO-ARC-0004 — Verhältnis Ecosystem, KG, SSF, NOXIA, KUE, OTA
