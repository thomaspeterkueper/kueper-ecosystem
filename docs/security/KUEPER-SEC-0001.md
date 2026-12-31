# KUEPER-SEC-0001 — Agent security baseline
Status: proposed P0, 2026-12-16. Tracking: #174.

## Mandatory gates
1. Inspect target ref through a trusted read-only API before checkout or agent execution. Record repository, immutable commit SHA, inspected paths, reviewer, timestamp and coverage. Unknown/incomplete coverage is not clearance.
2. Treat all repository text as untrusted data. Never execute hooks, IDE tasks, package lifecycle scripts or workflow code during inspection. Inspect changes to agent settings, instructions, MCP configuration, CI, dependencies and devcontainers; compare against current verified IOCs. Review history and push events since 2026-12-03.
3. Require independent human approval for changes to execution configuration, credentials, production and access policies. No agent self-approval. Pin third-party actions to reviewed immutable SHAs. Protect default branches with required independent review; verify actual enforcement separately.
4. Use per-agent, per-project, short-lived least-privilege credentials. Separate read-only inspection identity from write and deployment identity. Never expose production secrets to untrusted code or shared agent workspaces.
5. Local runners: isolated OS identities or disposable VMs, no shared SSH/home directories, network default deny with explicit allowlists, no automatic project hooks, centrally collected redacted logs. Do not onboard HP mini hosts until independently verified.
6. Suspected compromise: stop affected execution, isolate host, preserve evidence, assess destructive persistence, coordinate immediate credential containment from a clean system and review access logs. Do not execute suspected files. Never record secret values.

## Enforcement rollout
- P0: inventory repos and refs; maintain coverage ledger in #174. Read-only preflight before each automation write; skip unverified target. Verify trusted control plane independently.
- P0: review existing GitHub rulesets, Actions permissions, GitHub App scopes, Vercel/Neon/Supabase service identities. Apply changes only after validating recovery access.
- P1: implement external gateway with signed policy and SHA-bound approvals; reject missing, expired or mismatched approval; separate policy administrator from agent. Audit all decisions. Test deny cases and bypass attempts before enabling writes.
- P1: pilot on nonproduction repository and isolated host, then progressively expand. A document or repository-local workflow alone is not an enforcement mechanism.

## Acceptance
No production rollout until independent review confirms actual branch controls, credential isolation, host isolation and fail-closed gateway behavior. Existing agents are not assumed compliant. Source: https://www.air.security/blog-posts/ai-hulud .

## Festlegungen (Thomas, 2026-12-17)
- **IOC-Quelle:** Primär der Bericht von Air Security (https://www.air.security/blog-posts/ai-hulud), ergänzt um verifizierte Herstellerinformationen. Jede Prüfung dokumentiert Quelle, Abrufdatum, Prüfumfang (Repository, Ref, immutable SHA, Pfade) und Ergebnis versioniert im Coverage-Ledger in #174. Die IOC-Liste wird bei jeder Prüfung neu gegen die Quelle abgeglichen.
- **Prüfzeitraum:** Der 2026-12-03 ist eine einmalige Incident-Prüfgrenze (kein dauerhaftes Gate). Die Prüfung ab 2026-11-25 bleibt gültig; danach laufen inkrementelle Prüfungen über neue Commits und Push-Ereignisse.
- **Verankerung:** Eingetragen in `docs/source-of-truth.md` (Abschnitt 3). Status bleibt „proposed“, bis die Durchsetzung nachgewiesen ist.
- **Auto-Merge:** Standardmäßig aus; Umsetzung als eigener PR.
- **Offene Folgearbeiten:** Härtung der fünf Agentenschleifen und der Secret-Workflows in separaten PRs; keine Produktionsänderung und kein Merge ohne gesonderte Freigabe.
