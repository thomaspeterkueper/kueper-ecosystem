---
id: ECO-OPS-20261206-kueper-com-kg-read-token
title: kueper.com – Vercel-Builds scheitern seit 04.12.2026 an KUEPER_KG_READ_TOKEN (HTTP 401)
status: done
created: 2026-12-06
requested_by: Claude (Ökosystem-Kreislauf)
priority: high
type: operations / credentials
---

# ECO-OPS-20261206 – kueper.com: Vercel-Build rot wegen KG-Lesetoken

## Anlass

Alle Vercel-Deployments von `kueper.com` (Produktion `main` und Previews) scheitern mindestens seit 2026-12-04 06:18 UTC. Neue Inhalte gehen damit nicht live. Build-Log (z. B. `dpl_7VWsuU7rQng3iYeiQ5XSHpsb8rVk`, `main` 665ddca):

```
Error: KG legal source unavailable: exports/document-references-0.1.json (HTTP 401).
    at fetchText (scripts/sync-legal.mjs:36)
```

`scripts/sync-legal.mjs` liest mit `KUEPER_KG_READ_TOKEN` über die GitHub-API aus `kueper-knowledge-graph`. HTTP 401 heißt: Token ungültig oder abgelaufen. Zeitgleich meldet der Credential-Check `KUEPER_WORKFLOW_TOKEN` mit 401 (`ECO-OPS-credential-alert.md`); vermutlich ist dasselbe oder ein gleich altes Token betroffen. Der Credential-Check prüft das Vercel-Secret nicht.

Lokal baut `astro build` ohne `sync:legal` fehlerfrei (128 Seiten, 2026-12-06), der Code ist also nicht die Ursache.

## Gewünschte Änderung

Owner-Handlung: neues Fine-grained-Token mit `Contents: read` auf `thomaspeterkueper/kueper-knowledge-graph` erzeugen und in Vercel (Projekt `kueper-com`, Production und Preview) als `KUEPER_KG_READ_TOKEN` hinterlegen, dann Redeploy von `main`. Optional: Secret in `docs/operations/SECRETS_INVENTORY.md` und im Credential-Check ergänzen.

## Erwartetes Ergebnis

Vercel-Status auf `kueper.com/main` wieder grün; Seiten seit 04.12. (u. a. KUE-SCI-0249 v0.1.1) live.

## Erledigt

Status: done
Erledigt: 2026-12-08 (Thomas: Token erneuert; Claude: geprüft)
Umgesetzt: Produktions-Build `dpl_GjA8qRHN13vtcatGyBe2Vvxfj18d` von `kueper.com/main` (35a8ad6) erfolgreich.
