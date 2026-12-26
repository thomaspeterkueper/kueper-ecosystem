# Arbeitsweise mit Claude Code

```
Stand:   26.12.2026 – erste Fassung, Pilot noxiagame
Version: 1.0.0
Anlass:  Thomas, 26.12.2026: Tipps von Boris Cherny (Claude Code) auch für die eigenen Projekte nutzen
Quelle:  https://the-decoder.de/ki-programmiert-zunehmend-allein-claude-code-erfinder-teilt-aktuelle-tipps-zur-optimalen-nutzung-des-ki-coding-tools/
```

Ergänzt [`claude-laeufe.md`](claude-laeufe.md) (wer macht welche Läufe) um die Frage, was ein Repository mitbringen muss, damit Claude darin selbstständig gut arbeitet. Die Tipps sind Erfahrungen eines Entwicklers bei Anthropic, keine gemessenen Ergebnisse für unsere Repos.

## Was wir übernehmen

| Tipp | Bei uns |
| --- | --- |
| Arbeit in der Cloud, wenige Projekte parallel | Schon Praxis. Je Teilprojekt eine Sitzung, Regeln in `noxiagame/docs/workstreams/README.md` |
| Ziele statt Schritte, größer denken | Auftrag nennt Ziel, Grenze und Nachweis (unten) |
| Claude prüft sich selbst | Skill `verify` je Repo in `.claude/skills/verify/SKILL.md` |
| Leitplanken im Repo | `CLAUDE.md`, `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/SECURITY.md` – kurz, mit Verweisen auf die maßgeblichen Dokumente |
| Bedrohungsmodell | Teil von `docs/SECURITY.md`, auch mit dem, was **keine** Vorsicht braucht |
| Review-Tiefe wählen | `REVIEW.md` je Repo; `/code-review low` für Kleines, `medium` als Normalfall, `high` bei Geld, Anmeldung und Migrationen |
| Ziele mit Messwerten | Zahl und Messweg in den Auftrag |

## Was wir anders machen

- **Kein automatisches Claude-Review bei jedem Push.** Der Dienst Code Review auf GitHub wird zusätzlich zum Abo nach Verbrauch abgerechnet. Das erste Review macht weiter DeepSeek; `/code-review` in der Sitzung zählt zum Abo.
- **Keine sieben wöchentlichen Einzelroutinen.** Seit 13.12.2026 sind Läufe aus Kostengründen zusammengelegt. Wenn Wartung, dann als ein Lauf mit wechselndem Schwerpunkt; Einführung entscheidet Thomas.
- **Migrationen, Kanon und Kosten** bleiben bei Thomas, auch wenn Claude sonst selbstständig arbeitet.

## Auftrag in drei Sätzen

1. **Ziel:** Was soll danach anders sein, für wen?
2. **Grenze:** Was bleibt unberührt, was entscheidet Thomas?
3. **Nachweis:** Woran sieht Claude selbst, dass es stimmt (Test, Messwert, Bild)?

Beispiel: „Neue Spieler sollen in Mondbach innerhalb von 15 Minuten einen ersten Erfolg haben. Kanon und Migrationen bleiben unberührt. Spiel den Weg im Browser durch und nenne mir jede Stelle, an der man hängen bleibt, mit Bild.“

## Mindestausstattung eines Repos

- `CLAUDE.md`, höchstens eine Bildschirmseite oder zwei: Zweck, wo was steht, Prüfen, Git-Regeln, leicht falsch zu machen. Keine Kopien anderer Dokumente.
- `.claude/skills/verify/SKILL.md` nur mit Befehlen, die wirklich ausprobiert sind, mit gemessener Dauer.
- `REVIEW.md`, wenn dort Code entsteht.
- `docs/PRODUCT.md`, `DESIGN.md`, `SECURITY.md` nur, wo es Produkt, Oberfläche oder Nutzerdaten gibt. Text- und Forschungsrepos brauchen meist nur `CLAUDE.md`.
- Öffentliche Repos: nichts Vertrauliches in diese Dateien.

Ein eigener Skill `verify` ersetzt den mitgelieferten, und Claude Code führt ihn vor jedem Commit mit Codeänderung aus. Er muss deshalb schnell sein.

## Einführung

| Repo | Stand |
| --- | --- |
| `noxiagame` | Pilot, 26.12.2026 |
| `kueper-ecosystem` | `CLAUDE.md`, 26.12.2026 |
| übrige | offen; nach dem Pilot, beginnend mit Repos mit laufender App: `solarsciencefoundation`, `kueper.com`, `thomas-kueper.de`, `camaleo` |

Nach zwei Wochen Pilot prüfen: Wurde `verify` benutzt, was hat es gefunden, was stand falsch in `CLAUDE.md`?

## Quellen

- Skills und `verify`: https://code.claude.com/docs/en/skills
- `/code-review`: https://code.claude.com/docs/en/code-review-local
- `REVIEW.md`: https://code.claude.com/docs/en/code-review-customize
- Kosten von Code Review: https://code.claude.com/docs/en/code-review-costs
