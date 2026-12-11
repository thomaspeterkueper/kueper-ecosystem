import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash, generateKeyPairSync, sign } from 'node:crypto'
import { canonicalJson, effectiveReleases, keyFingerprint, type OwnerEvidence, type ReleaseRequest } from '../app/internal/research/owner-shared'
import { keyIdFor, verifyOwnerEvidence, type OwnerKey } from '../app/api/internal/research/owner-verify'

const RP = 'kueper-ecosystem.vercel.app'
const ORIGIN = `https://${RP}`

function makeKey(status: OwnerKey['status'] = 'confirmed') {
  const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' })
  const spki = (publicKey.export({ format: 'der', type: 'spki' }) as Buffer).toString('base64url')
  const key: OwnerKey = { key_id: keyIdFor(spki), label: 'Test', alg: -7, spki, credential_id: 'cred', rp_id: RP, origin: ORIGIN, status, added_at: '2026-12-11T00:00:00Z' }
  return { privateKey, key }
}

function assert_(payload: unknown, privateKey: ReturnType<typeof makeKey>['privateKey'], keyId: string, opts: { origin?: string; flags?: number; rp?: string } = {}): OwnerEvidence {
  const challenge = createHash('sha256').update(canonicalJson(payload)).digest('base64url')
  const clientData = Buffer.from(JSON.stringify({ type: 'webauthn.get', challenge, origin: opts.origin ?? ORIGIN, crossOrigin: false }))
  const auth = Buffer.concat([createHash('sha256').update(opts.rp ?? RP).digest(), Buffer.from([opts.flags ?? 0x05]), Buffer.from([0, 0, 0, 1])])
  const sig = sign('sha256', Buffer.concat([auth, createHash('sha256').update(clientData).digest()]), { key: privateKey, dsaEncoding: 'der' })
  return { method: 'webauthn', key_id: keyId, authenticator_data: auth.toString('base64url'), client_data_json: clientData.toString('base64url'), signature: sig.toString('base64url') }
}

const payload = { kind: 'owner-decision', uuid: 'u1', created_at: '2026-12-11T14:00:00Z', title: 'Test', decision: 'Ja – mit Gedankenstrich und „Anführungszeichen“', reason: '', affects: 'KRES', follow_up: '', refs: '' }

test('gültige Passkey-Signatur wird angenommen', () => {
  const { privateKey, key } = makeKey()
  const ev = assert_(payload, privateKey, key.key_id)
  assert.deepEqual(verifyOwnerEvidence(payload, ev, [key]).ok, true)
})

test('geänderter Wortlaut, falscher Ursprung, fehlende Verifizierung und unbestätigter Schlüssel werden abgelehnt', () => {
  const { privateKey, key } = makeKey()
  const ev = assert_(payload, privateKey, key.key_id)
  assert.equal(verifyOwnerEvidence({ ...payload, decision: 'Nein' }, ev, [key]).ok, false)
  assert.equal(verifyOwnerEvidence(payload, assert_(payload, privateKey, key.key_id, { origin: 'https://evil.example' }), [key]).ok, false)
  assert.equal(verifyOwnerEvidence(payload, assert_(payload, privateKey, key.key_id, { flags: 0x01 }), [key]).ok, false)
  assert.equal(verifyOwnerEvidence(payload, assert_(payload, privateKey, key.key_id, { rp: 'other.app' }), [key]).ok, false)
  assert.equal(verifyOwnerEvidence(payload, ev, [{ ...key, status: 'pending' }]).ok, false)
  const other = makeKey()
  assert.equal(verifyOwnerEvidence(payload, assert_(payload, other.privateKey, key.key_id), [key]).ok, false)
})

test('Fingerabdruck im Browser entspricht der Schlüssel-ID auf dem Server', async () => {
  const { key } = makeKey()
  assert.equal(await keyFingerprint(key.spki), key.key_id)
})

test('kanonisches JSON sortiert Schlüssel und lässt Umlaute stehen', () => {
  assert.equal(canonicalJson({ b: 1, a: ['ä', null, true] }), '{"a":["ä",null,true],"b":1}')
})

test('effectiveReleases: beantragt, erteilt, widerrufen, abgelaufen', () => {
  const req = (id: string, at: string): ReleaseRequest => ({ id, kind: 'release-request', created_at: at, created_by: 't', artifact: 'kg:a.md', hash: 'abc', target: 'noxiagame', purpose: 'noxia-research', scope: ['s1'], epistemic_status: 'Hypothese', rights: 'eigen', reason: 'r' })
  const dec = (id: string, rid: string, decision: 'erteilt' | 'abgelehnt', expires: string | null = null) => ({ id, kind: 'release-decision', owner_evidence: {} as OwnerEvidence, signed_payload: { kind: 'release-decision' as const, uuid: id, decided_at: '2026-12-11T10:00:00Z', request_id: rid, artifact: 'kg:a.md', hash: 'abc', target: 'noxiagame', purpose: 'noxia-research', decision, scope: ['s1'], epistemic_status: 'Hypothese', rights: 'eigen', expires, note: '', approver: 'Thomas Küper' as const } })
  const now = new Date('2026-12-12T00:00:00Z')
  assert.equal(effectiveReleases([req('R1', '1')], [], [], now)[0].status, 'beantragt')
  assert.equal(effectiveReleases([req('R1', '1')], [dec('D1', 'R1', 'erteilt')], [], now)[0].status, 'erteilt')
  assert.equal(effectiveReleases([req('R1', '1')], [dec('D1', 'R1', 'erteilt')], [{ id: 'V1', kind: 'release-revocation', owner_evidence: {} as OwnerEvidence, signed_payload: { kind: 'release-revocation', uuid: 'v', revoked_at: 'x', decision_id: 'D1', reason: 'r', consumers: '', approver: 'Thomas Küper' } }], now)[0].status, 'widerrufen')
  assert.equal(effectiveReleases([req('R1', '1')], [dec('D1', 'R1', 'erteilt', '2026-12-11T12:00:00Z')], [], now)[0].status, 'abgelaufen')
  assert.equal(effectiveReleases([req('R1', '1')], [dec('D1', 'R1', 'abgelehnt')], [], now)[0].status, 'abgelehnt')
})
