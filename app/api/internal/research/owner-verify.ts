// Server-only: Prüfung von WebAuthn-Signaturen gegen die im Repo verankerten Owner-Schlüssel
// (ECO-ARC-0044). Gleiche Regeln wie kueper-research/tools/check_owner_records.py.
import { createHash, createPublicKey, verify as cryptoVerify } from "node:crypto";
import { b64urlToBytes, canonicalJson, type OwnerEvidence } from "../../../internal/research/owner-shared";

export type OwnerKey = {
  key_id: string;
  label: string;
  alg: number; // COSE: -7 ES256, -257 RS256
  spki: string; // base64url DER
  credential_id: string; // base64url
  rp_id: string;
  origin: string;
  status: "pending" | "confirmed" | "revoked";
  added_at: string;
  confirmed_by?: string | null;
  added_with?: unknown;
};

export type VerifyResult = { ok: true; key: OwnerKey } | { ok: false; reason: string };

function sha256(buf: Uint8Array | Buffer): Buffer {
  return createHash("sha256").update(buf).digest();
}

/** Prüft eine Passkey-Bestätigung über einen Payload. Nur Schlüssel mit status=confirmed zählen,
 * außer allowPending (für das Hinzufügen weiterer Schlüssel ist das nie erlaubt). */
export function verifyOwnerEvidence(payload: unknown, ev: OwnerEvidence, keys: OwnerKey[], opts: { allowPending?: boolean } = {}): VerifyResult {
  if (!ev || ev.method !== "webauthn") return { ok: false, reason: "Nachweis fehlt oder falsche Methode" };
  const key = keys.find((k) => k.key_id === ev.key_id);
  if (!key) return { ok: false, reason: "Schlüssel nicht im Vertrauensanker" };
  if (key.status !== "confirmed" && !(opts.allowPending && key.status === "pending")) {
    return { ok: false, reason: `Schlüssel ${key.key_id} ist ${key.status}` };
  }
  let client: { type?: string; challenge?: string; origin?: string };
  const clientBytes = Buffer.from(b64urlToBytes(ev.client_data_json));
  try {
    client = JSON.parse(clientBytes.toString("utf-8"));
  } catch {
    return { ok: false, reason: "clientDataJSON unlesbar" };
  }
  if (client.type !== "webauthn.get") return { ok: false, reason: "falscher clientData-Typ" };
  if (client.origin !== key.origin) return { ok: false, reason: `Ursprung ${client.origin} passt nicht zu ${key.origin}` };
  const expected = Buffer.from(sha256(Buffer.from(canonicalJson(payload), "utf-8"))).toString("base64url");
  if (client.challenge !== expected) return { ok: false, reason: "Signatur gehört zu einem anderen Wortlaut" };
  const auth = Buffer.from(b64urlToBytes(ev.authenticator_data));
  if (auth.length < 37) return { ok: false, reason: "authenticatorData zu kurz" };
  if (!auth.subarray(0, 32).equals(sha256(Buffer.from(key.rp_id, "utf-8")))) return { ok: false, reason: "rpId passt nicht" };
  const flags = auth[32];
  if (!(flags & 0x01)) return { ok: false, reason: "keine Nutzerpräsenz" };
  if (!(flags & 0x04)) return { ok: false, reason: "keine Nutzerverifizierung (Face ID/Fingerabdruck/PIN)" };
  const signed = Buffer.concat([auth, sha256(clientBytes)]);
  const pub = createPublicKey({ key: Buffer.from(b64urlToBytes(key.spki)), format: "der", type: "spki" });
  const sig = Buffer.from(b64urlToBytes(ev.signature));
  let good = false;
  if (key.alg === -7) good = cryptoVerify("sha256", signed, { key: pub, dsaEncoding: "der" }, sig);
  else if (key.alg === -257) good = cryptoVerify("sha256", signed, pub, sig);
  else return { ok: false, reason: `Algorithmus ${key.alg} nicht unterstützt` };
  return good ? { ok: true, key } : { ok: false, reason: "Signatur ungültig" };
}

export function keyIdFor(spkiB64url: string): string {
  return sha256(Buffer.from(b64urlToBytes(spkiB64url))).subarray(0, 8).toString("hex");
}
