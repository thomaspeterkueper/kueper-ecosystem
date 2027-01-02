# kueper-ecosystem – Regeln für Claude

**Erstfassung:** unbekannt · **Letzte vorgeschlagene Überarbeitung:** 2027-01-01 · **Revision:** 2027-01-01.1 (Ergänzungsentwurf)

Architektur und Governance für alle KUEPER-Repositories. **Dieses Repository ist öffentlich:** keine Geheimnisse, keine privaten Texte, keine persönlichen Daten.

## Zuerst lesen

- Zuständigkeiten: `docs/repository-roles.md`, `docs/source-of-truth.md`
- Zusammenarbeit zwischen Repos: `docs/cross-repository-workflow.md`
- Wer welche Läufe macht, Merge-Regeln, was Claude selbst entscheidet: `docs/operations/claude-laeufe.md`
- Wie Claude Code eingesetzt wird: `docs/operations/claude-code-arbeitsweise.md`
- Entwicklungsstand: `docs/development/README.md`
- Dokumentenkopf und Provenienz: `decisions/ECO-ARC-0045-2027-DE.md` (Entscheidungsentwurf)

## Regeln

- Keine Fachinhalte, Lernmodule oder Spielmechanik hier ablegen; Bedarf anderswo als External Task stellen, nicht selbst dort ändern.
- Neue Architekturentscheidungen unter `decisions/` mit der nächsten freien Nummer; bestehende nicht umnummerieren.
- Vor neuen `OTA-*`- oder `ENG-*`-Signaturen `registry/ota-signature-index.json` prüfen.
- `registry/merge-gates.json` und Repo-Einstellungen nur mit Thomas' Freigabe ändern.
- Eigener Branch `claude/<thema>`, nach grünen Prüfungen Merge auf `main`, kein Force-Push. Viele Läufe arbeiten hier gleichzeitig: vor dem Merge neu holen.
- Texte auf Deutsch, Gedankenstrich „–“.
- Fachliche Dokumente mit dem bestehenden Metadatenschema und dem Mindestprofil aus ECO-ARC-0045 erstellen; Quellen, Versionen, historische Datierung und Dokumentbeziehungen bewahren. Keine neuen IDs oder Freigaben erfinden; Drive-Kopien nach ECO-ARC-0039.

Letzte Ergänzung: 2027-01-01 (ECO-ARC-0045, Entwurf).
