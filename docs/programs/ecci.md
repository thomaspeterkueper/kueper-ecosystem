# ECCI – Emergent Cognition and Collective Intelligence – Programmregistrierung

Status: registriert (2026-12-17)  
Repository: `kueper-ecosystem`  
Programmkennung: `ecci` (wie bei allen registrierten Programmen der Dateiname dieser Registrierung; Verweis: `kueper-ecosystem/docs/programs/ecci.md`)  
Registrierung: [`EXT-KRES-ECO-20261211-004`](../../external-tasks/done/EXT-KRES-ECO-20261211-004.md)  
Grundlage: `kueper-research/research/inventory/ECCI-program-proposal.md` v0.2 (KRES `main` `1e70065`); KRES `docs/DECISIONS.md` D-009, D-013 ff.  
Betroffene Codes: `ECO`, `KRES`, `NOXIA`, `KG`, `SSF`; bei Bedarf `RESLING`, `CHG`

## 1. Zweck

ECCI bündelt Grundlagenfragen, Hypothesen, experimentelle Verfahren
(Präregistrierung) und Auswertung zu individueller und kollektiver Kognition
künstlicher Systeme: Arbeitsraum, Gedächtnis und Wiederholung,
Bedeutungsbildung, verteilte Information, kollektives Gedächtnis sowie die
Treue sprachlicher Selbstauskünfte (Schwerpunkt F6).

Thomas hat am 11.12.2026 entschieden, ECCI als eigenständige
Forschungsinstanz zu führen. Diese Registrierung schließt die seit der
KRES-Portfolio-Baseline C04 dokumentierte Programmlücke für
Kognitionsforschung; keines der übrigen registrierten Programme deckt sie ab.

## 2. Geltungsbereich und Abgrenzung

| Baustein | Bedeutung im Programm |
|---|---|
| Forschungsfragen | Arbeitsraum, Gedächtnis/Wiederholung, Bedeutungsbildung, verteilte Information (F4), kollektives Gedächtnis, Treue von Selbstauskünften (F6) |
| Verfahren | Präregistrierung, Endpunkte, Kontrollen und Auswertung vor jeder Umsetzung |
| Beobachtungsumgebung | persistente Welt in NOXIA (NPCs, Schwärme, Gesellschaften) als mögliche experimentelle Umgebung |
| Evidenz | Quellen, Claim-Klassen und Relationen im KG |

Abgrenzung:

- Keine Bewusstseinsschlüsse aus Simulation; simuliertes Verhalten bleibt
  getrennt von Aussagen über Bewusstsein.
- Keine Optimierung von Verbergen gegenüber Aufsicht – weder als Ziel noch
  als Nebenprodukt eines Experiments.
- Keine Parallelimplementierung derselben Forschungsfrage: NOXIA implementiert
  und beobachtet, ECCI führt Fragen, Präregistrierung und Auswertung.

## 3. Zuständigkeiten

| Domäne | Zuständigkeit | Beitrag |
|---|---|---|
| `kueper-ecosystem` (`ECO`) | Systemweite Governance | Programmregistrierung, Zuständigkeitsverteilung, Querverweise |
| `kueper-research` (`KRES`) | Forschungskoordination | Fragen, Hypothesen, Präregistrierung, Auswertung, Programmdokument |
| `noxiagame` (`NOXIA`) | Implementierung und Beobachtung | NPCs, Schwärme, Gesellschaften in der persistenten Welt; Rohdaten und Code |
| `kueper-knowledge-graph` (`KG`) | Quellen, Evidenz, Relationen | Candidates, Claim-Klassen, Verknüpfungen; Entität für ECCI erst nach dieser Registrierung |
| `solarsciencefoundation` (`SSF`) | Vermittlung | Lerninhalte erst nach Freigabe „SSF Education“ |
| `resonanz-linguistik` (`RESLING`) / `chronoglyphik` (`CHG`) | Sprach- und Signalinterpretation | nur bei Bedarf, über External Tasks |

Jede Domäne liegt in genau einem Repository; Änderungen anderswo laufen als
External Tasks.

## 4. Freigaben

Die Registrierung ist **keine Freigabe**. Nach
`kueper-research/docs/RELEASE-POLICY.md` gilt:

- Ein von ECCI entworfenes Experiment in NOXIA braucht eine eigene, versions-
  und zweckgebundene Owner-Freigabe („kontrollierte Experimente“).
- Inhalte in der Spielwelt brauchen die Freigabe „NOXIA Research“ bzw.
  „NOXIA Inspiration“, Vermittlung die Freigabe „SSF Education“.
- Ein als External Task zugestellter Request ist nie eine Forschungs- oder
  Transferfreigabe.

## 5. Stand der Folgearbeiten

| Code | External Task | Stand (17.12.2026) |
|---|---|---|
| `NOXIA` | `noxiagame/external-tasks/open/EXT-KRES-NOXIA-20261211-001.md` | offen (zugestellt mit noxiagame #1485) |
| `KG` | `kueper-knowledge-graph/external-tasks/open/EXT-KRES-KG-20261211-003.md` | offen; Punkt 3 (Entität für ECCI) kann sich jetzt auf diese Registrierung stützen |

## 6. Querverweise

| Bezug | Referenz | Verhältnis |
|---|---|---|
| NOXIA SWARM-001 | noxiagame #1465, #1467, #1470, #1466 | verteilte Information und Robustheit (F4); ECCI führt dafür kein eigenes Protokoll |
| NOXIA NPC-Kognition | noxiagame #1458, #1461/#1462 | Treue von Selbstauskünften (F6); vor neuen Modulen ECCI-Fassung einbeziehen |
| NOXIA ANT-001–030D, MCR-001–005, Dione E-001 | noxiagame | vorhandene Stränge, auf die ECCI-Fragen verweisen können |
| Robotik / MiniNode | [`robotics-mininode.md`](robotics-mininode.md) | Schwarmkoordination; Abgrenzung (Schwarmrobotik vs. Schwarmkognition) bei Bedarf über KRES klären |

## 7. Regeln

- Keine neue Source of Truth. Die Zuständigkeiten aus
  [`docs/source-of-truth.md`](../source-of-truth.md) bleiben unverändert.
- „ECCI“ war bis zur Registrierung Arbeitsbezeichnung; ab jetzt verweisen
  ECCI-Dokumente, Requests und KG-Einträge auf die Programmkennung `ecci`.
- KRES vergibt keine IDs und führt keine Kopien (`contracts/KRES.md`).
