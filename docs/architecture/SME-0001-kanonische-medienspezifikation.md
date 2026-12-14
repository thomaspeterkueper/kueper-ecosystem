# SME-0001 — Kanonische Medienspezifikation

Status: proposed  
Version: 0.1.0 (Review-Entwurf, kein stabiler Wire-Contract)  
Datum: 2026-12-14  
Scope: systemweit  
Owner: `kueper-ecosystem` (interner Architekturvertrag)  
Betroffene Repositories: `noxiagame`, `kueper-knowledge-graph`, `overtime-archive.org`, weitere Projekt-Consumer

## 1. Zweck, Geltungsbereich und Nicht-Ziele

SME ist eine **Vertrags- und Projektionsschicht über bestehenden Systemen**, keine eigene Engine. Ein versionierter, deklarativer Datensatz beschreibt ein Objekt oder einen Entwurf so, dass unterschiedliche Ausgaben aus derselben Semantik abgeleitet werden können. Anwendungsfälle: NOXIA-Artefakte und Gebäude, ChronoMaps-Rekonstruktionen, SSF-Diagramme, projektübergreifende Medien. Eingaben dürfen manuell, prozedural oder aus Simulation stammen; KI ist optional und keine Vertrauensinstanz.

MUSS/MUSS NICHT im Sinne von verpflichtenden Vertragsregeln (Verbote werden als DARF NICHT formuliert); SOLL bezeichnet eine begründbar abweichbare Regel.

Nicht-Ziele: neue Identitätsregistratur, Bestandsführung, Physik-/Zeit-/NPC-Engine, Weltrenderer, Materialdatenbank, Genealogiedienst oder neue Audio-/Sensorpipeline. Kein allgemeines Szenengraph-, Rezept-, Animations- oder 3D-Format in 0.1.0. Keine Implementierung, Migration, Infrastruktur, KI-Anbieterbindung oder Qwen-Abhängigkeit. Die hier normativ vorgeschlagenen Grenzen sind erst nach Review verbindlich; SME-0002 stabilisiert das Wire-Schema gesondert.

## 2. Autorität und Identität

| Autorität | Eigentum / Verantwortung | Nicht im Eigentum |
|---|---|---|
| KG (`kueper-knowledge-graph`) | gemeinsame Typidentitäten, Entitäten, Relationen und Mappings | lokale Instanzzustände, Dossiers, Medien-Caches |
| Projekt (z. B. NOXIA) | lokale Entwürfe, Instanzen, Eigentum, Lager, Materialverbrauch, Zustand, Herstellung, Zeit, Verhalten, subjektive Wahrnehmung und NPC-Entscheidungen | globale KG-Identitäten; fremde Fachwahrheit |
| OTA | kanonische fiktionale technische Dossiers und deren fachlicher Inhalt | NOXIA-Gameplay-Zustand |
| SME/Ecosystem | Vertragsversion, Referenzrollen, Medienrevision, deklarative Projektion und deren Regeln | Domänenwahrheit und globale ID-Vergabe |

Jede Referenz MUSS Autorität, deren Namespace, Rolle und unveränderte ID tragen. `revision` bezeichnet die Revision des referenzierten Datensatzes, nicht die SME-Version. Identität ist das Tupel (authority, namespace, role, id); Revision ist kein Bestandteil der logischen Identität. Der Namespace ist der bereits zuständige Namensraum, keine neue Registratur. Projektinterne Typcodes haben Rolle local-type; gemeinsam registrierte Typen type (KG). Keine automatische Hochstufung lokaler Typcodes zu KG-Entitäten. Ist ein Typ noch nicht registriert, darf semantics.type fehlen oder auf einen tatsächlich existierenden lokalen Typ verweisen; keine erfundene KG-ID.

Entwurf (design) und physische Instanz (instance) haben unterschiedliche Referenzen. Eine Projekt-Instanz referenziert ihre autoritative Instanz-ID, z. B. UUID in Equipment/Inventar/World-Object, nicht den Entwurf oder ein Medien-Hash. Eine Medienrevision ändert diese ID nicht. Eigentümer-/Host-/Quellbezüge und Bestandsmengen bleiben im jeweiligen Fachsystem; SME darf keine neue Menge erzeugen. Existiert kein autoritativer Entwurfs-/Instanzschlüssel, ist das ein Integrationsgate, keine Lizenz für eine SME-ID.

Diese Spec ist der interne systemweite Architekturvertrag gemäß [Repository Roles](../repository-roles.md) und [Source of Truth](../source-of-truth.md). Eine spätere Veröffentlichung als KUE-Dokument folgt [ECO-ARC-0007](../../decisions/ECO-ARC-0007-2026-DE.md) (KUE-Dokumentkörper/KG-Dokumentidentität); hier wird keine DOC-ID vergeben und keine bestehende Zuständigkeit geändert. OTA-Bindings folgen dem [OTA Technical Object Pipeline](OTA_TECH_OBJECT_PIPELINE.md).

## 3. Objektbeschreibung: JSON-Vertragskern

UTF-8-JSON, JSON Schema Draft 2020-12, geschlossenes Kernschema. Die nachfolgenden Felder sind verbindlicher Vorschlag für das Profil 0.1.0, kein implementiertes Schema-Register. Nur der strukturierte Kern ist spezifiziert; fachliche Semantik wird zusätzlich validiert. Abwesenheit bedeutet nicht bekannt/nicht anwendbar, nie automatisch Null, intakt, stationär oder wahr. Kein implizites Nachladen.

| Feld | Pflicht | Bedeutung |
|---|---|---|
| schemaVersion, mediaRevision, context | ja | Formatversion, Revision dieser Medienbeschreibung, Projekt- oder isolierter Fixture-Kontext |
| kind, identity, semantics | ja | design/instance, autoritative Referenz, Label und optional Typreferenz |
| designRef | optional, für hergestellte Instanz mit bekanntem Entwurf erforderlich | Entwurfsreferenz mit exakter Revision |
| geometry | optional | einfache Box in Metern oder versionierte Fachgeometrie-Referenz; kein generiertes SVG/HTML als Datenfeld |
| materialRefs | optional | bestehende Materialtypen/Datensätze; keine physikalischen Fakten ohne Quelle |
| stateRef | bei instance Pflicht, bei design verboten | exakter autoritativer Snapshot/Revision, keine eigene Zustandsvariable |
| time | ja | Clock-Referenz, Einheit tick oder Sekunden, Wert; bei Tick ganzzahlig |
| behaviorRefs | optional | Referenzen auf zugelassene Fachlogik/Rezept; keine Skripte oder frei auswertbare Ausdrücke |
| acoustics | optional | deklarative Eingabe für bestehende Akustik; Ereignisse nur für Instanzen |
| provenance | ja | Evidenz je JSON Pointer, Herkunft, Ableitung; optional Erbauer und Receipt |
| seed | optional | nichtnegativer 31-Bit-Seed; erforderlich, wenn die Projektion/Generierung Zufall verwendet |

### 3.1 Strukturelles Schema (eingebettet, kein neuer Dienst)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["schemaVersion","mediaRevision","context","kind","identity","semantics","time","provenance"],
  "properties": {
    "schemaVersion": {"const":"0.1.0"},
    "mediaRevision": {"type":"string","pattern":"^[0-9]+\\.[0-9]+\\.[0-9]+$"},
    "context": {"enum":["project","fixture"]},
    "kind": {"enum":["design","instance"]},
    "identity": {"$ref":"#/$defs/ref"},
    "semantics": {"type":"object","additionalProperties":false,"required":["label"],"properties":{"label":{"type":"string","minLength":1,"maxLength":160},"type":{"$ref":"#/$defs/ref"}}},
    "designRef": {"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"design"}}}]},
    "geometry": {"$ref":"#/$defs/geometry"},
    "materialRefs": {"type":"array","minItems":1,"maxItems":16,"items":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"material"}}}]}},
    "stateRef": {"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"state"}}}]},
    "time": {"$ref":"#/$defs/time"},
    "behaviorRefs": {"type":"array","minItems":1,"maxItems":16,"items":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"behavior"}}}]}},
    "acoustics": {"$ref":"#/$defs/acoustics"},
    "provenance": {"type":"object","additionalProperties":false,"required":["evidence","lineage"],"properties":{"creator":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"actor"}}}]},"evidence":{"type":"array","minItems":1,"maxItems":32,"items":{"$ref":"#/$defs/evidence"}},"lineage":{"type":"array","minItems":0,"maxItems":32,"items":{"$ref":"#/$defs/edge"}},"receipt":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"receipt"}}}]}}},
    "seed": {"type":"integer","minimum":0,"maximum":2147483647}
  },
  "allOf": [
    {"if":{"properties":{"kind":{"const":"design"}}},"then":{"properties":{"identity":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"design"}}}]},"acoustics":{"not":{"required":["events"]}},"provenance":{"not":{"required":["receipt"]}}},"not":{"anyOf":[{"required":["stateRef"]},{"required":["designRef"]}]}},"else":{"properties":{"identity":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"instance"}}}]}},"required":["stateRef"]}},
    {"if":{"properties":{"time":{"properties":{"unit":{"const":"tick"}}}}},"then":{"properties":{"time":{"properties":{"value":{"type":"integer","maximum":9007199254740991}}}}}}
  ],
  "$defs": {
    "ref": {"type":"object","additionalProperties":false,"required":["authority","namespace","role","id"],"properties":{"authority":{"type":"string","minLength":1,"maxLength":512},"namespace":{"type":"string","minLength":1,"maxLength":512},"role":{"enum":["type","local-type","design","instance","material","state","clock","frame","zone","behavior","actor","event","receipt","source","relation"]},"id":{"type":"string","minLength":1,"maxLength":512},"revision":{"type":"string","minLength":1,"maxLength":512}}},
    "time": {"type":"object","additionalProperties":false,"required":["clock","unit","value"],"properties":{"clock":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"clock"}}}]},"unit":{"enum":["tick","s"]},"value":{"type":"number","minimum":0}}},
    "geometry": {"oneOf":[{"type":"object","additionalProperties":false,"required":["kind","sizeM"],"properties":{"kind":{"const":"box"},"sizeM":{"type":"object","additionalProperties":false,"required":["xM","yM","zM"],"properties":{"xM":{"type":"number","exclusiveMinimum":0},"yM":{"type":"number","exclusiveMinimum":0},"zM":{"type":"number","exclusiveMinimum":0}}}}},{"type":"object","additionalProperties":false,"required":["kind","source"],"properties":{"kind":{"const":"reference"},"source":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"source"}}}]}}}]},
    "evidence": {"type":"object","additionalProperties":false,"required":["path","status","sources"],"properties":{"path":{"type":"string","pattern":"^(/.*)?$","maxLength":512},"status":{"enum":["R","S","F","T"]},"sources":{"type":"array","minItems":1,"maxItems":16,"items":{"$ref":"#/$defs/ref"}},"note":{"type":"string","maxLength":512}}},
    "edge": {"type":"object","additionalProperties":false,"required":["kind","target","source"],"properties":{"kind":{"enum":["realizes","derivedFrom","variantOf"]},"target":{"$ref":"#/$defs/ref"},"source":{"$ref":"#/$defs/ref"}}},
    "acoustics": {"type":"object","additionalProperties":false,"required":["profile","resonanceHz","decaySeconds","excitation"],"properties":{"profile":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"source"}}}]},"resonanceHz":{"type":"number","exclusiveMinimum":0},"decaySeconds":{"type":"number","exclusiveMinimum":0},"excitation":{"enum":["impact"]},"events":{"type":"array","minItems":0,"maxItems":16,"items":{"type":"object","additionalProperties":false,"required":["event","frame","zone","clock","positionM","medium","startSeconds","durationSeconds","level","rangeM","referenceM","distanceModel","sources"],"properties":{"event":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"event"}}}]},"frame":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"frame"}}}]},"zone":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"zone"}}}]},"clock":{"allOf":[{"$ref":"#/$defs/ref"},{"properties":{"role":{"const":"clock"}}}]},"positionM":{"type":"object","additionalProperties":false,"required":["xM","yM","zM"],"properties":{"xM":{"type":"number"},"yM":{"type":"number"},"zM":{"type":"number"}}},"medium":{"enum":["air","vacuum"]},"startSeconds":{"type":"number","minimum":0},"durationSeconds":{"type":"number","exclusiveMinimum":0},"level":{"type":"number","minimum":0,"maximum":1},"rangeM":{"type":"number","exclusiveMinimum":0},"referenceM":{"type":"number","exclusiveMinimum":0},"distanceModel":{"enum":["quadratic","inverse"]},"sources":{"type":"array","minItems":1,"maxItems":16,"items":{"$ref":"#/$defs/ref"}}}}}}}
  }
}
```

### 3.2 Semantische Annahmebedingungen (zusätzlich zum Schema)

- Referenzen sind opaque, keine URLs zur Ausführung. Autorität/Namespace/Rolle müssen zum auflösenden, lokal konfigurierten Adapter passen. type nur KG, local-type nur zuständiges Projekt; Entwurf, Instanz, State, Receipt und Events nur aus ihrem jeweils berechtigten System. Berechtigungen prüfen; Labels niemals zur Identitätsauflösung nutzen. Fixture-Referenzen bleiben im Fixture-Kontext, können keine produktiven Commands oder KG-Einträge auslösen.
- Versionen von Geometrie, Material, Zustand, Regeln, Clock, Entwurf und Quellen müssen für reproduzierbare Projektionen feststehen (revision oder ein nachweislich unveränderlicher, vom Owner bereitgestellter Inhaltsschlüssel). StateRef und designRef einer hergestellten Instanz müssen exakt gepinnt sein. Widerspruch, unauflösbarer Pflichtbezug oder fehlende Berechtigung: ablehnen; fehlender optionaler Bezug: keine abhängige Projektion.
- Geometrie im jeweiligen lokalen Frame; Boxgröße strikt positiv in Metern. World-/Interior-Transformationen gehören dem Projekt. Ticks sind nur im zugehörigen Clock-Kontext vergleichbar; Umrechnung in Sekunden muss ein versionierter Projektadapter liefern. Nicht aus Framezeit oder Kalenderzeit erschließen.
- provenance.evidence.path ist ein gültiger RFC-6901-JSON-Pointer innerhalb des Datensatzes; leer bedeutet Gesamtdatensatz. Quellen müssen nachvollziehbar sein, Aussagen ohne Evidenz dürfen nicht als belegt erscheinen. Spezifische Evidenz präzisiert die allgemeine, widersprüchliche Claims bleiben getrennt. R = belegt, S = erschlossen/vermutet, F = gesetzt, T = erzählt (analog ChronoMaps; nicht gleichbedeutend mit Messkonfidenz, Autorisierung oder Herstellungsstatus). Historische Aussagen, Modellsetzungen, Fiktion und technische Prüfung bleiben getrennt. R wird nicht durch LLM, Salienz oder Renderrealismus vergeben.
- lineage-Kanten sind belegte Referenzen: realizes (Instanz → gepinnter Entwurf, mit bestätigtem Herstellungsreceipt für tatsächlich hergestellte Objekte), derivedFrom und variantOf (passende Typ-/Entwurfsrolle; gerichtete Herkunft ohne Selbstbezug oder Ableitungszyklen). source ist Beleg, keine automatische KG-Schreiboperation. Kanonische projektübergreifende Relationen werden ausschließlich im KG nach dessen Governance geführt. Keine Ableitung allein aus Ähnlichkeit. Fehlversuche bleiben Entwürfe/Projektbelege, keine physische Instanz.
- Eine tatsächliche Herstellung MUSS vom Projekt mit gültiger Material-/Werkzeug-/Skill-Prüfung, atomarer Bestandsbuchung und idempotentem Receipt bestätigt werden. SME validiert Format und Referenzen, autorisiert aber keinen Bau. Provenienz einer Instanz muss einen realen Owner-Beleg haben; Fixture-Receipts sind ausdrücklich hypothetisch.

## 4. Drei getrennte Ebenen

| Ebene | Autorität | Grenze |
|---|---|---|
| Physisch / simuliert | Projekt: Instanz, Produktion, Zustand, Ereignis, physikalische Projektion | Nicht aus SVG, Ton oder Beobachtungen rückschreiben |
| Subjektiv wahrgenommen | Projekt: SensoryReception → Observation → Wissen/Hypothese | Nur lokale Empfangsdaten und Unsicherheit; keine implizite Kenntnis von Erbauer, Rezept oder Weltzustand |
| Dargestellt | SME-Adapter auf Client/Export | Bild/Audio sind abgeleitete Ansichten; Mute, LOD und Gerätebudget dürfen physische Simulation/NPC-Wahrnehmung nicht ändern |

Entwurfsdaten sind Vorschläge, keine vierte physische Welt. Provenienz ist nachvollziehbare Herkunft einer Aussage, nicht automatisch deren Wahrheit. NPC-spezifische Erinnerungen gehören nicht in einen globalen Artefaktstammbaum.

## 5. Projektionsverträge

Alle Adapter konsumieren validierte, unveränderlich aufgelöste Eingaben und liefern Darstellung oder eine typisierte Nichtverfügbarkeit. Kein Schreibrecht auf Domänenzustand; keine Ausführung von Behavior-Refs durch den Renderer. Projekt stellt einen berechtigten Snapshot bereit; Adapter dürfen keine Datenbank/Netzabfragen pro Frame, Klangquelle oder NPC auslösen.

| Adapter | Vertrag |
|---|---|
| SVG/Icon/Export (0003) | Box/Fachgeometrie → sichere, deterministisch serialisierte SVG-Teilmenge; bestehende BuildingSVG/HospitalityItemIcon-Muster nutzen. Export darf keine Instanzidentität neu definieren. |
| Pixi (NOXIA) | Bestehende WorldEngine bleibt alleiniger Weltrenderer; Adapter bildet autoritative Daten auf vorhandene World-/Interior-Projektionen ab. Keine zweite Szene als Weltwahrheit. |
| Web Audio (0007/0014/0015) | Klangereignis → bestehendes SoundObject v1 → projectSoundObject/projectSoundField → SoundProjection → SpatialSoundBus/SpatialWorldMixer; feste lokale Wiedergabe nutzt Resonanzparameter. Kein zweiter Akustiksolver. |
| NPC-Sensorik (0016) | Dieselbe physikalische Klangprojektion über receiveSoundObjects und sensoryLayer, nicht gerenderte PCM-Daten. Vorhandene Kohorten-/Aufmerksamkeitsgrenzen respektieren. |

### 5.1 Akustikbindung 0.1.0

Das kleine Profil beschreibt einen impulsartigen Klang, nicht ein universelles Audiomodell. profile referenziert die feste, versionierte Klangregel; resonanceHz und decaySeconds sind Synthese-/Materialmodellparameter mit Evidenz (keine automatisch gemessenen Holzwerte). Ereignis kommt aus dem Fachsystem; keine Auslösung durch Import eines SME-Datensatzes. Für ein zugelassenes aktives Ereignis wird SoundObject v1 aus vorhandenen autoritativen Werten projiziert: id aus event (stabiler, vom Projekt abgeleiteter Source-Key), sourceRef aus identity der Instanz, sourceClass aus zugelassener Fachklassifikation, frameId/zoneId/clockRef aus Projektbindings, geometry=point, position=positionM, medium, playing=true im Ereignisfenster, level/rangeM/referenceM/distanceModel unverändert, time.kind=span von startSeconds bis startSeconds+durationSeconds (exklusives Ende), provenanceRefs aus sources. Profile und Resonanzparameter bleiben separate Eingabe der festen Synthese, nicht erfundene Felder in SoundObject. referenceM ≤ rangeM; positive endliche Dauer, endlicher Endzeitpunkt, normalisierter level 0–1 (kein dB-Wert). Ereignisse müssen eindeutig sein; mit mehreren Quellen deren IDs nicht kollidieren lassen.

Listener, Medium, Position, ggf. AcousticRoute/Motion/soundSpeedMps stammen aus autoritativer Projektumgebung und derselben Clock-/Frame-Domäne; fehlende Umrechnung, Route oder ungesicherte akustische Eingabe darf nicht durch erfundene Werte ersetzt werden. Vorhandene SoundObject-Grenzen gelten zusätzlich (128 Quellen/Routen, höchstens 64 Projektionen; Quellenbelege max. 16, gültige Ref-Codes). Vakuum: kein Luftschall; Körperschall ist nicht Teil dieses Profils. Hall, komplexe Reflexionen und Materialresonanz-Physik werden nicht behauptet. Client-Gain beeinflusst keine NPC-Rezeption.

### 5.2 Determinismus

Gleicher validierter Snapshot, gleiche gepinnte Referenzen, gleiche Clock-Samples, gleicher Seed (falls verwendet), gleiche Schema-/Medien-/Adapter-/Ressourcenversionen und gleiche explizite Ausgabeparameter ⇒ gleiche logische Ausgabe. Kein Wandzeit-/Netz-/ungebundener Zufallsinput. Für JSON-Hashes ggf. kanonische Serialisierung gemäß RFC 8785, ohne Hash als Objekt-ID. SVG-Serialisierung deterministisch; Pixel- oder PCM-Bitgleichheit über unterschiedliche Browser/GPU/Audiohardware wird nicht garantiert. Rendercache ist abgeleitet, darf verworfen werden.

## 6. Sicherheits- und Kostenregeln

1. Vor Annahme strikt parsen (keine doppelten Keys, NaN, Infinity, gefährlichen Prototype-Keys), endliche Zahlen und Ressourcenlimits prüfen. Closed schema + Whitelist für Rollen, Adapter, Geometrie, Profile, Einheiten, Referenzresolver und fachliche Werte. Keine freien Zusatzfelder in diesem Profil. Unbekannte Typen/Versionen fail closed.
2. Keine ausführbaren JS-/HTML-/CSS-Fragmente, Eventhandler, dynamischen Imports, eval, eingebetteten Decoder, Fremdressourcen, Netzwerkaufrufe oder frei auswertbaren Formeln. Textlabels escaped darstellen. Referenzauflösung nur über vertrauenswürdige, projektseitig vorbereitete lokale Daten, nie beliebige URL-Auflösung; JSON-Schema-Metaschema lokal verfügbar, keine Remote-`$ref`-Auflösung.
3. SVG ausschließlich aus zugelassenen Elementen/Attributen erzeugen; keine script/foreignObject/on*/href auf externe oder eingebettete Ressourcen, keine externen Fonts oder CSS-URL. Feste Decoder/Synthese im Client, keine ungeprüften generierten Medien ausführen.
4. Vor Parsing und Projektion begrenzte Bytezahl, Tiefe, Knotenzahl, numerische Beträge, Ausgabepixel, Dauer/Stimmen/CPU/Speicher und Referenzauflösung erzwingen. Exakte Grenzen je Adapter sind Gate vor dessen Implementierung (keine Freigabe beliebiger Werte); zusätzlich vorhandene NOXIA-Limits respektieren.
5. Provenienz/Herkunft nicht mit Vertrauen/ACL verwechseln. Keine geheimen Daten oder vollständigen NPC-Erinnerungen in öffentlichen Exporten. Replay, fehlende Rechte und unauflösbare Pflichtreferenzen dürfen keine Mutation auslösen.
6. Lokal und bedarfsgerecht; Cache, LOD und Batch-Zeitraffer nutzen. Keine zusätzlichen Dienste, Polling- oder Tick-Loops; kein synchroner KG-Schreibzugriff pro Artefakt. Weitere Module nach 0006 erst nach messbarem Nutzen von 0001–0005 und separater Freigabe.

## 7. Versionierung und Kompatibilität

schemaVersion identifiziert die exakte Wire-Version; mediaRevision versioniert die Beschreibung derselben Identität, getrennt von Fachrevision und Adapterversion. Version 0.1.0 ist ein Vorschlag; vor 1.0 keine implizite Kompatibilitätsgarantie. Später: Major für brechende Änderungen, Minor für kompatible Erweiterungen nur mit ausgehandeltem Profil/Reader, Patch für Klarstellung ohne Semantikänderung. Closed-schema-Reader akzeptieren nur explizit unterstützte Versionen; zusätzliche Felder nicht still wegwerfen. Keine stille Migration, kein automatisches Downgrade, keine ID-Neuvergabe. Alte Records bleiben unverändert lesbar über ihren versionierten Reader oder werden als nicht unterstützt gemeldet. Eine explizite Adapterkonvertierung behält Identität, Quellrevision und Verlustbericht; verlustbehaftete Konversion ist keine neue kanonische Quelle.

## 8. Vollständiges Beispiel — hölzernes Schlaginstrument

Zwei separat gültige Datensätze im folgenden JSON-Array (Transportverpackung nur für das Beispiel, nicht neues Wire-Envelope). **Alle IDs, Receipt, Clock-/Frame-/Material-/Regelreferenzen und numerischen Klangwerte sind fiktive Fixtures**, kein tatsächlicher Datenbestand, keine KG-Registrierung, keine nachgewiesene Materialeigenschaft. Der Entwurf hat eine Material-/Verhaltensreferenz; eine hypothetische erfolgreiche Herstellung hat einen getrennten Instanzschlüssel, Snapshot, Receipt und realizes-Kante. Der autoritative Prüfbeleg würde Materialmenge, Festigkeit/Eignung, Werkzeug, Skill, atomaren Verbrauch und Idempotenz enthalten; im Beispiel wird er nur referenziert und bewusst nicht als echte Prüfung ausgegeben. Ein separates Ereignis am lokalen Sekundenclock ist eingebettet; für eine tatsächliche Projektion müssen Projekt-Clock-Mapping, Position und Medium bestätigt werden. 440 Hz demonstriert nur den Parameter, keine physikalische Vorhersage.

```json
[
  {
    "schemaVersion": "0.1.0",
    "mediaRevision": "0.1.0",
    "context": "fixture",
    "kind": "design",
    "identity": {"authority":"example-only","namespace":"sme-0001-fixture","role":"design","id":"wood-slap-01","revision":"1"},
    "semantics": {"label":"Hölzernes Schlagplättchen"},
    "geometry": {"kind":"box","sizeM":{"xM":0.18,"yM":0.045,"zM":0.012}},
    "materialRefs": [{"authority":"example-only","namespace":"sme-0001-fixture","role":"material","id":"sawn-wood","revision":"1"}],
    "time": {"clock":{"authority":"example-only","namespace":"sme-0001-fixture","role":"clock","id":"world-tick","revision":"1"},"unit":"tick","value":120},
    "behaviorRefs": [{"authority":"example-only","namespace":"sme-0001-fixture","role":"behavior","id":"woodworking-recipe","revision":"1"}],
    "acoustics": {"profile":{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"impact-tone-profile","revision":"1"},"resonanceHz":440,"decaySeconds":0.2,"excitation":"impact"},
    "provenance": {"creator":{"authority":"example-only","namespace":"sme-0001-fixture","role":"actor","id":"npc-01"},"evidence":[{"path":"","status":"F","sources":[{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"assumed-demo-parameters","revision":"1"}],"note":"Fiktiver Entwurf, keine Messung oder freigegebene Rezeptur."},{"path":"/acoustics","status":"F","sources":[{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"assumed-demo-parameters","revision":"1"}],"note":"440 Hz und Abklingzeit sind willkürliche Demonstrationswerte."}],"lineage":[]},
    "seed": 42
  },
  {
    "schemaVersion": "0.1.0",
    "mediaRevision": "0.1.0",
    "context": "fixture",
    "kind": "instance",
    "identity": {"authority":"example-only","namespace":"sme-0001-fixture","role":"instance","id":"instrument-01"},
    "semantics": {"label":"Hölzernes Schlagplättchen, Exemplar 1"},
    "designRef": {"authority":"example-only","namespace":"sme-0001-fixture","role":"design","id":"wood-slap-01","revision":"1"},
    "geometry": {"kind":"box","sizeM":{"xM":0.18,"yM":0.045,"zM":0.012}},
    "materialRefs": [{"authority":"example-only","namespace":"sme-0001-fixture","role":"material","id":"sawn-wood","revision":"1"}],
    "stateRef": {"authority":"example-only","namespace":"sme-0001-fixture","role":"state","id":"instrument-01-snapshot","revision":"1"},
    "time": {"clock":{"authority":"example-only","namespace":"sme-0001-fixture","role":"clock","id":"world-tick","revision":"1"},"unit":"tick","value":121},
    "acoustics": {"profile":{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"impact-tone-profile","revision":"1"},"resonanceHz":440,"decaySeconds":0.2,"excitation":"impact","events":[{"event":{"authority":"example-only","namespace":"sme-0001-fixture","role":"event","id":"strike-01","revision":"1"},"frame":{"authority":"example-only","namespace":"sme-0001-fixture","role":"frame","id":"workshop-local","revision":"1"},"zone":{"authority":"example-only","namespace":"sme-0001-fixture","role":"zone","id":"workshop-air","revision":"1"},"clock":{"authority":"example-only","namespace":"sme-0001-fixture","role":"clock","id":"workshop-seconds","revision":"1"},"positionM":{"xM":2,"yM":3,"zM":1},"medium":"air","startSeconds":4,"durationSeconds":0.4,"level":0.4,"rangeM":8,"referenceM":1,"distanceModel":"quadratic","sources":[{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"assumed-demo-parameters","revision":"1"},{"authority":"example-only","namespace":"sme-0001-fixture","role":"receipt","id":"manufacture-01","revision":"1"}]}]},
    "provenance": {"creator":{"authority":"example-only","namespace":"sme-0001-fixture","role":"actor","id":"npc-01"},"receipt":{"authority":"example-only","namespace":"sme-0001-fixture","role":"receipt","id":"manufacture-01","revision":"1"},"evidence":[{"path":"","status":"F","sources":[{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"assumed-demo-parameters","revision":"1"},{"authority":"example-only","namespace":"sme-0001-fixture","role":"receipt","id":"manufacture-01","revision":"1"}],"note":"Hypothetische Herstellung, kein realer NOXIA-Command."},{"path":"/acoustics","status":"F","sources":[{"authority":"example-only","namespace":"sme-0001-fixture","role":"source","id":"assumed-demo-parameters","revision":"1"}],"note":"Nur Modellwerte, keine Holzresonanzmessung."}],"lineage":[{"kind":"realizes","target":{"authority":"example-only","namespace":"sme-0001-fixture","role":"design","id":"wood-slap-01","revision":"1"},"source":{"authority":"example-only","namespace":"sme-0001-fixture","role":"receipt","id":"manufacture-01","revision":"1"}}]},
    "seed": 42
  }
]
```

Das Schema validiert je Record, nicht das Beispielarray. Das Beispiel darf weder gebaut noch abgespielt noch in die produktive Welt importiert werden. Der später freizugebende Prototyp muss zusätzlich negative Fälle demonstrieren: Entwurf ohne erfolgreiche Prüfung erzeugt keine Instanz; Retry ohne Doppelbuchung; gleicher Snapshot gleiche Projektion; kein Luftschall im Vakuum; Mute unverändert für NPC-Sensorik; unzulässige Referenz/ausführbares Fragment abgelehnt. Kein Testlauf in diesem Auftrag.

## 9. Review-Gates / nicht entschieden

| Gate | Vor Umsetzung zu klären |
|---|---|
| P0 Inventar/Herstellung | Autoritativer Einzelartefakt-Command und NPC-Inventarparität; vorhandene Logistik, Personeninventare und Equipment nicht duplizieren. |
| P0 Verschleiß | `tile_entities.condition` vs. `facility_maintenance`: zuständiger Snapshot je Facility; MAT-0002 bleibt deaktiviert. |
| P0 Identität/Genealogie | KG-/Projekt-Namespaces und Rollen, konkrete Entwurfs-IDs, Source-Key-Bindings, versionierte Referenzauflösung und autorisierte KG-Kanten mit KG-Owner abstimmen (0002/0006/0012). |
| P0 Kognition/Akustik | Exakte Adapterbindings zu SoundObject v1, SoundProjection, SensoryReception und bestehenden Kohorten; keine zweite Pipeline. Material-/Resonanzwerte belegen oder setzen, nicht als Messung ausgeben. |
| P0 Sicherheit | Adapter-Whitelist, vertrauenswürdige Resolver, Byte-/Tiefe-/Zeit-/Ressourcenbudgets und Negativfälle reviewen; keine Ausführung generierter Codes. |
| P1 Kompatibilität/Skalierung | Schema mit Standardvalidator prüfen, Beispiel- und Negativfixtures, Versions-/Hash-Contract, Kosten-/CPU-/Speicher-/Netz-/Mobilbenchmark vor breiterem Rollout; Batch statt Per-Tick-Genealogie. |
| P1 Projektion/Quellen | Bestehende BuildingDef/InteriorTemplate/VenueLayout wiederverwenden; R/S/F/T korrekt vom subjektiven Wissen trennen; Assetrechte, vollständige Audio-/Warenicon-Abdeckung und offene Runtime-Befunde nicht als gelöst behandeln. |

SME-0002 und jeder Implementierungsschritt erfordern eigene Freigabe. Dieses Dokument erzeugt keine Folge-Requests, schaltet keinen Lauf frei und schließt kein Issue.

## Grundlagen / Fundstellen

- [Ecosystem #171](https://github.com/thomaspeterkueper/kueper-ecosystem/issues/171) und [Claude-Review](https://github.com/thomaspeterkueper/kueper-ecosystem/issues/171#issuecomment-7687845160) (Qwen nur Forschungsimpuls).
- [NOXIA #1568](https://github.com/thomaspeterkueper/noxiagame/issues/1568), [gemergte Bestandsaufnahme @ 4e961a9](https://github.com/thomaspeterkueper/noxiagame/blob/4e961a9809a5e1c9596b901576acf01207d60424/docs/architecture/sme-bestandsaufnahme.md), §§1–13.
- NOXIA (derselbe Commit): [SoundObject/Projection](https://github.com/thomaspeterkueper/noxiagame/blob/4e961a9809a5e1c9596b901576acf01207d60424/lib/game/audio/soundObjects.ts), [NPC-Sound-Rezeption](https://github.com/thomaspeterkueper/noxiagame/blob/4e961a9809a5e1c9596b901576acf01207d60424/lib/game/cognition/soundObjectReception.ts), [Historische Provenienz](https://github.com/thomaspeterkueper/noxiagame/blob/4e961a9809a5e1c9596b901576acf01207d60424/docs/core/HISTORICAL_PROVENANCE_CONTRACT.md), [ChronoMaps-Gewissheit](https://github.com/thomaspeterkueper/noxiagame/blob/4e961a9809a5e1c9596b901576acf01207d60424/lib/worldlab/epochCertainty.ts).
- Ecosystem-Konvention: [GAME_OBSERVATION_TASK_PROTOCOL](GAME_OBSERVATION_TASK_PROTOCOL.md), [OTA_TECH_OBJECT_PIPELINE](OTA_TECH_OBJECT_PIPELINE.md); Basis main @ 6c7e1630962c1b18a33e1aac299985482e4247b5.
