# Integration Closure — Beobachtung / Kandidatenprinzip

**Stand:** 7. Oktober 2026  
**Status:** Beobachtung / Kandidatenprinzip — noch nicht kanonisiert  
**Führende Fassung:** `kueper-ecosystem/docs/architecture/INTEGRATION_CLOSURE_CANDIDATE.md` (seit 15.12.2026)

## Beobachtung

Mehrere aktuelle Technologiepfade deuten auf denselben Engpass: Eine isolierte Fähigkeit oder ein funktionierender Teilmechanismus genügt nicht für ein praktisch funktionsfähiges System. Entscheidend wird die gemeinsame Schließung der notwendigen Subsysteme, Schnittstellen, Betriebsbedingungen und organisatorisch-industriellen Fähigkeiten.

Arbeitsdefinition:

> **Integration Closure:** Ein technisches System ist praktisch geschlossen, wenn alle für seine reale Funktion notwendigen Komponenten, Schnittstellen, Ressourcen, Kontrollschleifen und Betriebsbedingungen gemeinsam innerhalb ihrer zulässigen Bereiche funktionieren.

Dies ist zunächst eine Beobachtung, keine neue Naturregel und kein bereits bestätigtes KUEPER-Prinzip.

## Auslösende Konvergenz

Beobachtet am 7. Oktober 2026 in mehreren voneinander verschiedenen Entwicklungspfaden:

- Physical AI / Robotik: Modell- und Bewegungsfähigkeit müssen mit Sensorik, Planung, Sicherheit, Fertigung, Wartung und realen Arbeitsabläufen zusammenwirken.
- Langlaufende KI-Agenten: Modellfähigkeit allein genügt nicht; Kontextverwaltung, Gedächtnisverdichtung, Tool-Nutzung, Zustandsführung und Fehlerkontrolle werden Teil des Systems.
- Fusionsindustrialisierung: Plasmaphysik muss mit Magneten, Materialien, Fertigung, Zulieferkette, Genehmigung und Kraftwerksintegration geschlossen werden.
- Deutscher Deep-Tech-Transfer: Forschung und Fachwissen erzeugen erst dann Produkte, wenn Produktisierung, Finanzierung, Fertigung, Vertrieb und Skalierung anschließen.

## Abgrenzung

Integration Closure ist nicht identisch mit:
- **Systemintegration:** beschreibt die Tätigkeit; Integration Closure bezeichnet den erreichten bzw. prüfbaren Systemzustand.
- **Ramp-up Capability:** betrifft insbesondere reproduzierbare Skalierung/Fertigung; sie kann eine notwendige Bedingung der Integration Closure sein.
- **Technology Readiness Level:** Reifegrade können hoch sein, obwohl kritische Schnittstellen im Gesamtsystem noch nicht geschlossen sind.
- **Reliability:** ein integriertes System kann geschlossen, aber noch unzuverlässig sein.
- **Systems Engineering:** methodischer Rahmen; Integration Closure wäre darin eine konkrete Prüfperspektive.

## Vorläufiges Prüfschema

Für ein Zielsystem S:

1. Welche Fähigkeiten müssen gleichzeitig vorhanden sein?
2. Welche Schnittstellen verbinden sie?
3. Welche Ressourcen und Betriebsbedingungen sind notwendig?
4. Welche einzelne offene Abhängigkeit verhindert reale Funktion?
5. Ist die Funktion nur demonstriert oder über relevante Betriebsdauer geschlossen?
6. Bleibt die Closure bei Störungen, Skalierung und realer Umgebung bestehen?
7. Welche Abhängigkeiten liegen außerhalb des technischen Systems (Lieferkette, Regulierung, Personal, Infrastruktur)?

Schematisch:

```
capabilities + interfaces + resources + controls + operating conditions
                         ↓
                integration closure
                         ↓
              deployable system function
```

## Verhältnis zu bestehenden Kandidaten

- Integrity of Observation: Sind die Zustände und Ergebnisse vertrauenswürdig beobachtbar?
- Timescale Engineering: Ändert die Wahl der Zeitskala den erreichbaren Betriebsbereich?
- Trajectory Engineering: Ändert der Weg durch den Zustandsraum das Ergebnis?
- Disturbance Reappropriation: Kann eine Störung kontrolliert zur Funktion werden?
- Integration Closure: Sind alle notwendigen Teile gemeinsam zu einem real funktionsfähigen System geschlossen?

## Evidenzregel

Das Konzept wird erst kanonisiert, wenn es über mehrere unabhängige Domänen hinweg zusätzlichen Erklärungs- oder Designwert gegenüber bestehender Systems-Engineering-Terminologie zeigt.

Bis dahin sollen neue Forschungs- und Produktfälle mit dem Tag **integration-closure-candidate** markiert werden, wenn ein Integrationsengpass zentral für den Übergang von Fähigkeit zu realem System ist.

## Zuständigkeit und Herkunft

Thomas hat am 11.12.2026 entschieden, dass `kueper-ecosystem` dieses Dokument führt (EXT-KRES-ECO-20261211-005 zu EXT-KRES-ECO-20261209-002). Bis dahin lag derselbe Text byte-gleich (Git-Blob `031ed18f`, 4119 Byte) in vier Repos:

- `kueper-knowledge-graph/docs/integration-closure-candidate.md`
- `noxiagame/docs/cross-cutting/integration-closure-candidate.md`
- `kueper-engineering/docs/integration-closure-candidate.md`
- `kueper-products/docs/integration-closure-candidate.md`

Der Text oben ist unverändert übernommen; ergänzt sind nur die Zeile „Führende Fassung“ und dieser Abschnitt. Die vier Repos ersetzen ihre Kopien über eigene External Tasks durch einen Verweis auf diese Datei, gegebenenfalls mit ihrer jeweiligen Teilaufgabe (Anwendung des Prüfschemas, Tag `integration-closure-candidate`). Änderungen am Kandidatenprinzip selbst erfolgen nur hier; eine Kanonisierung bleibt an die Evidenzregel oben gebunden.
