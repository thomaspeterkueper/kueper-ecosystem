# Merge-Gate: Ersatzprüfung für „Supabase Preview: skipped“

```
Stand:   08.12.2026 – Entwurf, gilt erst nach Freigabe durch Thomas (Merge des PR)
Gilt für: `noxiagame` (`registry/merge-gates.json`, Feld `schema_compat`)
Code:    `tools/review/schema_compat.py`, Aufruf in `tools/review/merge_gate.py`
```

## Anlass

Das Gate verlangt für `Supabase Preview` den Status `success`. Vorschau-Branches je PR sind abgeschaltet, der Check meldet deshalb `skipped`, und jeder Claude-PR in `noxiagame` wartet auf Thomas. „Keine Änderung unter `supabase/`“ allein genügt als Ausnahme nicht: Auch Anwendungscode kann eine fehlende Migration voraussetzen.

## Regel

`skipped` genügt nur, wenn die Ersatzprüfung keinen Befund hat. `failure`, `neutral`, `cancelled`, fehlende, alte oder laufende Checks blockieren weiter, Vercel muss weiter `success` sein.

Die Prüfung liest das Schema aus allen Migrationen auf dem Ziel-Branch und vergleicht damit die Datenbankzugriffe, die der PR neu einführt oder ändert.

| Fall | Ergebnis |
| --- | --- |
| Änderung unter `supabase/` oder `.github/`, jede `.sql`-Datei | blockiert |
| Lesezugriff auf vorhandene Tabellen, Spalten und Fremdschlüssel | erlaubt |
| Funktionsaufruf (`rpc`) mit passenden Parameternamen | erlaubt |
| Tabelle, Spalte, Funktion oder Verknüpfung fehlt | blockiert |
| Neuer oder geänderter direkter Schreibzugriff (`insert`, `update`, `upsert`, `delete`) | blockiert |
| Unveränderter Zugriff, dessen Spaltenliste oder Zeilenvariable sich ändert | blockiert |
| Dynamische Namen, `or(…)`, Sichtspalten, Storage, andere Schemas, direkte REST-Aufrufe | blockiert |
| Repository oder Migrationen nicht lesbar | blockiert |

Blockiert heißt: Der PR wartet wie bisher auf Thomas.

## Aufruf

Das erste Review (DeepSeek) nutzt die Regel automatisch. Claude-Läufe prüfen vor dem Merge:

```
python3 tools/review/merge_gate.py thomaspeterkueper/noxiagame <PR-Nummer>
```

`"allowed": true` heißt: Das Gate ist erfüllt. Der Aufruf ändert nichts.

## Grenzen

- Geprüft wird gegen die Migrationsdateien, nicht gegen die Produktionsdatenbank. Eine gemergte, aber noch nicht angewandte Migration fällt nicht auf.
- Nicht geprüft werden RLS-Regeln, Rechte, Datentypen, Parametertypen und Werte.
- Änderungen über mehrere Funktionen hinweg (etwa eine Zeile, die in einer anderen Datei gebaut wird) erkennt die Prüfung nur, wenn Name oder Zugriff selbst im PR auftauchen.
- Die Prüfung ersetzt weder Review noch Tests.

## Abgleich

Am 08.12.2026 gegen die Produktionsdatenbank von `noxiagame` (Stand Migration 20261208105412): alle 345 Tabellen mit 3391 Spalten und alle 315 Funktionsnamen stimmen mit dem aus den Migrationen gelesenen Schema überein.

## Rückweg

`skipped_fallback` in `registry/merge-gates.json` entfernen; dann gilt wieder nur `success`.
