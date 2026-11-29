# Website-Zugriffe – Bestandsaufnahme (Stand 29.11.2026)

Auftrag: [`kueper-ecosystem#154`](https://github.com/thomaspeterkueper/kueper-ecosystem/issues/154) – Vercel Web Analytics inventarisieren, Seitenaufrufe von HTTP-Requests und Google-Impressionen trennen, je Projekt 7/30/90 Tage, Top-Routen und Referrer. Keine nutzerübergreifenden Profile, keine Rohdaten, keine neue Erfassung vor Datenschutz- und Kostenprüfung. Abstimmung mit [`kueper-knowledge-graph#337`](https://github.com/thomaspeterkueper/kueper-knowledge-graph/issues/337).

Erhoben vom Ökosystem-Kreislauf (Claude) am 29.11.2026, nur lesend (Vercel-API über das Team „Thomas' projects“, Code-Suche in allen 21 Repositories). Nichts wurde aktiviert oder umgestellt.

## Ergebnis in einem Satz

Für **kein** öffentliches KUEPER-Projekt liegen derzeit Zugriffszahlen vor: Vercel Web Analytics ist in keinem der 12 Vercel-Projekte aktiv, Vercel Observability liefert für das Team keine Daten, und keine Website bindet ein Analyse-Skript ein.

## Vercel-Projekte

Abfrage `GET /v1/query/web-analytics/visits/count` (Zeitraum 31.08.–29.11.2026) für jedes Projekt: Antwort jeweils `404 – Web Analytics not found`, also nicht aktiviert. `GET /v2/observability/schema` und `POST /v2/observability/query`: `404 – Observability Data not found`.

| Vercel-Projekt | Produktionsdomains (laut Vercel) | Web Analytics | Seitenaufrufe 7/30/90 T. |
| --- | --- | --- | --- |
| `kueper-com` | `www.kueper.com` (Apex leitet um), `kueper-com.vercel.app` | nicht aktiv | – |
| `thomas-kueper-de` | `www.thomas-kueper.de` (Apex leitet um), `thomas-kueper-de.vercel.app` | nicht aktiv | – |
| `noxiagame` | `noxiagame.vercel.app` | nicht aktiv | – |
| `solarsciencefoundation` | `solarsciencefoundation.vercel.app` | nicht aktiv | – |
| `overtime-archive-org` | `overtime-archive-org.vercel.app` | nicht aktiv | – |
| `omnizedenz-org` | `omnizedenz-org.vercel.app` | nicht aktiv | – |
| `mishkenaz-org` | `mishkenaz-org.vercel.app` | nicht aktiv | – |
| `contracomology` | `contracomology.vercel.app` | nicht aktiv | – |
| `living-legacy` | über `noxiagame` `/erzaehlen` | nicht aktiv | – |
| `kueper-ecosystem` | Dashboard (intern) | nicht aktiv | – |
| `kueper-knowledge-graph` | – | nicht aktiv | – |
| `centersoftware` | – | nicht aktiv | – |

Auffällig: Für `overtime-archive.org`, `omnizedenz.org`, `mishkenaz.org`, `solarsciencefoundation` und die übrigen Eigendomains ist im Vercel-Team keine Produktionsdomain hinterlegt – nur `kueper.com` und `thomas-kueper.de` hängen dort an einer Eigendomain. Ob die anderen Domains woanders gehostet werden oder noch nicht verbunden sind, ist aus diesem Lauf nicht feststellbar.

Ohne Vercel-Projekt in diesem Team: `avi-modell`, `endia.de`, `zereya.de`, `davaru.de`, `fluide-hermeneutics.org`, `resonanceethics.org`, `buecherwelten`, `kueper-engineering`, `kueper-products`, `noxia-universe`, `kueper-archive-schema`.

## Einbindung im Code

Suche in allen 21 Repositories nach `@vercel/analytics`, `@vercel/speed-insights`, `_vercel/insights`, Google Tag Manager/`gtag(`, Plausible, Umami und Matomo: kein Treffer im Website-Code (nur Wortvorkommen in Fachtexten). Auch eine Google-Search-Console-Verifikation ist im Code nicht hinterlegt; sie kann per DNS bestehen und ist von hier aus nicht prüfbar.

## Drei Messgrößen getrennt

| Messgröße | Quelle | Stand |
| --- | --- | --- |
| Menschliche Seitenaufrufe | Vercel Web Analytics (cookielos, aggregiert) | nicht aktiv – keine Daten |
| HTTP-Requests (inkl. Bots, Assets) | Vercel Observability / Logs | keine Daten im Team abrufbar |
| Google-Impressionen und Klicks | Google Search Console | von hier aus kein Zugang |

## Was auf Thomas wartet

1. **Entscheidung, ob Vercel Web Analytics aktiviert wird** und für welche Projekte. Vorher nach #154: Datenschutzprüfung (Datenschutzerklärung je Website, Abstimmung mit dem Legal-Standard aus KG #337) und Kostenprüfung (Event-Kontingent des Tarifs). Aktivieren ist eine Einstellungsänderung in Vercel plus `@vercel/analytics` im Code – beides macht der Kreislauf nicht ohne Freigabe.
2. **Search Console:** Falls Properties bestehen, liegen dort die einzigen vorhandenen Zahlen (Impressionen, Klicks). Ein Export oder Zugang wäre nötig, um sie hier aufzunehmen.
3. **Domains:** Klären, wo die Eigendomains ohne Vercel-Zuordnung (siehe oben) ausgeliefert werden.

Sobald eine Quelle aktiv ist, kann dieser Bericht je Projekt mit 7/30/90 Tagen, Top-Routen und Referrern (nur Aggregate) ergänzt werden.
