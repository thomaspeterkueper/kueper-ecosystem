"use client";

import { useEffect, useMemo, useState, type CSSProperties } from "react";
import {
  PURPOSES,
  b64urlToBytes,
  bytesToB64url,
  challengeFor,
  keyFingerprint,
  payloadLines,
  type AddKeyPayload,
  type DecisionPayload,
  type EffectiveRelease,
  type OwnerEvidence,
  type ReleaseDecisionPayload,
  type ReleaseRequest,
  type RevocationPayload,
} from "./owner-shared";

export type OwnerKeyView = { key_id: string; label: string; status: string; credential_id: string; rp_id: string; origin: string; added_at: string; confirmed_by: string | null };
type CheckedRecord = { id: string; signed_payload: Record<string, any>; check: { valid: boolean; reason?: string } };
export type OwnerData = {
  owner_keys: OwnerKeyView[];
  releases: { requests: ReleaseRequest[]; decisions: CheckedRecord[]; revocations: CheckedRecord[]; effective: EffectiveRelease[] };
};
export type Prefill = { title: string; refs: string } | null;

type Tab = "decision" | "request" | "release" | "revoke";
type Pending = { action: "decision" | "release-decision" | "release-revocation"; payload: Record<string, any>; label: string };

const uuid = () => (globalThis.crypto as Crypto).randomUUID();

async function signWithPasskey(payload: unknown, keys: OwnerKeyView[]): Promise<OwnerEvidence> {
  const host = window.location.hostname;
  const usable = keys.filter((k) => k.status === "confirmed" && k.rp_id === host);
  if (usable.length === 0) throw new Error(`Für ${host} ist kein bestätigter Passkey hinterlegt. Bitte die Seite über ${keys.find((k) => k.status === "confirmed")?.rp_id ?? "die eingerichtete Adresse"} öffnen.`);
  const cred = (await navigator.credentials.get({
    publicKey: {
      challenge: (await challengeFor(payload)) as unknown as BufferSource,
      rpId: host,
      allowCredentials: usable.map((k) => ({ type: "public-key" as const, id: b64urlToBytes(k.credential_id) as unknown as BufferSource, transports: ["hybrid", "internal", "usb", "nfc", "ble"] as AuthenticatorTransport[] })),
      userVerification: "required",
      timeout: 180000,
    },
  })) as PublicKeyCredential | null;
  if (!cred) throw new Error("Bestätigung abgebrochen");
  const r = cred.response as AuthenticatorAssertionResponse;
  const credId = bytesToB64url(new Uint8Array(cred.rawId));
  const key = usable.find((k) => k.credential_id === credId);
  if (!key) throw new Error("Unbekannter Passkey verwendet");
  return {
    method: "webauthn",
    key_id: key.key_id,
    authenticator_data: bytesToB64url(new Uint8Array(r.authenticatorData)),
    client_data_json: bytesToB64url(new Uint8Array(r.clientDataJSON)),
    signature: bytesToB64url(new Uint8Array(r.signature)),
  };
}

export default function OwnerPanel({ data, token, reload, prefill }: { data: OwnerData; token: string; reload: () => void; prefill: Prefill }) {
  const keys = data.owner_keys;
  const confirmed = keys.filter((k) => k.status === "confirmed");
  const pendingKeys = keys.filter((k) => k.status === "pending");
  const [tab, setTab] = useState<Tab>("decision");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: "ok" | "err"; text: string; manual?: unknown } | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);

  // Entscheidung
  const [dTitle, setDTitle] = useState("");
  const [dDecision, setDDecision] = useState("");
  const [dReason, setDReason] = useState("");
  const [dAffects, setDAffects] = useState("");
  const [dFollow, setDFollow] = useState("");
  const [dRefs, setDRefs] = useState("");
  useEffect(() => {
    if (prefill) {
      setTab("decision");
      setDTitle(prefill.title);
      setDRefs(prefill.refs);
    }
  }, [prefill]);

  // Antrag
  const [rq, setRq] = useState({ artifact: "", hash: "", target: "", purpose: "noxia-research", scope: "", epistemic_status: "", rights: "", reason: "" });

  // Freigabeentscheidung
  const decidedReq = useMemo(() => new Set(data.releases.decisions.map((d) => d.signed_payload.request_id)), [data]);
  const openRequests = data.releases.requests.filter((r) => !decidedReq.has(r.id) && !r.withdrawn);
  const [relReqId, setRelReqId] = useState("");
  const relReq = openRequests.find((r) => r.id === relReqId) ?? null;
  const [relDecision, setRelDecision] = useState<"erteilt" | "abgelehnt">("erteilt");
  const [relScope, setRelScope] = useState<string[]>([]);
  const [relExpires, setRelExpires] = useState("");
  const [relNote, setRelNote] = useState("");
  const [relRights, setRelRights] = useState("");
  const [relEpi, setRelEpi] = useState("");
  useEffect(() => {
    setRelScope(relReq?.scope ?? []);
    setRelRights(relReq?.rights ?? "");
    setRelEpi(relReq ? (typeof relReq.epistemic_status === "string" ? relReq.epistemic_status : relReq.epistemic_status?.value ?? "") : "");
  }, [relReqId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Widerruf
  const revocable = data.releases.decisions.filter(
    (d) => d.check.valid && d.signed_payload.decision === "erteilt" && !data.releases.revocations.some((r) => r.check.valid && r.signed_payload.decision_id === d.id)
  );
  const [revId, setRevId] = useState("");
  const [revReason, setRevReason] = useState("");
  const [revConsumers, setRevConsumers] = useState("");

  async function post(body: Record<string, unknown>) {
    const res = await fetch("/api/internal/research/owner", { method: "POST", headers: { "Content-Type": "application/json", "x-internal-token": token }, body: JSON.stringify(body) });
    const json = await res.json().catch(() => ({}));
    return { ok: res.ok && json.ok, json };
  }

  async function registerKey() {
    setBusy(true);
    setMsg(null);
    try {
      const host = window.location.hostname;
      const cred = (await navigator.credentials.create({
        publicKey: {
          rp: { name: "KUEPER Research", id: host },
          user: { id: new TextEncoder().encode("thomas-kueper-owner"), name: "thomas", displayName: "Thomas Küper" },
          challenge: crypto.getRandomValues(new Uint8Array(32)),
          pubKeyCredParams: [
            { type: "public-key", alg: -7 },
            { type: "public-key", alg: -257 },
          ],
          authenticatorSelection: { residentKey: "preferred", userVerification: "required" },
          attestation: "none",
          timeout: 180000,
        },
      })) as PublicKeyCredential | null;
      if (!cred) throw new Error("Einrichtung abgebrochen");
      const resp = cred.response as AuthenticatorAttestationResponse;
      const pk = resp.getPublicKey?.();
      if (!pk) throw new Error("Dieser Browser gibt den öffentlichen Schlüssel nicht heraus – bitte aktuellen Chrome, Safari oder Edge verwenden.");
      const spki = bytesToB64url(new Uint8Array(pk));
      const alg = resp.getPublicKeyAlgorithm();
      const fp = await keyFingerprint(spki);
      const label = window.prompt("Name für diesen Passkey (z. B. „iPhone Thomas“)", "Handy") || "Handy";
      const body: Record<string, unknown> = { action: "register-key", spki, alg, credential_id: bytesToB64url(new Uint8Array(cred.rawId)), rp_id: host, origin: window.location.origin, label };
      if (confirmed.length > 0) {
        const payload: AddKeyPayload = { kind: "add-key", uuid: uuid(), created_at: new Date().toISOString(), new_key_id: fp, new_key_spki: spki, label };
        window.alert("Jetzt den neuen Passkey mit einem bereits bestätigten Passkey bestätigen.");
        body.add_with = { payload, evidence: await signWithPasskey(payload, keys) };
      }
      const { ok, json } = await post(body);
      if (!ok) throw new Error(json.error || "Speichern fehlgeschlagen");
      setMsg({
        kind: "ok",
        text:
          json.status === "confirmed"
            ? `Passkey ${fp} hinterlegt und bestätigt.`
            : `Passkey hinterlegt. Fingerabdruck: ${fp}. Bitte diesen Fingerabdruck Claude im Chat nennen – erst nach dieser Bestätigung außerhalb von GitHub gilt der Passkey.`,
      });
      reload();
    } catch (e) {
      setMsg({ kind: "err", text: e instanceof Error ? e.message : String(e) });
    } finally {
      setBusy(false);
    }
  }

  function prepare(): Pending | null {
    const now = new Date().toISOString();
    if (tab === "decision") {
      if (!dTitle.trim() || !dDecision.trim()) {
        setMsg({ kind: "err", text: "Titel und Entscheidung sind Pflicht." });
        return null;
      }
      const payload: DecisionPayload = { kind: "owner-decision", uuid: uuid(), created_at: now, title: dTitle.trim(), decision: dDecision.trim(), reason: dReason.trim(), affects: dAffects.trim(), follow_up: dFollow.trim(), refs: dRefs.trim() };
      return { action: "decision", payload, label: "Entscheidung" };
    }
    if (tab === "release") {
      if (!relReq) {
        setMsg({ kind: "err", text: "Bitte einen offenen Antrag wählen." });
        return null;
      }
      const payload: ReleaseDecisionPayload = {
        kind: "release-decision",
        uuid: uuid(),
        decided_at: now,
        request_id: relReq.id,
        artifact: relReq.artifact,
        hash: relReq.hash,
        target: relReq.target,
        purpose: relReq.purpose,
        decision: relDecision,
        scope: relDecision === "erteilt" ? relScope : [],
        epistemic_status: relEpi.trim() || "unbekannt",
        rights: relRights.trim() || "unbekannt",
        expires: relExpires ? new Date(relExpires + "T23:59:59").toISOString() : null,
        note: relNote.trim(),
        approver: "Thomas Küper",
      };
      if (relDecision === "erteilt" && payload.scope.length === 0) {
        setMsg({ kind: "err", text: "Für eine Freigabe mindestens einen Umfang wählen." });
        return null;
      }
      return { action: "release-decision", payload, label: relDecision === "erteilt" ? "Freigabe erteilen" : "Freigabe ablehnen" };
    }
    if (tab === "revoke") {
      if (!revId || !revReason.trim()) {
        setMsg({ kind: "err", text: "Freigabe und Grund sind Pflicht." });
        return null;
      }
      const payload: RevocationPayload = { kind: "release-revocation", uuid: uuid(), revoked_at: now, decision_id: revId, reason: revReason.trim(), consumers: revConsumers.trim() || "unbekannt", approver: "Thomas Küper" };
      return { action: "release-revocation", payload, label: "Freigabe widerrufen" };
    }
    return null;
  }

  async function confirmAndSend() {
    if (!pending) return;
    setBusy(true);
    setMsg(null);
    try {
      const evidence = await signWithPasskey(pending.payload, keys);
      const { ok, json } = await post({ action: pending.action, payload: pending.payload, evidence });
      if (!ok) {
        setMsg({ kind: "err", text: json.error || "Speichern fehlgeschlagen", manual: json.record_for_manual_commit });
        return;
      }
      setMsg({ kind: "ok", text: `Gespeichert als ${json.id} (Commit ${String(json.commit).slice(0, 7)}).` });
      setPending(null);
      if (pending.action === "decision") {
        setDTitle(""); setDDecision(""); setDReason(""); setDAffects(""); setDFollow(""); setDRefs("");
      }
      reload();
    } catch (e) {
      setMsg({ kind: "err", text: e instanceof Error ? e.message : String(e) });
    } finally {
      setBusy(false);
    }
  }

  async function createRequest() {
    setBusy(true);
    setMsg(null);
    try {
      const { ok, json } = await post({ action: "create-request", request: { ...rq, scope: rq.scope.split("\n").map((s) => s.trim()).filter(Boolean) } });
      if (!ok) throw new Error(json.error || "Speichern fehlgeschlagen");
      setMsg({ kind: "ok", text: `Antrag ${json.id} angelegt. Entscheiden kannst du ihn unter „Freigabe entscheiden“.` });
      setRq({ artifact: "", hash: "", target: "", purpose: rq.purpose, scope: "", epistemic_status: "", rights: "", reason: "" });
      reload();
    } catch (e) {
      setMsg({ kind: "err", text: e instanceof Error ? e.message : String(e) });
    } finally {
      setBusy(false);
    }
  }

  const canSign = confirmed.length > 0;

  return (
    <div>
      <div style={s.box}>
        <div style={s.label}>Passkey</div>
        {keys.length === 0 && <p style={s.text}>Noch kein Passkey hinterlegt. Einmal einrichten – am besten direkt am Handy oder am Rechner per QR-Code mit dem Handy.</p>}
        {keys.map((k) => (
          <p key={k.key_id} style={s.text}>
            <code style={s.code}>{k.key_id}</code> · {k.label} · {k.status === "confirmed" ? "bestätigt" : k.status === "pending" ? "wartet auf Bestätigung im Chat" : k.status} · {k.rp_id}
          </p>
        ))}
        {pendingKeys.length > 0 && confirmed.length === 0 && <p style={s.hint}>Nenne Claude im Chat den Fingerabdruck oben. Erst danach kannst du Entscheidungen und Freigaben signieren.</p>}
        <button type="button" style={s.button} disabled={busy} onClick={registerKey}>{keys.length === 0 ? "Passkey einrichten" : "Weiteren Passkey hinzufügen"}</button>
      </div>

      <div style={s.tabs}>
        {([["decision", "Entscheidung"], ["request", "Freigabeantrag"], ["release", "Freigabe entscheiden"], ["revoke", "Widerruf"]] as [Tab, string][]).map(([t, l]) => (
          <button key={t} type="button" onClick={() => { setTab(t); setPending(null); setMsg(null); }} style={{ ...s.tab, ...(tab === t ? s.tabOn : {}) }}>{l}</button>
        ))}
      </div>

      <div style={s.box}>
        {tab === "decision" && (
          <>
            <Field label="Titel" value={dTitle} onChange={setDTitle} />
            <Field label="Entscheidung" value={dDecision} onChange={setDDecision} area />
            <Field label="Begründung (optional)" value={dReason} onChange={setDReason} area />
            <Field label="Betroffen (Repos/Projekte)" value={dAffects} onChange={setDAffects} />
            <Field label="Folgeaufgaben (optional)" value={dFollow} onChange={setDFollow} />
            <Field label="Bezug (PR, Antrag, Frage)" value={dRefs} onChange={setDRefs} />
          </>
        )}
        {tab === "request" && (
          <>
            <p style={s.hint}>Ein Antrag ist keine Freigabe und braucht keinen Passkey. Je Artefakt, Version, Ziel und Zweck nur ein offener Antrag.</p>
            <Field label="Artefakt (Repo:Pfad, DOI oder Datei-ID)" value={rq.artifact} onChange={(v) => setRq({ ...rq, artifact: v })} />
            <Field label="Version (Commit, Blob-SHA oder DOI-Version)" value={rq.hash} onChange={(v) => setRq({ ...rq, hash: v })} />
            <Field label="Zielsystem (z. B. noxiagame, solarsciencefoundation)" value={rq.target} onChange={(v) => setRq({ ...rq, target: v })} />
            <label style={s.label}>Zweck</label>
            <select value={rq.purpose} onChange={(e) => setRq({ ...rq, purpose: e.target.value })} style={s.input}>
              {PURPOSES.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <Field label="Umfang (eine Zeile je Abschnitt/Feld)" value={rq.scope} onChange={(v) => setRq({ ...rq, scope: v })} area />
            <Field label="Erkenntnisstand (z. B. Hypothese, repliziert)" value={rq.epistemic_status} onChange={(v) => setRq({ ...rq, epistemic_status: v })} />
            <Field label="Rechte (eigen, Lizenz, privat, unbekannt)" value={rq.rights} onChange={(v) => setRq({ ...rq, rights: v })} />
            <Field label="Begründung" value={rq.reason} onChange={(v) => setRq({ ...rq, reason: v })} area />
            <button type="button" style={s.button} disabled={busy} onClick={createRequest}>Antrag anlegen</button>
          </>
        )}
        {tab === "release" && (
          <>
            {openRequests.length === 0 ? (
              <p style={s.text}>Keine offenen Freigabeanträge.</p>
            ) : (
              <>
                <label style={s.label}>Antrag</label>
                <select value={relReqId} onChange={(e) => setRelReqId(e.target.value)} style={s.input}>
                  <option value="">– wählen –</option>
                  {openRequests.map((r) => <option key={r.id} value={r.id}>{r.id} · {r.target} · {r.purpose}</option>)}
                </select>
                {relReq && (
                  <>
                    <p style={s.text}><strong>{relReq.artifact}</strong> @ <code style={s.code}>{relReq.hash}</code><br />{relReq.reason}</p>
                    <label style={s.label}>Entscheidung</label>
                    <select value={relDecision} onChange={(e) => setRelDecision(e.target.value as "erteilt" | "abgelehnt")} style={s.input}>
                      <option value="erteilt">erteilen</option>
                      <option value="abgelehnt">ablehnen</option>
                    </select>
                    {relDecision === "erteilt" && (
                      <>
                        <label style={s.label}>Freigegebener Umfang</label>
                        {relReq.scope.map((sc) => (
                          <label key={sc} style={s.check}>
                            <input type="checkbox" checked={relScope.includes(sc)} onChange={(e) => setRelScope(e.target.checked ? [...relScope, sc] : relScope.filter((x) => x !== sc))} /> {sc}
                          </label>
                        ))}
                        <label style={s.label}>Läuft ab am (optional)</label>
                        <input type="date" value={relExpires} onChange={(e) => setRelExpires(e.target.value)} style={s.input} />
                      </>
                    )}
                    <Field label="Erkenntnisstand zum Entscheidungszeitpunkt" value={relEpi} onChange={setRelEpi} />
                    <Field label="Rechte (unbekannt blockiert externe Zwecke)" value={relRights} onChange={setRelRights} />
                    <Field label="Anmerkung (optional)" value={relNote} onChange={setRelNote} area />
                  </>
                )}
              </>
            )}
          </>
        )}
        {tab === "revoke" && (
          <>
            {revocable.length === 0 ? (
              <p style={s.text}>Keine wirksamen Freigaben, die widerrufen werden könnten.</p>
            ) : (
              <>
                <label style={s.label}>Freigabe</label>
                <select value={revId} onChange={(e) => setRevId(e.target.value)} style={s.input}>
                  <option value="">– wählen –</option>
                  {revocable.map((d) => <option key={d.id} value={d.id}>{d.id} · {d.signed_payload.target} · {d.signed_payload.purpose}</option>)}
                </select>
                <Field label="Grund" value={revReason} onChange={setRevReason} area />
                <Field label="Betroffene Konsumenten (soweit bekannt)" value={revConsumers} onChange={setRevConsumers} />
              </>
            )}
          </>
        )}

        {tab !== "request" && !pending && (
          <button
            type="button"
            style={{ ...s.button, opacity: canSign ? 1 : 0.5 }}
            disabled={busy || !canSign}
            onClick={() => {
              setMsg(null);
              const p = prepare();
              if (p) setPending(p);
            }}
          >
            Prüfen und bestätigen …
          </button>
        )}
        {tab !== "request" && !canSign && <p style={s.hint}>Signieren ist erst nach Einrichtung und Bestätigung eines Passkeys möglich.</p>}

        {pending && (
          <div style={s.confirm}>
            <div style={s.label}>Du bestätigst mit deinem Passkey genau diesen Wortlaut – {pending.label}:</div>
            <ul style={s.list}>{payloadLines(pending.payload).map((l) => <li key={l}>{l}</li>)}</ul>
            <button type="button" style={s.button} disabled={busy} onClick={confirmAndSend}>{busy ? "Warte auf Passkey …" : "Mit Passkey bestätigen"}</button>
            <button type="button" style={s.secondary} disabled={busy} onClick={() => setPending(null)}>Ändern</button>
            <p style={s.hint}>Am Rechner erscheint ein QR-Code: mit dem Handy scannen und dort bestätigen.</p>
          </div>
        )}
      </div>

      {msg && (
        <div style={{ ...s.box, borderLeftColor: msg.kind === "ok" ? "#7fae7f" : "#c77" }}>
          <p style={{ ...s.text, color: msg.kind === "ok" ? "#b9d9b9" : "#e2a0a0" }}>{msg.text}</p>
          {msg.manual != null && (
            <>
              <p style={s.hint}>Die Signatur ist gültig, nur das Speichern schlug fehl. Diesen Datensatz unverändert an Claude geben – er bleibt gültig, egal wer ihn einträgt:</p>
              <textarea readOnly value={JSON.stringify(msg.manual, null, 2)} style={{ ...s.input, height: 160, fontFamily: "monospace", fontSize: "0.7rem" }} />
            </>
          )}
        </div>
      )}
    </div>
  );
}

function Field({ label, value, onChange, area }: { label: string; value: string; onChange: (v: string) => void; area?: boolean }) {
  return (
    <>
      <label style={s.label}>{label}</label>
      {area ? <textarea value={value} onChange={(e) => onChange(e.target.value)} style={{ ...s.input, minHeight: 70 }} /> : <input value={value} onChange={(e) => onChange(e.target.value)} style={s.input} />}
    </>
  );
}

const s: Record<string, CSSProperties> = {
  box: { background: "#0c1119", border: "1px solid #1e2733", borderLeft: "3px solid #cba25f", borderRadius: "3px", padding: "0.8rem 1rem", marginBottom: "0.7rem" },
  label: { display: "block", fontFamily: "Lato, sans-serif", fontSize: "0.66rem", letterSpacing: "0.08em", textTransform: "uppercase", color: "#cba25f", margin: "0.7rem 0 0.25rem" },
  text: { fontSize: "0.82rem", color: "#c9ced6", margin: "0.35rem 0", lineHeight: 1.5 },
  hint: { fontSize: "0.74rem", color: "#7b8494", margin: "0.4rem 0", lineHeight: 1.5 },
  code: { fontFamily: "monospace", color: "#d8b66f" },
  input: { width: "100%", boxSizing: "border-box", background: "#05070c", border: "1px solid #2a3544", color: "#d8dbe0", padding: "0.5rem 0.6rem", borderRadius: "2px", fontFamily: "Lora, serif", fontSize: "0.85rem" },
  button: { marginTop: "0.8rem", background: "#cba25f", border: "none", color: "#05070c", padding: "0.55rem 1.1rem", borderRadius: "2px", fontFamily: "Lato, sans-serif", fontWeight: 700, cursor: "pointer" },
  secondary: { marginTop: "0.8rem", marginLeft: "0.5rem", background: "#111925", border: "1px solid #2a3544", color: "#d8dbe0", padding: "0.5rem 1rem", borderRadius: "2px", fontFamily: "Lato, sans-serif", cursor: "pointer" },
  tabs: { display: "flex", flexWrap: "wrap", gap: "0.4rem", margin: "0.4rem 0 0.6rem" },
  tab: { background: "#111925", border: "1px solid #2a3544", color: "#9aa3b2", padding: "0.4rem 0.8rem", borderRadius: "2px", fontFamily: "Lato, sans-serif", fontSize: "0.72rem", cursor: "pointer" },
  tabOn: { background: "#22314a", color: "#f2ede1", borderColor: "#cba25f" },
  confirm: { marginTop: "0.9rem", padding: "0.7rem 0.9rem", border: "1px dashed #cba25f", borderRadius: "3px", background: "#0a0e15" },
  list: { margin: "0.4rem 0", paddingLeft: "1.1rem", color: "#e4e6ea", fontSize: "0.8rem", lineHeight: 1.6, wordBreak: "break-word" },
  check: { display: "block", fontSize: "0.82rem", color: "#c9ced6", margin: "0.2rem 0" },
};
