# Merge-Gate: Ersatzprüfung für „Supabase Preview: skipped“

```
Stand:   08.12.2026 – von Thomas freigegeben (#160); CI-Ausnahme 13.12.2026 (Thomas); Repo-Argument fail-closed 14.12.2026 (EXT-KRES-ECO-20261211-006); Klarstellung reine Request-PRs 17.12.2026 (EXT-KRES-ECO-20261211-003)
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
| Änderung unter `supabase/` oder `.github/`, jede `.sql`-Datei | blockiert (Ausnahme: reine CI-Workflows, siehe unten) |
| Workflow unter `.github/workflows/` ohne Produktionsbezug (vorher und nachher) | erlaubt |
| Lesezugriff auf vorhandene Tabellen, Spalten und Fremdschlüssel | erlaubt |
| Funktionsaufruf (`rpc`) mit passenden Parameternamen | erlaubt |
| Tabelle, Spalte, Funktion oder Verknüpfung fehlt | blockiert |
| Neuer oder geänderter direkter Schreibzugriff (`insert`, `update`, `upsert`, `delete`) | blockiert |
| Unveränderter Zugriff, dessen Spaltenliste oder Zeilenvariable sich ändert | blockiert |
| Dynamische Namen, `or(…)`, Sichtspalten, Storage, andere Schemas, direkte REST-Aufrufe | blockiert |
| Repository oder Migrationen nicht lesbar | blockiert |

Blockiert heißt: Der PR wartet wie bisher auf Thomas.

## Ausnahme: reine CI-Workflow-Änderungen (seit 13.12.2026)

Thomas, 13.12.2026: Reine CI-Workflow- und Testkonfigurationsänderungen brauchen keine Supabase-Vorschau, wenn sie keine produktionsrelevanten Datenbank-, Deployment- oder Sicherheitsänderungen enthalten. Die Ausnahme ist gezielt umgesetzt. Das Gate wird dafür nicht allgemein umgangen.

- Sie gilt nur für Dateien direkt unter `.github/workflows/` (`*.yml`, `*.yaml`). Alle anderen Pfade unter `.github/` bleiben geschützt, etwa `actions/`, `CODEOWNERS` und `dependabot.yml`.
- Testkonfiguration (`vitest.config.*`) und Testdateien waren schon vorher kein geschützter Pfad.
- Eine Workflow-Datei blockiert, wenn ihre alte **oder** neue Fassung eines der Muster in `registry/merge-gates.json` → `schema_compat.ci_workflow_exemption.forbidden_patterns` enthält:
  - Secrets (`${{ secrets.… }}`),
  - privilegierte Trigger (`pull_request_target`, `workflow_run`),
  - Schreibrechte (`…: write`, `write-all`, `id-token`), `environment:`, `self-hosted`,
  - Vercel- oder Supabase-Deployment- und Datenbankbefehle (`vercel deploy`, `supabase db push`, `supabase link` …),
  - echte Supabase-Hosts oder entfernte Postgres-URLs,
  - `git push`, `gh pr|api|release …`, `npm publish`, `curl` gegen Supabase, Vercel oder die GitHub-API.
- Platzhalter für Builds (`https://example.supabase.co`, `build-only-…`) und lokale Test-Datenbanken (`services: postgres`, `localhost`) sind kein Produktionsbezug.
- Gelöschte Workflows blockieren (`allow_deletions: false`), weil damit eine Prüfung wegfallen kann.
- Vercel muss weiter `success` sein. `failure`, `neutral` und fehlende Checks blockieren wie bisher.

Rückweg: `ci_workflow_exemption` aus `registry/merge-gates.json` entfernen.

### Vercel-Status bei Änderungen ohne Build (seit 13.12.2026)

Fehlt der Vercel-Status, ist er nicht nötig, wenn jede geänderte Datei unter `required[vercel].not_needed_if_only` fällt. Das sind dieselben Pfade, die `noxiagame/scripts/vercel-ignore-build.sh` überspringt: Workflows, Tests, Doku, `research/`, `supabase/`, `vitest.*`. Vercel würde für solche PRs ohnehin nicht bauen, und für Branches ohne Vorschau gibt es gar keinen Status.

- Ein vorhandener Vercel-Status muss weiter `success` sein.
- Ist die Dateiliste nicht vollständig lesbar, wird der Status wieder verlangt.
- Die Liste muss mit dem Ignore-Skript synchron bleiben.
- Die Supabase-Prüfung gilt unverändert.

### Reine Request-PRs (Klarstellung 17.12.2026, EXT-KRES-ECO-20261211-003)

Ein PR, der nur External Tasks zustellt (neue Datei unter `external-tasks/open/`), braucht keine eigene Ausnahme: `external-tasks/` steht in `not_needed_if_only`, `Supabase Preview` meldet `skipped`, und die Ersatzprüfung findet in Markdown keinen Datenbankzugriff. Ergebnis: `"allowed": true` mit `all-required-checks-green`. Gemischte PRs, geschützte Pfade, ein roter Supabase-Check oder ein vorhandener roter Vercel-Status blockieren weiter (Regressionstest `RequestOnlyPrTests` in `tools/review/test_merge_gate.py`). Das Gate prüft dabei nicht Lint, Quelle oder Dubletten des Requests; das bleibt Sache von Review und `tools/lint-external-tasks/lint.py`.

## Aufruf

Das erste Review (DeepSeek) nutzt die Regel automatisch. Claude-Läufe prüfen vor dem Merge:

```
python3 tools/review/merge_gate.py thomaspeterkueper/noxiagame <PR-Nummer>
```

`"allowed": true` heißt: Das Gate ist erfüllt. Der Aufruf ändert nichts.

Repo-Argument (seit 14.12.2026, EXT-KRES-ECO-20261211-006): Es muss ein Repo aus `registry/projects.json` treffen, ohne Beachtung der Groß-/Kleinschreibung. Ein Kurzname wie `noxiagame` wird nur bei genau einem Treffer auf den vollen Namen aufgelöst und dann wie dieser geprüft; unbekannte, mehrdeutige oder fehlerhafte Angaben ergeben `"allowed": false` mit `unknown-repository`. `no-required-check-policy` (erlaubt) gibt es nur noch für registrierte Repos ohne Eintrag in `merge-gates.json`.

## Grenzen

- Geprüft wird gegen die Migrationsdateien, nicht gegen die Produktionsdatenbank. Eine gemergte, aber noch nicht angewandte Migration fällt nicht auf.
- Nicht geprüft werden RLS-Regeln, Rechte, Datentypen, Parametertypen und Werte.
- Änderungen über mehrere Funktionen hinweg (etwa eine Zeile, die in einer anderen Datei gebaut wird) erkennt die Prüfung nur, wenn Name oder Zugriff selbst im PR auftauchen.
- Die Prüfung ersetzt weder Review noch Tests.

## Abgleich

Am 08.12.2026 gegen die Produktionsdatenbank von `noxiagame` (Stand Migration 20261208105412): alle 345 Tabellen mit 3391 Spalten und alle 315 Funktionsnamen stimmen mit dem aus den Migrationen gelesenen Schema überein.

## Rückweg

`skipped_fallback` in `registry/merge-gates.json` entfernen; dann gilt wieder nur `success`.
