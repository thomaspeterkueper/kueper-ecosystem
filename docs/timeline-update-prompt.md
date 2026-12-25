# Anweisung: Einträge in den Zeitstrahl übernehmen

Autor: Thomas Peter Küper
Werk: KUEPER-Ökosystem, interner Zeitstrahl
Version: 1.0 | Stand: 25.12.2026 | Status: Arbeitsfassung

Zweck: Dieser Text wird in ein anderes Claude-Projekt oder einen anderen Chat kopiert. Das Projekt trägt damit seine Ereignisse, Zeiträume und Quellen in den Zeitstrahl von `kueper-ecosystem` ein. Der Zeitstrahl liegt unter `/internal/universe/timeline` und ist nur für Thomas bestimmt.

---

## Prompt zum Kopieren

Du trägst Informationen aus diesem Projekt in den internen Zeitstrahl ein. Der Zeitstrahl ist nur für Thomas bestimmt, er ist eine Zusammenschau und keine Source of Truth. Die Inhalte bleiben in ihren Quell-Repositories und werden dort nur verlinkt.

### 1. Ablauf

1. Repo `thomaspeterkueper/kueper-ecosystem` anhängen und klonen. Vorher prüfen, ob im Verzeichnis Dateinamen mit Doppelpunkt stehen (`find . -maxdepth 1 -name '*:*'`).
2. Eigenen Branch anlegen, zum Beispiel `claude/timeline-<thema>`.
3. Einträge eintragen (Abschnitte 2 bis 5).
4. Test laufen lassen: `npm run test:timeline`. Er muss vollständig grün sein. Bei fehlenden Modulen vorher `npm ci`.
5. Commit, Push auf den eigenen Branch.
6. Erst nach erfolgreichem Push auf `main` mergen (Fast-Forward). Bei Ablehnung `git fetch origin main`, `git rebase origin/main`, erneut pushen.
7. Thomas berichten: was neu ist, was ersetzt wurde, was offen bleibt.

Keine Zugangsdaten eingeben oder verwenden. Lange Warteläufe vermeiden und vorher einen Zwischenstand geben.

### 2. Wo etwas hingehört

Alles liegt in `app/internal/universe/timeline/`.

| Datei | Inhalt |
| --- | --- |
| `canon-events.ts` | Arrays `CANON_EVENTS` (einzelne Ereignisse) und `STRIP_EVENTS` (Zeiträume, Lebenszeiten, Bücher). Neue Einträge für das Noxia-Universum kommen hierher, Scope `"NOXIA"`. |
| `seed-projection.ts` | Typ `UniverseEvent`, Baumeister-Einträge, Utopia/Mars-Strang. Hier liegen auch Einträge mit dem Scope `"Baumeister"` und `"Historisch"`. |

Neue Scopes nur nach Rückfrage anlegen. Vorhandene Einträge nicht stillschweigend ändern.

### 3. Aufbau eines Eintrags

```ts
{
  id: "EVENT:NOXIA:kurzer_name",      // STRIP:NOXIA:… für Zeiträume; eindeutig, nur a–z, 0–9, _
  kind: "epoch",                      // nur bei Strips: "epoch" | "life" | "book"; Ereignisse lassen kind weg
  title: "Kurzer Titel",
  summary: "Ein bis drei Sätze. Befund [R] und Setzung [W] getrennt kennzeichnen.",
  location: "Ort",                    // optional
  characters: ["Name"],               // optional
  time: {
    start: "-1600",                   // v. Chr. als negative Zahl in Anführungszeichen; Daten „2081-03-14“ nur mit Tag
    end: "-1247",                     // optional; nur bei Zeiträumen
    precision: "year",                // day | year | decade | century | millennium | era | half-century | unspecified
    certainty: "approximate",         // exact | approximate | speculative
    display: "um 1600 v. Chr.",       // Text, wie er angezeigt wird
  },
  universe_or_scope: "NOXIA",
  canonicality: "canonical",          // canonical | provisional | draft | deprecated
  epistemic_status: "fictional",      // established | theoretical | speculative | fictional
  source_refs: ["https://github.com/<konto>/<repo>/blob/main/<pfad>.md"],
  relation_refs: ["EVENT:NOXIA:anderer_eintrag"],
},
```

Regeln:

- Als `precision` gibt es kein `"month"`. Bei Monatsangaben `"year"` oder `"day"` nehmen und den Monat in `display` schreiben.
- Ist das Datum offen, `start` weglassen und in `display` sagen, dass es offen ist.
- `canonicality` und `epistemic_status` ehrlich setzen. Reale Befunde sind `established`, Erfundenes ist `fictional`, Vermutungen sind `speculative`. Reale Anker nicht als Fiktion ausgeben.
- Befund, Überlieferung und Setzung getrennt halten: `[R]` real belegt, `[W]` Setzung im Werk, `[S]` spekulativ, `[OFFEN]` ungeklärt, `[UNGEPRÜFT]` nicht per Quelle belegt.
- Text: deutsch, Gedankenstrich immer als Halbgeviertstrich „–“.
- **Anführungszeichen:** Im Quelltext sind nur gerade ASCII-Anführungszeichen (`"`) als Begrenzer erlaubt. Typografische Zeichen wie „ “ ” dürfen nur innerhalb des Texts stehen, und ein Text darf nie mit `"` schließen, wenn er mit `„` geöffnet hat. Sonst bricht der Build.

### 4. Quellen aufrufbar machen

- `source_refs` nimmt vollständige GitHub-Links auf die Datei auf dem Branch `main`: `https://github.com/thomaspeterkueper/<repo>/blob/main/<pfad>`.
- Vorher prüfen, dass die Datei dort wirklich liegt und gepusht ist. Keine Links auf Dateien, die nur lokal oder im Chat existieren.
- Dokument-IDs (zum Beispiel `OTA-HIS-0002`) dürfen zusätzlich stehen. Sie ersetzen den Link nicht.
- Drive-Dateien sind Werkstatt, nicht Quelle der Wahrheit. Ein Eintrag verlinkt nach Möglichkeit das Repo, nicht Drive.
- Die Repos sind privat, die Links öffnen sich mit Thomas' GitHub-Anmeldung.

### 5. Etwas ersetzen

Wenn ein neuer Stand einen älteren Eintrag ablöst:

1. Neuen Eintrag anlegen.
2. Alten Eintrag nicht löschen. Setze `canonicality: "deprecated"` und `universe_or_scope: "Historisch"`.
3. Dem Titel „(historisch) “ voranstellen und der Zusammenfassung einen Satz „[Historische Fassung, ersetzt durch <neue ID>; …]“ voranstellen.
4. In `relation_refs` des alten Eintrags `"SUPERSEDED_BY:<neue ID>"` ergänzen.

Der Test prüft Pflichtfelder, eindeutige IDs und lesbare Zeitangaben. Er erkennt nicht, ob zwei Einträge dasselbe Ereignis doppelt beschreiben. Das vorher selbst über die ID-Liste und die Titel prüfen.

### 6. Was nicht erlaubt ist

- Keine OTA-Signaturen vergeben. Die gibt es nur über einen External Task an `overtime-archive.org`.
- Keine Inhalte erfinden, die nicht in einer verlinkten Quelle stehen. Fehlt eine Quelle, den Eintrag als `provisional` oder `draft` anlegen und die Lücke mit `[OFFEN]` benennen.
- Keine Änderungen an Dateien außerhalb von `app/internal/universe/timeline/` und diesem Dokument, wenn nichts anderes verlangt ist.

### 7. Abschlussbericht

Antworte am Ende kurz: Anzahl neuer Einträge, ersetzte Einträge, Commit-ID auf `main`, Testergebnis, offene Punkte.

---

## Hinweise für Thomas

- Die Seite `/internal/universe/timeline` liest zurzeit die Tabelle aus `/api/internal/universe-timeline` und zeigt die Einträge aus `canon-events.ts` und `seed-projection.ts` nicht an. Neue Einträge liegen im Code bereit, erscheinen aber erst, wenn die Seite die Projektion einbindet.
- Die Anweisung gehört in jedes Projekt, das in den Zeitstrahl schreiben soll, am besten als Projektanweisung oder als erste Nachricht.
