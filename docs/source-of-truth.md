# Source of Truth

Status: draft  
Repository: `kueper-ecosystem`

## 1. Zweck

Dieses Dokument definiert, welches Repository für welchen Gegenstand die kanonische Quelle ist.

Source of Truth bedeutet:

> Wenn es widersprüchliche Aussagen in mehreren Repositories gibt, gilt die Aussage des zuständigen Repositories.

## 2. Grundregel

Jedes Repository ist nur für seinen eigenen Zuständigkeitsbereich Source of Truth.

Kein Repository darf fremde Domänen stillschweigend kanonisieren.

## 3. Zuständigkeiten

| Gegenstand | Source of Truth |
|---|---|
| Systemweite Architektur und Governance | `kueper-ecosystem` |
| Repository-Zuständigkeiten | `kueper-ecosystem` |
| Cross-Repository-Workflow | `kueper-ecosystem` |
| Systemweite Publikations- und KI-Transparenzpolicy | `kueper-ecosystem` (`config/publication-transparency.json`) |
| Gemeinsame ID- und Metadatenregeln | `kueper-ecosystem`, sofern systemweit; sonst jeweiliges Fachrepo |
| Arbeitsartefakte, Entwürfe, Reviews, LLM-Übergaben und Bild-/Binärdaten in Google Drive (Exchange/Workshop) | **kein Source of Truth**; nach bewusster Übernahme das zuständige Repository (`decisions/ECO-ARC-0039-2026-DE.md`) |
| Entitäten und Relationen | `kueper-knowledge-graph` |
| Knowledge Domains | `kueper-knowledge-graph` |
| KXF-Exporte und Mappings | `kueper-knowledge-graph` |
| KUE-Archivdokumente | `kueper.com` |
| Werkneutrale wissenschaftliche Grundlagenpublikation | `kueper.com` oder später eigenes Knowledge-Base-Repo, falls beschlossen |
| Lernmodule, Lernpfade, Übungen | `solarsciencefoundation` |
| Lernfortschritt und SSF-API | `solarsciencefoundation` |
| NOXIA-Spielmechaniken | `noxiagame` |
| NOXIA-Unlocks und Gameplay-Anwendung | `noxiagame` |
| Autorenwebsite und öffentliche Werkdarstellung | `thomas-kueper.de` |
| Fiktionale Archiv- und Werkbezüge | `overtime-archive.org` |
| Produktportfolio, Produktanforderungen, Produktreife und Produkt-IDs `PROD-NNNN` | `kueper-products` (ECO-ARC-0035, ECO-ARC-0040); Engineering↔Products-Grenze: `docs/architecture/KUEPER_PRODUCTS_ROUTING.md` |
| Forschungsportfolio, Forschungsinventar, Review- und Freigabevorbereitung (Koordination, keine fachliche Wahrheit) | `kueper-research` (ECO-ARC-0041); Inhalte bleiben in KG, KUE und den Fachrepos |
| Forschungsquellen, Modelle und Experimente der Resonanzlinguistik | `resonanz-linguistik` (ECO-ARC-0042); Symbolbedeutungen bei OMNI |
| Forschungsquellen, Grammatik, Modelle und Experimente der Chronoglyphik | `chronoglyphik` (ECO-ARC-0042); Symbolbedeutungen bei OMNI, Vokabular-Freigabe über KG |
| Systemweite Agenten- und Entwicklungssicherheit (KUEPER-SEC-0001: Gates, IOC-Quelle, Prüfumfang, Coverage-Ledger) | `kueper-ecosystem` (`docs/security/KUEPER-SEC-0001.md`, Tracking Issue #174); Status vorgeschlagen, bis Thomas den PR freigibt |

## 4. Referenzieren ist erlaubt

Ein Repository darf Informationen aus anderen Repositories verwenden oder referenzieren.

Beispiele:

- SSF darf auf KG-IDs referenzieren.
- NOXIA darf SSF-Fortschritt konsumieren.
- OTA darf auf KUE-Dokumente verweisen.
- `kueper.com` darf auf systemweite Governance-Regeln verweisen.

Das referenzierende Repository wird dadurch aber nicht Source of Truth für die referenzierte Information.

## 5. Keine verdeckte Kanonisierung

Eine Aussage wird nicht dadurch kanonisch, dass sie in einem abhängigen Repository verwendet wird.

Beispiel:

Wenn NOXIA einen Unlock `UNL:NOX:orbital-navigation` verwendet, definiert NOXIA den Unlock selbst, aber nicht die fachliche Physik, auf die er sich stützt.

Ebenso wenig wird ein Artefakt dadurch kanonisch, dass es in Google Drive liegt, verlinkt oder in einem Chat bzw. einer Agentenübergabe verwendet wird. Drive ist Arbeits- und Austauschfläche (Exchange/Workshop); kanonisch wird ein Artefakt erst durch bewusste Übernahme in das zuständige Repository. Details: [`ECO-ARC-0039-2026-DE`](../decisions/ECO-ARC-0039-2026-DE.md) und [`docs/drive-exchange-standard.md`](drive-exchange-standard.md).

## 6. Konfliktregel

Bei Konflikten gilt folgende Reihenfolge:

1. Zuständiges Source-of-Truth-Repository
2. Systemweite Governance-Regel aus `kueper-ecosystem`
3. explizit akzeptierte Architekturentscheidung
4. lokale Implementierung
5. Chat- oder Arbeitsnotiz

Arbeitsnotizen, Chat-Aussagen und Entwürfe sind nicht automatisch kanonisch.

## 7. Änderung fremder Zuständigkeiten

Wenn eine Änderung ein anderes Repository betrifft:

1. Änderung nicht direkt im aktuellen Repository umsetzen.
2. Ziel-Repository bestimmen.
3. Markdown-Anforderung unter `external-tasks/open/` im Ziel-Repository anlegen.
4. Ziel-Repository entscheidet über Annahme, Umsetzung, Ablehnung oder Anpassung.
5. Nach Bearbeitung wird die Anforderung nach `done/` oder `rejected/` verschoben.

## 8. Offene Frage: kanonische Wissensbasis

Noch zu entscheiden:

Soll ein eigenes Repository für fachliche Grundlageninhalte entstehen, z. B. `kueper-knowledge-base`?

Mögliche Rolle:

- kanonische Erklärtexte zu Mathematik, Physik, Chemie, Biologie, Informatik usw.
- unabhängig von SSF-Didaktik,
- unabhängig von kueper.com-Publikation,
- referenzierbar durch KG, SSF, NOXIA und KUE.

Bis zur Entscheidung bleiben fachliche Grundlagen dort, wo sie ausdrücklich angelegt werden, ohne automatische systemweite Kanonisierung.

## Revisionen

- 02.12.2026: Zeile `kueper-products` ergänzt (EXT-ENG-ECO-20261002-kueper-products-bootstrap, Thomas-Entscheidung 02.12.2026).
- 09.12.2026: Zeile `kueper-research` ergänzt (EXT-KUE-ECO-20261209-001, ECO-ARC-0041).
- 09.12.2026: Zeilen `resonanz-linguistik` und `chronoglyphik` ergänzt (EXT-OMNI-ECO-20261208-001, ECO-ARC-0042).
- 17.12.2026: Zeile Agenten- und Entwicklungssicherheit ergänzt (KUEPER-SEC-0001, Issue #174, PR #175; Thomas-Entscheidung 17.12.2026).
