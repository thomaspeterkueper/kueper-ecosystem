import test from 'node:test'
import assert from 'node:assert/strict'
import {
  backlogState,
  escalationFor,
  latestReport,
  mdSegments,
  nextRunLabel,
  parseBacklog,
  parseDecisions,
  resolveResearchHref,
} from '../app/internal/research/research-parse'

const DECISIONS = `# Protokoll

## Einträge

### D-001 · 09.12.2026 · Erste Entscheidung
- Entscheidung: etwas wurde entschieden.
- Quelle: Chat, 09.12.2026 15:34. Nachweis: von Agent protokolliert.

### D-002 · 10.12.2026 · Zweite
- freie Zeile ohne Label
`

test('parseDecisions liest Kennung, Datum, Titel und Zeilen', () => {
  const d = parseDecisions(DECISIONS)
  assert.equal(d.length, 2)
  assert.deepEqual([d[0].id, d[0].date, d[0].title], ['D-001', '09.12.2026', 'Erste Entscheidung'])
  assert.equal(d[0].lines[0].label, 'Entscheidung')
  assert.equal(d[0].lines[1].label, 'Quelle')
  assert.equal(d[1].lines[0].label, '')
})

test('parseBacklog liest nur C-Zeilen und nimmt die letzte Spalte als Status', () => {
  const md = `| ID | Priorität | Aufgabe | Akzeptanz | Status |\n|---|---|---|---|---|\n| C01 | P0 | Aufgabe eins | Kriterium | erledigt 09.12.2026: ok |\n| C12 | P3 | Pilot | Kriterium | offen |\n`
  const b = parseBacklog(md)
  assert.equal(b.length, 2)
  assert.equal(b[0].id, 'C01')
  assert.equal(backlogState(b[0].status), 'erledigt')
  assert.equal(backlogState(b[1].status), 'offen')
})

test('escalationFor folgt den Fristen aus D-008', () => {
  const now = new Date('2026-12-11T12:00:00+01:00')
  assert.equal(escalationFor('2026-12-11T06:00:00+01:00', 'open', null, now).level, 'none')
  assert.equal(escalationFor('2026-12-10T06:00:00+01:00', 'open', null, now).level, '24h')
  assert.equal(escalationFor('2026-12-07T06:00:00+01:00', 'open', null, now).level, '72h')
  assert.equal(escalationFor('2026-12-01T06:00:00+01:00', 'open', null, now).level, '7d')
  assert.equal(escalationFor('2026-10-01T06:00:00+01:00', 'open', null, now).level, '30d')
  assert.equal(escalationFor('2026-12-01T06:00:00+01:00', 'parked', null, now).level, 'waiting-owner')
  assert.equal(escalationFor('2026-12-01T06:00:00+01:00', 'open', 'thomas', now).level, 'waiting-owner')
  assert.equal(escalationFor('2026-12-01T06:00:00+01:00', 'done', null, now).level, 'verify')
  assert.equal(escalationFor(null, 'open', null, now).ageHours, null)
})

test('nextRunLabel liefert den nächsten :35-Slot im Vier-Stunden-Takt (Berlin)', () => {
  assert.equal(nextRunLabel(new Date('2026-12-11T13:40:00+01:00')), 'heute 16:35')
  assert.equal(nextRunLabel(new Date('2026-12-11T16:35:00+01:00')), 'heute 20:35')
  assert.equal(nextRunLabel(new Date('2026-12-11T21:00:00+01:00')), 'morgen 00:35')
  assert.equal(nextRunLabel(new Date('2026-07-01T09:00:00+02:00')), 'heute 12:35')
})

test('mdSegments und resolveResearchHref machen Links klickbar', () => {
  const s = mdSegments('siehe [Inventar](inventory/C04.md) und `code`')
  assert.equal(s.length, 3)
  assert.equal(s[1].href, 'inventory/C04.md')
  assert.equal(s[2].text, ' und code')
  assert.equal(resolveResearchHref('../research/inventory/C04.md', 'reports'), 'https://github.com/thomaspeterkueper/kueper-research/blob/main/research/inventory/C04.md')
  assert.equal(resolveResearchHref('https://example.org/x', 'docs'), 'https://example.org/x')
})

test('latestReport ignoriert TEMPLATE und nimmt den jüngsten Bericht', () => {
  assert.equal(latestReport(['TEMPLATE.md', '2026-12-10-1635.md', '2026-12-11-1235.md', '2026-12-09-2320.md']), '2026-12-11-1235.md')
  assert.equal(latestReport(['TEMPLATE.md']), null)
})
