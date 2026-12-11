// Reine Hilfsfunktionen für die interne Forschungsübersicht (ECO-ARC-0043).
// Keine Netzwerkzugriffe, damit sie ohne Next.js testbar sind.

export type DecisionLine = { label: string; text: string }
export type Decision = { id: string; date: string; title: string; lines: DecisionLine[] }
export type BacklogItem = { id: string; priority: string; task: string; status: string }
export type Escalation = { level: 'none' | '24h' | '72h' | '7d' | '30d' | 'verify' | 'waiting-owner' | 'closed'; label: string; ageHours: number | null }
export type Segment = { text: string; href?: string }

const RUN_EVERY_HOURS = 4
const RUN_MINUTE = 35
const TZ = 'Europe/Berlin'

/** Zerlegt docs/DECISIONS.md in Einträge (### D-NNN · Datum · Titel). */
export function parseDecisions(md: string): Decision[] {
  const out: Decision[] = []
  for (const part of md.split(/^### /m).slice(1)) {
    const [head, ...rest] = part.split('\n')
    const m = head.match(/^(D-\d+)\s*·\s*([^·]+?)\s*·\s*(.+)$/)
    if (!m) continue
    const lines: DecisionLine[] = []
    for (const raw of rest) {
      if (raw.startsWith('## ')) break
      if (!raw.startsWith('- ')) continue
      const t = raw.slice(2)
      const i = t.indexOf(':')
      if (i > 0 && i < 30) lines.push({ label: t.slice(0, i).trim(), text: t.slice(i + 1).trim() })
      else lines.push({ label: '', text: t.trim() })
    }
    out.push({ id: m[1], date: m[2].trim(), title: m[3].trim(), lines })
  }
  return out
}

/** Liest die Tabellenzeilen | C01 | P0 | … | … | Status | aus research/BACKLOG.md. */
export function parseBacklog(md: string): BacklogItem[] {
  const out: BacklogItem[] = []
  for (const line of md.split('\n')) {
    if (!/^\|\s*C\d+\s*\|/.test(line)) continue
    const cells = line.split('|').slice(1, -1).map((c) => c.trim())
    if (cells.length < 5) continue
    out.push({ id: cells[0], priority: cells[1], task: cells[2], status: cells[cells.length - 1] })
  }
  return out
}

/** Kurzform eines Backlog-Status: erstes Wort bzw. Wortgruppe vor Datum/Doppelpunkt. */
export function backlogState(status: string): string {
  const s = status.toLowerCase()
  if (s.startsWith('erledigt')) return 'erledigt'
  if (s.includes('wartet auf thomas')) return 'wartet auf Thomas'
  if (s.startsWith('offen')) return 'offen'
  if (s.startsWith('entwurf')) return 'Entwurf'
  if (s.startsWith('teil')) return 'teilweise'
  if (s.startsWith('weitgehend')) return 'weitgehend'
  return status.split(/[:(]/)[0].replace(/\d{2}\.\d{2}\.\d{4}/g, '').trim().slice(0, 40) || 'unbekannt'
}

/** Eskalationsstufe nach D-008 (gemessen ab Zustellung). */
export function escalationFor(deliveredAt: string | null | undefined, status: string, waitingOn: string | null | undefined, now: Date): Escalation {
  const age = deliveredAt ? (now.getTime() - new Date(deliveredAt).getTime()) / 3_600_000 : null
  const ageHours = age === null || Number.isNaN(age) ? null : Math.max(0, age)
  if (status === 'done') return { level: 'verify', label: 'erledigt – Nachweis prüfen', ageHours }
  if (status === 'rejected') return { level: 'closed', label: 'abgelehnt', ageHours }
  if (status === 'parked' || waitingOn === 'thomas') return { level: 'waiting-owner', label: 'wartet auf Thomas', ageHours }
  if (ageHours === null) return { level: 'none', label: 'Zustellung unbekannt', ageHours }
  if (ageHours >= 24 * 30) return { level: '30d', label: 'über 30 Tage – Aktualität prüfen', ageHours }
  if (ageHours >= 24 * 7) return { level: '7d', label: 'über 7 Tage – Eskalation an Thomas', ageHours }
  if (ageHours >= 72) return { level: '72h', label: 'über 72 Stunden – Hindernis suchen', ageHours }
  if (ageHours >= 24) return { level: '24h', label: 'über 24 Stunden – aufgegriffen?', ageHours }
  return { level: 'none', label: 'frisch zugestellt', ageHours }
}

function berlinParts(d: Date): { y: number; mo: number; day: number; h: number; mi: number } {
  const f = new Intl.DateTimeFormat('en-GB', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
  const p: Record<string, string> = {}
  for (const x of f.formatToParts(d)) p[x.type] = x.value
  return { y: +p.year, mo: +p.month, day: +p.day, h: +p.hour, mi: +p.minute }
}

/** Nächster planmäßiger Koordinatorlauf (alle 4 Stunden um :35, Berliner Zeit) als Text. */
export function nextRunLabel(now: Date): string {
  const { h, mi } = berlinParts(now)
  const nowMin = h * 60 + mi
  for (let slot = 0; slot < 24; slot += RUN_EVERY_HOURS) {
    const m = slot * 60 + RUN_MINUTE
    if (m > nowMin) return `heute ${String(slot).padStart(2, '0')}:${RUN_MINUTE}`
  }
  return `morgen 00:${RUN_MINUTE}`
}

/** Zeitpunkt in Berliner Zeit, z. B. „11.12. 13:40“. */
export function formatBerlin(iso: string | null | undefined): string {
  if (!iso) return '–'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const p = berlinParts(d)
  return `${String(p.day).padStart(2, '0')}.${String(p.mo).padStart(2, '0')}. ${String(p.h).padStart(2, '0')}:${String(p.mi).padStart(2, '0')}`
}

/** Alter in Stunden als kurzer Text. */
export function formatAge(hours: number | null): string {
  if (hours === null) return '–'
  if (hours < 48) return `${Math.round(hours)} Std.`
  return `${Math.round(hours / 24)} Tage`
}

/** Zerlegt Markdown-Text in Text- und Link-Segmente ([Text](URL)); entfernt Backticks und Fettdruck. */
export function mdSegments(s: string): Segment[] {
  const clean = s.replace(/`([^`]*)`/g, '$1').replace(/\*\*([^*]+)\*\*/g, '$1')
  const out: Segment[] = []
  const re = /\[([^\]]+)\]\(([^)\s]+)\)/g
  let last = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(clean))) {
    if (m.index > last) out.push({ text: clean.slice(last, m.index) })
    out.push({ text: m[1], href: m[2] })
    last = m.index + m[0].length
  }
  if (last < clean.length) out.push({ text: clean.slice(last) })
  return out
}

/** Relative Links aus kueper-research-Dateien auf GitHub-URLs abbilden. */
export function resolveResearchHref(href: string, fromDir: string): string {
  if (/^https?:\/\//.test(href)) return href
  const base = fromDir.split('/').filter(Boolean)
  for (const seg of href.split('/')) {
    if (seg === '..') base.pop()
    else if (seg !== '.' && seg !== '') base.push(seg)
  }
  return `https://github.com/thomaspeterkueper/kueper-research/blob/main/${base.join('/')}`
}

/** Jüngster Laufbericht aus einer Liste von Dateinamen unter reports/. */
export function latestReport(names: string[]): string | null {
  const r = names.filter((n) => /^\d{4}-\d{2}-\d{2}-\d{4}\.md$/.test(n)).sort()
  return r.length ? r[r.length - 1] : null
}
