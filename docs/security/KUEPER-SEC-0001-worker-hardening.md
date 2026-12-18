# KUEPER-SEC-0001 – Härtungs-PR 2: Agent-Worker, Umgebung, Git-Zugangsdaten, Version

Stand: 2026-12-18. Status: **Entwurf, keine Aktivierung, kein Merge.** Gestapelt auf PR #177 (`security/sec-0001-agent-hardening`).
Die automatisierten Werkstätten bleiben gesperrt, bis Thomas gesondert freigibt.

## Zuordnung zur Anweisung (ChatGPT-Gegenprüfung)

| Anweisung | Umsetzung | Nachweis |
|---|---|---|
| Agent-Worker v7 inkl. aller drei Python-Varianten absichern | `agent_worker.py`, `agent_worker_v72.py`, `agent_worker_v73.py` starten den Agenten nur noch über `tools/worker/guarded_agent.py` → `tools/security/run_agent.py`. `--dangerously-skip-permissions` kommt im Produktivcode nicht mehr vor. Der Agent hat keine Shell; die Prompts sagen das (Tests/Build laufen in der CI des PR). | `test_guarded_agent.py`, `test_no_permission_bypass.py` |
| NODE_OPTIONS entfernen | Nicht mehr in der Allowlist. | `test_run_agent.py::test_env_is_explicit_names_only`, Trockenlauf mit `NODE_OPTIONS=--require /evil.js` |
| Variablenpräfixe durch Einzelvariablen ersetzen | `ENV_PREFIXES` entfernt. Erlaubt sind ausschließlich namentlich aufgeführte Variablen (`ENV_ALLOWLIST`), u. a. `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL`, `CLAUDE_CODE_EFFORT_LEVEL`. `HOME`/`TMPDIR` sind frische private Temp-Verzeichnisse. | dito; `ANTHROPIC_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_ANYTHING` werden im Test verworfen |
| Git-Zugangsdaten zuverlässig isolieren | (1) Credentials aus der `origin`-URL und `http.*.extraheader` aus der lokalen Config entfernen (Werte nur im Speicher), (2) das gesamte `.git` in ein privates 0700-Stash außerhalb des Arbeitsverzeichnisses verschieben, (3) im `finally` (auch bei SIGTERM/SIGINT) zurückverschieben und Credentials wiederherstellen. Zusätzlich Deny-Regeln für `.git`. | Trockenläufe: Stub-Agent sieht kein `.git` und keine Tokens; Zustand danach identisch, auch bei Agent-Fehler (rc 7) und fehlendem Binary (rc 127) |
| Projektseitige Agentenkonfiguration und Hooks ausschließen | `--setting-sources user` (mit leerem privatem HOME), `--strict-mcp-config`, `--disable-slash-commands`, `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`. Nach dem Lauf werden Änderungen an `.github/`, `.claude/`, `.cursor/`, `.vscode/`, `.gemini/`, Hooks, `.mcp.json`, `tools/security/` u. a. zurückgesetzt, der Lauf endet mit Exit-Code 3 (nichts davon gelangt in den anschließenden Push). | Trockenläufe `touch-workflow`, `edit-tracked-config` |
| Herkunft der gepinnten Claude-Version | siehe unten; Pin über `tools/security/claude-code/package-lock.json` + `npm ci` statt `npm install --global …@2.1.352` | `test_no_permission_bypass.py` (alle Lockfile-Pakete mit `sha512`, Version 2.1.345) |
| Trockenläufe ohne produktive Secrets | Alle Tests nutzen ein Stub-`claude` und erfundene Werte (`FAKE…`); kein Netzwerk, kein echtes Modell | Testlauf unten |
| NPC-Anbieterprüfung nach dem Merge | akzeptiert (noxiagame #1593), hier nicht berührt | – |

## Herkunft der Claude-Code-Version (Prüfung 2026-12-18, nur lesend)

* Paket `@anthropic-ai/claude-code`: dünnes Wrapper-Paket mit `postinstall: node install.cjs`, das das native Binary aus den `optionalDependencies`-Plattformpaketen kopiert. `install.cjs` statisch gelesen: Plattformerkennung und Kopieren, kein Netzwerkzugriff.
* **2.1.352** (bisher gepinnt): am 2026-12-17 15:32:57 UTC über GitHub-Actions-Trusted-Publisher (OIDC) veröffentlicht, Registry-Signatur vorhanden, **keine** Provenance-Attestation im Registry-Eintrag; wenige Stunden alt. Integrity `sha512-SJ3an3uMjSlPEeon8Gwn1y0fv8/tyV8KJue8NJyrY8OvsSZEodkoBW4C7I2M6d/PJhxRI20U8Kv5O1Bf0XA9xQ==`; lokal gepacktes Tarball stimmt mit der Registry überein.
* **2.1.345** (Dist-Tag `stable`, jetzt gepinnt): Integrity `sha512-mwifXFrbs/WOR1o1l8ID+yRf4WJX8NHnsJa9ptIXQ6fa0x3V2daTM+reUH+1TweENbxwLVa05UwdPDbCiiL3cg==`; lokal gepacktes Tarball stimmt überein. Plattformpaket `claude-code-linux-x64@2.1.345`: selbst gepackter Tarball ergibt denselben sha512 wie im Lockfile (alle Plattformpakete mit Integrity im Lockfile).
* Das installierte Binary meldet `2.1.345 (Claude Code)` und kennt die verwendeten Schalter (`--setting-sources`, `--strict-mcp-config`, `--disable-slash-commands`, `--allowedTools`, `--disallowedTools`, `--permission-mode`).
* **Nicht festgestellt:** eine kryptografisch belegte Verbindung zwischen Binary und Quellcode (keine Provenance-Attestation vorhanden). Das Pinning schützt vor späterem Austausch (Integrity-Prüfung durch `npm ci`), nicht vor einem schon vor der Prüfung kompromittierten Release. Offen für Thomas: Herstellerbestätigung über offizielle Kanäle, falls gewünscht.

Nachprüfen: `npm view @anthropic-ai/claude-code@2.1.345 dist.integrity dist-tags` und Vergleich mit `tools/security/claude-code/package-lock.json`.

## Nachbesserung nach ChatGPT-Prüfung (Stand 85dbeb66)

* **Git-Prüffehler brechen ab:** `git status` wird vor dem Lauf geprüft (Fehler → Agent startet nicht, Exit 5; bereits veränderte geschützte Pfade → Exit 4) und nach dem Lauf (Fehler → Exit 5, nie "sauber" angenommen). Nach dem Zurücksetzen wird erneut geprüft; bleibt etwas übrig → Exit 4. Rename-/Copy-Einträge im Status werden ausgewertet.
* **Kontrolle immer:** Wiederherstellung und Schutzpfadprüfung laufen bei Normalende, Agentenfehler, Exception und SIGTERM/SIGINT; während der Aufräumphase sind die Signale ignoriert. Danach wird eine ggf. abgefangene Exception erneut ausgelöst (außer bei Schutzpfadverstoß: Exit 3).
* **Fehlgeschlagene Wiederherstellung erkannt:** `.git`-Rückverschieben, `origin`-URL und `extraheader` werden nach der Wiederherstellung verifiziert; Fehler → Exit 4 mit Meldung, Stash bleibt zur Wiederherstellung erhalten.
* Negativtests (`FailClosedTests`): Status-Fehler vor/nach Lauf (git-Shim), vorab veränderter Schutzpfad, SIGTERM mitten im Lauf, Exception im Runner (mit/ohne Schutzpfadänderung), fehlgeschlagenes Zurückverschieben, wirkungsloses Zurücksetzen. Gesamt jetzt 74 Tests.
* **Zweite Nachbesserung (Review von 2d0a69d):** Ohne `.git` im Arbeitsverzeichnis (oder wenn `.git` Datei/Symlink ist) verweigert der Wrapper den Lauf (Exit 4, Agent startet nicht); Worker über `guarded_agent.py` können das nicht umgehen. Git-freie Testläufe nur mit dem ausdrücklichen CLI-Schalter `--allow-no-git` (kein Credential-/Schutzpfadschutz, nie von Workern gesetzt). Fehler beim Entfernen der Zugangsdaten (origin-URL, `extraheader`) brechen vor dem Agentenstart ab (Exit 5); danach wird `.git/config` auf verbliebene Credential-Muster geprüft (weitere Remotes mit Credentials, `insteadOf`-Regeln, `AUTHORIZATION`) und bei Fund abgebrochen (Exit 4). 6 neue Negativtests, gesamt 72. **Dritte Nachbesserung:** Header werden nur noch wiederhergestellt, wenn `--unset-all` wirklich erfolgreich war, und idempotent (nie doppelt); exakte Konfigurationsgleichheit vor/nach Lauf wird getestet (Test schlägt auf dem Vorgängerstand nachweislich fehl), gesamt 74.
* Exit-Codes: 3 Schutzpfad geändert (zurückgesetzt), 4 Isolation/Wiederherstellung fehlgeschlagen, 5 Git-Prüfung nicht möglich, 127 Binary fehlt.

## Workflows

* Alle acht Workflows mit Claude-Installation (`autonomous-loop`, `agent-worker-v7`, `pr-review-agent`, `knowledge-research-loop`, `ota-workqueue-research`, `canon-conflict-loop`, `ota-evidence-sweep`, `targeted-research`): `npm ci --prefix tools/security/claude-code`, PATH-Eintrag, harte Versionsprüfung (`2.1.345 (Claude Code)`).
* `agent-worker-v7.yml`: die sechs Secrets bleiben Job-Umgebung (der Worker braucht sie), werden aber in den Schritten *Install*, *Verify runtime*, *Test scheduler guard* und *Test provider router* mit leeren Werten überschrieben. Damit sehen das npm-`postinstall` und die Repo-Tests (bei `workflow_dispatch` aus einem Branch möglich) keine Secrets.

## Verbleibende Risiken (bewusst nicht in diesem PR)

1. Der Worker-Prozess selbst hält alle Secrets und führt Repo-Code aus dem ausgecheckten Ref aus; solange `main` ungeschützt ist und `workflow_dispatch` aus Branches läuft, kann ein Branch-Pusher den Worker verändern. Abhilfe: Branch-Schutz/Environments (GitHub-Plan), Scope von `KUEPER_BOT_TOKEN` prüfen.
2. In den anderen sieben Workflows liegt `ANTHROPIC_AUTH_TOKEN` (DeepSeek-Schlüssel) auf Job-Ebene; `npm ci` sieht ihn dort ebenfalls.
3. `CLAUDE.md`-Dateien werden bewusst nicht mehr geladen; Agenten verlieren Repo-Konventionen aus diesen Dateien. Bei Bedarf kontrolliert über den Prompt nachreichen.
4. Ohne Shell kann der Agent keine Tests laufen lassen; die Qualitätssicherung verschiebt sich in die CI des Agenten-PR.
5. Actions sind weiterhin nicht SHA-gepinnt (siehe Hauptbericht).
6. Ein echter End-to-End-Lauf mit dem realen Binary und einem Modell wurde **nicht** durchgeführt (würde Modell-Zugangsdaten erfordern). Geprüft wurden Schalter-Verfügbarkeit (`--help`, Version) und das Wrapper-Verhalten mit Stub.

## Testlauf (lokal, ohne Secrets, 74 Tests)

```
python3 -m unittest tools.security.test_run_agent tools.security.test_no_permission_bypass tools.worker.test_guarded_agent \
  tools.worker.test_agent_worker_v75 tools.worker.test_agent_worker_v76 tools.worker.test_agent_worker_v77 \
  tools.worker.test_git_credentials tools.worker.test_direct_main_guard tools.worker.test_provider_router
```
