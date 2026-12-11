import { NextRequest, NextResponse } from "next/server";
import { commitFiles, fileAt, GitWriteError, listDir } from "../github";
import { keyIdFor, verifyOwnerEvidence, type OwnerKey } from "../owner-verify";
import {
  PURPOSES,
  type AddKeyPayload,
  type DecisionPayload,
  type OwnerEvidence,
  type ReleaseDecisionPayload,
  type ReleaseRequest,
  type RevocationPayload,
  type SignedRecord,
} from "../../../../internal/research/owner-shared";

// Server-only. Schreibende Owner-Einträge der Forschungsübersicht (ECO-ARC-0044).
// Jeder Owner-Eintrag (Entscheidung, Freigabe, Widerruf, weiterer Schlüssel) trägt eine
// Passkey-Signatur von Thomas über genau seinen Payload; geprüft gegen
// kueper-research/research/releases/owner-keys.json. Freigabeanträge brauchen keine Signatur.
// Die Gültigkeit hängt an der Signatur, nicht an diesem Server: scheitert das Schreiben,
// wird der signierte Datensatz zurückgegeben und kann von jedem Agenten unverändert
// committet werden.

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

const REPO = "thomaspeterkueper/kueper-research";
const BRANCH = "main";
const KEYS_PATH = "research/releases/owner-keys.json";

type Json = any;

function berlin(d: Date): { compact: string; date: string; time: string } {
  const f = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Berlin", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  const p: Record<string, string> = {};
  for (const x of f.formatToParts(d)) p[x.type] = x.value;
  return { compact: `${p.year}${p.month}${p.day}`, date: `${p.day}.${p.month}.${p.year}`, time: `${p.hour}:${p.minute}` };
}

function nextSeq(names: string[], prefix: string): string {
  let max = 0;
  for (const n of names) {
    const m = n.match(new RegExp(`^${prefix}(\\d{3})\\.json$`));
    if (m) max = Math.max(max, parseInt(m[1], 10));
  }
  return `${prefix}${String(max + 1).padStart(3, "0")}`;
}

function str(v: unknown, max = 4000): string {
  return typeof v === "string" ? v.trim().slice(0, max) : "";
}

async function loadKeys(token: string, ref?: string): Promise<{ doc: Json; keys: OwnerKey[] }> {
  const f = await fileAt(REPO, KEYS_PATH, token, ref);
  if (!f.text) return { doc: { schema: "kres-owner-keys/0.1", keys: [] }, keys: [] };
  const doc = JSON.parse(f.text);
  return { doc, keys: Array.isArray(doc.keys) ? doc.keys : [] };
}

async function readJsonDir(dir: string, token: string, ref: string): Promise<Json[]> {
  const names = (await listDir(REPO, dir, token, ref)).filter((n) => n.endsWith(".json"));
  const out: Json[] = [];
  for (const n of names) {
    const f = await fileAt(REPO, `${dir}/${n}`, token, ref);
    if (f.text) {
      try {
        out.push(JSON.parse(f.text));
      } catch {
        /* ungültige Datei wird vom Prüfskript gemeldet */
      }
    }
  }
  return out;
}

function pretty(o: unknown): string {
  return JSON.stringify(o, null, 2) + "\n";
}

function fail(status: number, error: string, extra: Record<string, unknown> = {}) {
  return NextResponse.json({ ok: false, error, ...extra }, { status });
}

export async function POST(req: NextRequest) {
  if (!process.env.INTERNAL_ACCESS_TOKEN || req.headers.get("x-internal-token") !== process.env.INTERNAL_ACCESS_TOKEN) {
    return fail(401, "unauthorized");
  }
  const token = process.env.GH_TOKEN || process.env.KUEPER_BOT_TOKEN;
  if (!token) return fail(503, "Kein GitHub-Token in der Server-Umgebung.");

  let body: Json;
  try {
    body = await req.json();
  } catch {
    return fail(400, "Ungültiger Inhalt");
  }
  const action = String(body?.action || "");
  const now = new Date();
  const b = berlin(now);

  try {
    // ── Passkey hinterlegen ────────────────────────────────────────────────
    if (action === "register-key") {
      const spki = str(body.spki, 2000);
      const alg = Number(body.alg);
      const credentialId = str(body.credential_id, 1000);
      const rpId = str(body.rp_id, 200);
      const origin = str(body.origin, 300);
      const label = str(body.label, 80) || "Handy";
      if (!spki || !credentialId || ![-7, -257].includes(alg)) return fail(400, "Passkey-Daten unvollständig oder Algorithmus nicht unterstützt");
      if (origin !== req.headers.get("origin")) return fail(400, "Ursprung passt nicht");
      const keyId = keyIdFor(spki);
      let result: { commit: string; files: string[] } | null = null;
      let status: OwnerKey["status"] = "pending";
      result = await commitFiles(REPO, BRANCH, token, async (head) => {
        const { doc, keys } = await loadKeys(token, head);
        if (keys.some((k) => k.key_id === keyId)) throw new GitWriteError("Dieser Passkey ist schon hinterlegt", 409);
        const confirmed = keys.filter((k) => k.status === "confirmed");
        let addedWith: unknown = null;
        status = "pending";
        if (confirmed.length > 0) {
          const payload = body.add_with?.payload as AddKeyPayload | undefined;
          const ev = body.add_with?.evidence as OwnerEvidence | undefined;
          if (!payload || payload.kind !== "add-key" || payload.new_key_id !== keyId || payload.new_key_spki !== spki) {
            throw new GitWriteError("Weitere Passkeys müssen mit einem bestätigten Passkey bestätigt werden", 403);
          }
          const v = verifyOwnerEvidence(payload, ev as OwnerEvidence, keys);
          if (!v.ok) throw new GitWriteError(`Bestätigung ungültig: ${v.reason}`, 403);
          addedWith = { signed_payload: payload, owner_evidence: ev };
          status = "confirmed";
        }
        const entry: OwnerKey = {
          key_id: keyId,
          label,
          alg,
          spki,
          credential_id: credentialId,
          rp_id: rpId,
          origin,
          status,
          added_at: now.toISOString(),
          confirmed_by: status === "confirmed" ? `signiert mit ${String((addedWith as Json).owner_evidence.key_id)}` : null,
          added_with: addedWith,
        };
        const next = {
          schema: "kres-owner-keys/0.1",
          note:
            doc.note ||
            "Vertrauensanker für Owner-Einträge (ECO-ARC-0044, Freigaberegister §6). Erster Schlüssel gilt erst nach Bestätigung des Fingerabdrucks durch Thomas außerhalb von GitHub (status confirmed, Verweis auf D-Eintrag). Weitere Schlüssel nur mit Signatur eines bestätigten Schlüssels. Agenten ändern diese Datei nicht.",
          keys: [...keys, entry],
        };
        return {
          files: [{ path: KEYS_PATH, content: pretty(next) }],
          message: `Owner-Passkey ${keyId} (${label}) hinterlegt – ${status === "confirmed" ? "bestätigt durch Signatur" : "wartet auf Bestätigung des Fingerabdrucks"}\n\nEingetragen über /internal/research (ECO-ARC-0044).`,
        };
      });
      return NextResponse.json({ ok: true, key_id: keyId, status, commit: result.commit });
    }

    // ── Freigabeantrag (ohne Signatur) ────────────────────────────────────
    if (action === "create-request") {
      const r = body.request || {};
      const purpose = str(r.purpose, 40);
      if (!(PURPOSES as readonly string[]).includes(purpose)) return fail(400, "Unbekannter Zweck");
      const base = {
        artifact: str(r.artifact, 400),
        hash: str(r.hash, 120),
        target: str(r.target, 80),
        purpose,
        scope: (Array.isArray(r.scope) ? r.scope : String(r.scope || "").split(/\n|,/)).map((s: unknown) => str(s, 200)).filter(Boolean),
        rights: str(r.rights, 200) || "unbekannt",
        reason: str(r.reason, 2000),
        epistemic_status: str(r.epistemic_status, 200) || "unbekannt",
      };
      if (!base.artifact || !base.hash || !base.target || base.scope.length === 0 || !base.reason) return fail(400, "Artefakt, Version (Commit/DOI), Ziel, Umfang und Begründung sind Pflicht");
      let id = "";
      const res = await commitFiles(REPO, BRANCH, token, async (head) => {
        const names = await listDir(REPO, "research/releases/requests", token, head);
        const existing: ReleaseRequest[] = await readJsonDir("research/releases/requests", token, head);
        const decided = new Set((await readJsonDir("research/releases/decisions", token, head)).map((d: Json) => d?.signed_payload?.request_id));
        if (existing.some((e) => e.artifact === base.artifact && e.hash === base.hash && e.target === base.target && e.purpose === base.purpose && !e.withdrawn && !decided.has(e.id))) {
          throw new GitWriteError("Für dieses Artefakt, diese Version, dieses Ziel und diesen Zweck gibt es schon einen offenen Antrag", 409);
        }
        id = nextSeq(names, `KRES-REL-REQ-${b.compact}-`);
        const rec: ReleaseRequest = { id, kind: "release-request", created_at: now.toISOString(), created_by: "Thomas über /internal/research (Antrag, keine Freigabe)", ...base };
        return { files: [{ path: `research/releases/requests/${id}.json`, content: pretty(rec) }], message: `Freigabeantrag ${id}: ${base.target} / ${base.purpose}\n\nAngelegt über /internal/research. Ein Antrag ist keine Freigabe.` };
      });
      return NextResponse.json({ ok: true, id, commit: res.commit });
    }

    // ── Signierte Owner-Einträge ──────────────────────────────────────────
    const evidence = body.evidence as OwnerEvidence;
    if (!["decision", "release-decision", "release-revocation"].includes(action)) return fail(400, "Unbekannte Aktion");

    let assignedId = "";
    let record: SignedRecord<unknown> | null = null;
    try {
      const res = await commitFiles(REPO, BRANCH, token, async (head) => {
        const { keys } = await loadKeys(token, head);
        if (!keys.some((k) => k.status === "confirmed")) throw new GitWriteError("Noch kein bestätigter Passkey – zuerst Passkey einrichten und Fingerabdruck bestätigen", 403);

        if (action === "decision") {
          const p = body.payload as DecisionPayload;
          if (p?.kind !== "owner-decision" || !p.uuid || !str(p.title) || !str(p.decision)) throw new GitWriteError("Entscheidung unvollständig", 400);
          const v = verifyOwnerEvidence(p, evidence, keys);
          if (!v.ok) throw new GitWriteError(`Passkey-Bestätigung ungültig: ${v.reason}`, 403);
          const jsonNames = await listDir(REPO, "research/decisions", token, head);
          const existing = await readJsonDir("research/decisions", token, head);
          if (existing.some((e: Json) => e?.signed_payload?.uuid === p.uuid)) throw new GitWriteError("Dieser Eintrag ist schon gespeichert", 409);
          const md = await fileAt(REPO, "docs/DECISIONS.md", token, head);
          const text = md.text ?? "";
          let max = 0;
          for (const m of Array.from(text.matchAll(/^### D-(\d+)/gm))) max = Math.max(max, parseInt(m[1], 10));
          for (const n of jsonNames) {
            const m = n.match(/^D-(\d+)\.json$/);
            if (m) max = Math.max(max, parseInt(m[1], 10));
          }
          assignedId = `D-${String(max + 1).padStart(3, "0")}`;
          record = { id: assignedId, kind: "owner-decision", signed_payload: p, owner_evidence: evidence };
          const lines = [
            `### ${assignedId} · ${b.date} · ${p.title.replace(/\n/g, " ")}`,
            `- Entscheidung: ${p.decision.replace(/\n+/g, " ")}`,
            p.reason ? `- Begründung: ${p.reason.replace(/\n+/g, " ")}` : null,
            p.affects ? `- Betroffen: ${p.affects.replace(/\n+/g, " ")}` : null,
            p.follow_up ? `- Folgeaufgaben: ${p.follow_up.replace(/\n+/g, " ")}` : null,
            p.refs ? `- Bezug: ${p.refs.replace(/\n+/g, " ")}` : null,
            `- Quelle: über /internal/research eingetragen, ${b.date} ${b.time}. Nachweis: Passkey-Signatur von Thomas (Schlüssel \`${v.key.key_id}\`), Datensatz \`research/decisions/${assignedId}.json\`.`,
          ].filter(Boolean);
          const newMd = text.replace(/\s*$/, "\n") + "\n" + lines.join("\n") + "\n";
          return {
            files: [
              { path: `research/decisions/${assignedId}.json`, content: pretty(record) },
              { path: "docs/DECISIONS.md", content: newMd },
            ],
            message: `${assignedId}: ${p.title}\n\nOwner-Entscheidung über /internal/research, Passkey-Signatur ${v.key.key_id} (ECO-ARC-0044).`,
          };
        }

        if (action === "release-decision") {
          const p = body.payload as ReleaseDecisionPayload;
          if (p?.kind !== "release-decision" || !p.uuid || !["erteilt", "abgelehnt"].includes(p.decision)) throw new GitWriteError("Freigabeentscheidung unvollständig", 400);
          const v = verifyOwnerEvidence(p, evidence, keys);
          if (!v.ok) throw new GitWriteError(`Passkey-Bestätigung ungültig: ${v.reason}`, 403);
          const reqFile = await fileAt(REPO, `research/releases/requests/${p.request_id}.json`, token, head);
          if (!reqFile.text) throw new GitWriteError(`Antrag ${p.request_id} nicht gefunden`, 404);
          const rq = JSON.parse(reqFile.text) as ReleaseRequest;
          if (rq.withdrawn) throw new GitWriteError("Antrag wurde zurückgenommen", 409);
          if (rq.artifact !== p.artifact || rq.hash !== p.hash || rq.target !== p.target || rq.purpose !== p.purpose) throw new GitWriteError("Entscheidung passt nicht zum Antrag (Artefakt, Version, Ziel oder Zweck)", 400);
          if (p.decision === "erteilt" && p.scope.some((s) => !rq.scope.includes(s))) throw new GitWriteError("Umfang geht über den Antrag hinaus", 400);
          const names = await listDir(REPO, "research/releases/decisions", token, head);
          const existing = await readJsonDir("research/releases/decisions", token, head);
          if (existing.some((e: Json) => e?.signed_payload?.request_id === p.request_id)) throw new GitWriteError("Zu diesem Antrag gibt es schon eine Entscheidung", 409);
          if (existing.some((e: Json) => e?.signed_payload?.uuid === p.uuid)) throw new GitWriteError("Dieser Eintrag ist schon gespeichert", 409);
          assignedId = nextSeq(names, `KRES-REL-DEC-${b.compact}-`).replace(/\.json$/, "");
          record = { id: assignedId, kind: "release-decision", signed_payload: p, owner_evidence: evidence };
          return {
            files: [{ path: `research/releases/decisions/${assignedId}.json`, content: pretty(record) }],
            message: `${assignedId}: Freigabe ${p.decision} – ${p.target} / ${p.purpose}\n\nAntrag ${p.request_id}, Passkey-Signatur ${v.key.key_id} (ECO-ARC-0044).`,
          };
        }

        const p = body.payload as RevocationPayload;
        if (p?.kind !== "release-revocation" || !p.uuid || !p.decision_id || !str(p.reason)) throw new GitWriteError("Widerruf unvollständig", 400);
        const v = verifyOwnerEvidence(p, evidence, keys);
        if (!v.ok) throw new GitWriteError(`Passkey-Bestätigung ungültig: ${v.reason}`, 403);
        const dec = await fileAt(REPO, `research/releases/decisions/${p.decision_id}.json`, token, head);
        if (!dec.text) throw new GitWriteError(`Entscheidung ${p.decision_id} nicht gefunden`, 404);
        if (JSON.parse(dec.text)?.signed_payload?.decision !== "erteilt") throw new GitWriteError("Nur erteilte Freigaben können widerrufen werden", 400);
        const names = await listDir(REPO, "research/releases/revocations", token, head);
        const existing = await readJsonDir("research/releases/revocations", token, head);
        if (existing.some((e: Json) => e?.signed_payload?.decision_id === p.decision_id)) throw new GitWriteError("Diese Freigabe ist schon widerrufen", 409);
        assignedId = nextSeq(names, `KRES-REL-REV-${b.compact}-`).replace(/\.json$/, "");
        record = { id: assignedId, kind: "release-revocation", signed_payload: p, owner_evidence: evidence };
        return {
          files: [{ path: `research/releases/revocations/${assignedId}.json`, content: pretty(record) }],
          message: `${assignedId}: Widerruf von ${p.decision_id}\n\nPasskey-Signatur ${v.key.key_id} (ECO-ARC-0044).`,
        };
      });
      return NextResponse.json({ ok: true, id: assignedId, commit: res.commit });
    } catch (e) {
      if (e instanceof GitWriteError && record && e.status !== 409 && e.status !== 400) {
        // Signatur war gültig, nur das Schreiben scheiterte: Datensatz zur Übertragung zurückgeben.
        return fail(502, e.message, { record_for_manual_commit: record });
      }
      throw e;
    }
  } catch (e) {
    if (e instanceof GitWriteError) return fail(e.status >= 400 && e.status < 600 ? e.status : 500, e.message);
    return fail(500, e instanceof Error ? e.message : "Unbekannter Fehler");
  }
}
