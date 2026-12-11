// Gemeinsame Logik für Owner-Einträge (ECO-ARC-0044): Kanonisierung, Base64url,
// Challenge-Berechnung und Ableitung des Freigabestatus. Läuft im Browser und in Node
// (nutzt nur globalThis.crypto.subtle, atob/btoa, TextEncoder).
//
// Prinzip: Thomas signiert mit seinem Passkey (WebAuthn) genau den kanonischen
// Payload eines Eintrags. Challenge = SHA-256(kanonisches JSON des Payloads).
// Gültigkeit hängt nur an der Signatur und dem im Repo verankerten öffentlichen
// Schlüssel (kueper-research/research/releases/owner-keys.json), nicht daran, wer
// den Eintrag committet.

export const PURPOSES = [
  'experiment',
  'ssf-education',
  'publikation',
  'noxia-institution',
  'noxia-research',
  'noxia-inspiration',
  'noxia-gameplay',
  'fiction',
] as const
export type Purpose = (typeof PURPOSES)[number]

export type OwnerEvidence = {
  method: 'webauthn'
  key_id: string
  authenticator_data: string
  client_data_json: string
  signature: string
}

export type SignedRecord<P> = { id: string; kind: string; signed_payload: P; owner_evidence: OwnerEvidence }

export type DecisionPayload = {
  kind: 'owner-decision'
  uuid: string
  created_at: string
  title: string
  decision: string
  reason: string
  affects: string
  follow_up: string
  refs: string
}

export type ReleaseDecisionPayload = {
  kind: 'release-decision'
  uuid: string
  decided_at: string
  request_id: string
  artifact: string
  hash: string
  target: string
  purpose: string
  decision: 'erteilt' | 'abgelehnt'
  scope: string[]
  epistemic_status: string
  rights: string
  expires: string | null
  note: string
  approver: 'Thomas Küper'
}

export type RevocationPayload = {
  kind: 'release-revocation'
  uuid: string
  revoked_at: string
  decision_id: string
  reason: string
  consumers: string
  approver: 'Thomas Küper'
}

export type AddKeyPayload = {
  kind: 'add-key'
  uuid: string
  created_at: string
  new_key_id: string
  new_key_spki: string
  label: string
}

export type ReleaseRequest = {
  id: string
  kind: 'release-request'
  created_at: string
  created_by: string
  artifact: string
  hash: string
  target: string
  purpose: string
  scope: string[]
  epistemic_status: { value: string; anchor: string } | string
  review_status?: { value: string; anchor: string } | string
  rights: string
  reason: string
  withdrawn?: { at: string; reason: string } | null
}

/** Kanonisches JSON: Objektschlüssel sortiert, keine Leerzeichen. Entspricht Python
 * json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False). */
export function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== 'object') {
    if (typeof value === 'number' && !Number.isInteger(value)) throw new Error('Nur ganze Zahlen im signierten Payload')
    return JSON.stringify(value)
  }
  if (Array.isArray(value)) return '[' + value.map((v) => canonicalJson(v)).join(',') + ']'
  const obj = value as Record<string, unknown>
  const keys = Object.keys(obj).filter((k) => obj[k] !== undefined).sort()
  return '{' + keys.map((k) => JSON.stringify(k) + ':' + canonicalJson(obj[k])).join(',') + '}'
}

export function bytesToB64url(bytes: Uint8Array): string {
  let s = ''
  for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i])
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

export function b64urlToBytes(s: string): Uint8Array {
  const b64 = s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)
  const bin = atob(b64)
  const out = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i)
  return out
}

export async function sha256(bytes: Uint8Array): Promise<Uint8Array> {
  return new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256', bytes as unknown as ArrayBuffer))
}

/** Challenge für die Passkey-Bestätigung: SHA-256 über das kanonische JSON. */
export async function challengeFor(payload: unknown): Promise<Uint8Array> {
  return sha256(new TextEncoder().encode(canonicalJson(payload)))
}

/** Kurzer Fingerabdruck eines öffentlichen Schlüssels (SPKI, base64url): SHA-256, hex, 16 Zeichen. */
export async function keyFingerprint(spkiB64url: string): Promise<string> {
  const h = await sha256(b64urlToBytes(spkiB64url))
  return Array.from(h.slice(0, 8)).map((b) => b.toString(16).padStart(2, '0')).join('')
}

export type EffectiveRelease = {
  artifact: string
  hash: string
  target: string
  purpose: string
  status: 'keine' | 'beantragt' | 'erteilt' | 'abgelehnt' | 'abgelaufen' | 'widerrufen'
  request_ids: string[]
  decision_id: string | null
}

/** Freigabestatus je Tupel nach Freigaberegister §5 (nur gültige, signaturgeprüfte Datensätze übergeben). */
export function effectiveReleases(
  requests: ReleaseRequest[],
  decisions: SignedRecord<ReleaseDecisionPayload>[],
  revocations: SignedRecord<RevocationPayload>[],
  now: Date
): EffectiveRelease[] {
  const key = (a: { artifact: string; hash: string; target: string; purpose: string }) => [a.artifact, a.hash, a.target, a.purpose].join('\u0000')
  const decByReq = new Map<string, SignedRecord<ReleaseDecisionPayload>>()
  for (const d of decisions) if (!decByReq.has(d.signed_payload.request_id)) decByReq.set(d.signed_payload.request_id, d)
  const revByDec = new Set(revocations.map((r) => r.signed_payload.decision_id))
  const groups = new Map<string, ReleaseRequest[]>()
  for (const r of requests) {
    const k = key(r)
    groups.set(k, [...(groups.get(k) ?? []), r])
  }
  const out: EffectiveRelease[] = []
  for (const reqs of Array.from(groups.values())) {
    const sorted = [...reqs].sort((a, b) => a.created_at.localeCompare(b.created_at))
    const decided = sorted
      .map((r) => decByReq.get(r.id))
      .filter((d): d is SignedRecord<ReleaseDecisionPayload> => Boolean(d))
      .sort((a, b) => a.signed_payload.decided_at.localeCompare(b.signed_payload.decided_at))
    const latest = decided[decided.length - 1] ?? null
    const openReq = sorted.some((r) => !decByReq.has(r.id) && !r.withdrawn)
    let status: EffectiveRelease['status'] = 'keine'
    if (latest && latest.signed_payload.decision === 'erteilt') {
      if (revByDec.has(latest.id)) status = 'widerrufen'
      else if (latest.signed_payload.expires && new Date(latest.signed_payload.expires) < now) status = 'abgelaufen'
      else status = 'erteilt'
    } else if (latest && latest.signed_payload.decision === 'abgelehnt' && !openReq) status = 'abgelehnt'
    else if (openReq) status = 'beantragt'
    if (status === 'widerrufen' || status === 'abgelaufen') {
      if (openReq) status = 'beantragt'
    }
    const r0 = sorted[0]
    out.push({ artifact: r0.artifact, hash: r0.hash, target: r0.target, purpose: r0.purpose, status, request_ids: sorted.map((r) => r.id), decision_id: latest?.id ?? null })
  }
  return out
}

/** Für die Anzeige vor der Bestätigung: der Payload als lesbare Zeilen. */
const LABELS: Record<string, string> = {
  created_at: 'Zeitpunkt', decided_at: 'Zeitpunkt', revoked_at: 'Zeitpunkt', title: 'Titel', decision: 'Entscheidung',
  reason: 'Begründung', affects: 'Betroffen', follow_up: 'Folgeaufgaben', refs: 'Bezug', request_id: 'Antrag',
  artifact: 'Artefakt', hash: 'Version', target: 'Ziel', purpose: 'Zweck', scope: 'Umfang', epistemic_status: 'Erkenntnisstand',
  rights: 'Rechte', expires: 'Läuft ab', note: 'Anmerkung', approver: 'Entscheider', decision_id: 'Freigabe', consumers: 'Konsumenten',
  new_key_id: 'Neuer Schlüssel', label: 'Bezeichnung',
}

export function payloadLines(payload: Record<string, unknown>): string[] {
  return Object.keys(payload)
    .filter((k) => !['uuid', 'kind', 'new_key_spki'].includes(k))
    .map((k) => {
      const v = payload[k]
      const text = Array.isArray(v) ? v.join(', ') : v === null || v === '' || v === undefined ? '–' : String(v)
      return `${LABELS[k] ?? k}: ${text}`
    })
}
