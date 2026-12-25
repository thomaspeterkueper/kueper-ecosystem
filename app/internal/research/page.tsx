"use client";

import { useCallback, useEffect, useMemo, useState, type CSSProperties, type ReactNode } from "react";
import {
  backlogState,
  escalationFor,
  formatAge,
  formatBerlin,
  mdSegments,
  nextRunLabel,
  resolveResearchHref,
  type BacklogItem,
  type Decision,
  type Escalation,
} from "./research-parse";
import OwnerPanel, { type OwnerData, type Prefill } from "./OwnerPanel";

type RequestRow = {
  id: string;
  target: string;
  repo: string;
  title: string;
  delivered?: { commit?: string; at?: string };
  target_status?: string;
  live_status?: string | null;
  evidence?: string | null;
  verified?: unknown;
  waiting_on?: string | null;
  depends_on?: string[];
  blocks?: string[];
  notes?: string;
  url?: string | null;
};

type WaitingPr = { repo: string; number: number; title: string; url: string; created_at: string; updated_at: string; draft: boolean };

type ApiResponse = {
  generated_at: string;
  note: string;
  warnings: string[];
  requests_updated_at: string | null;
  requests: RequestRow[];
  waiting_prs: WaitingPr[];
  decisions: Decision[];
  backlog: BacklogItem[];
  report: { name: string; text: string | null } | null;
} & OwnerData;

const TOKEN_KEY = "kres-research-token";

const ESC_ORDER: Record<Escalation["level"], number> = {
  "waiting-owner": 0,
  "30d": 1,
  "7d": 2,
  "72h": 3,
  "24h": 4,
  none: 5,
  verify: 6,
  closed: 7,
};

const ESC_COLOR: Record<Escalation["level"], string> = {
  "waiting-owner": "#cba25f",
  "30d": "#c77",
  "7d": "#c77",
  "72h": "#d39a5a",
  "24h": "#b8b06a",
  none: "#7fae7f",
  verify: "#6f9fc7",
  closed: "#687385",
};

function Md({ text, fromDir = "research" }: { text: string; fromDir?: string }) {
  return (
    <>
      {mdSegments(text).map((s, i) =>
        s.href ? (
          <a key={i} href={resolveResearchHref(s.href, fromDir)} target="_blank" rel="noreferrer" style={styles.link}>
            {s.text}
          </a>
        ) : (
          <span key={i}>{s.text}</span>
        )
      )}
    </>
  );
}

function Section({ title, count, children }: { title: string; count?: number; children: ReactNode }) {
  return (
    <section style={styles.section}>
      <h2 style={styles.h2}>
        {title}
        {typeof count === "number" && <span style={styles.count}>{count}</span>}
      </h2>
      {children}
    </section>
  );
}

export default function ResearchOverviewPage() {
  const [tokenInput, setTokenInput] = useState("");
  const [token, setToken] = useState<string | null>(null);
  const [data, setData] = useState<ApiResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [prefill, setPrefill] = useState<Prefill>(null);
  const answer = (title: string, refs: string) => {
    setPrefill({ title, refs });
    setTimeout(() => document.getElementById("eintragen")?.scrollIntoView({ behavior: "smooth" }), 50);
  };

  useEffect(() => {
    const saved = typeof window !== "undefined" ? sessionStorage.getItem(TOKEN_KEY) : null;
    if (saved) setToken(saved);
  }, []);

  const load = useCallback(async (t: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/internal/research", { headers: { "x-internal-token": t }, cache: "no-store" });
      if (res.status === 401) {
        setError("Zugriffscode falsch oder abgelaufen.");
        setToken(null);
        sessionStorage.removeItem(TOKEN_KEY);
        return;
      }
      const json = await res.json();
      if (!res.ok) throw new Error(json?.error || `HTTP ${res.status}`);
      setData(json);
      sessionStorage.setItem(TOKEN_KEY, t);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Unbekannter Fehler");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (token) load(token);
  }, [token, load]);

  const now = useMemo(() => (data ? new Date(data.generated_at) : new Date()), [data]);

  const rows = useMemo(() => {
    if (!data) return [];
    return data.requests
      .map((r) => {
        const status = r.live_status ?? r.target_status ?? "open";
        return { r, status, esc: escalationFor(r.delivered?.at, status, r.waiting_on, now) };
      })
      .sort((a, b) => ESC_ORDER[a.esc.level] - ESC_ORDER[b.esc.level] || (b.esc.ageHours ?? 0) - (a.esc.ageHours ?? 0));
  }, [data, now]);

  const waitingRequests = rows.filter((x) => x.esc.level === "waiting-owner");
  const decisions = useMemo(() => (data ? [...data.decisions].reverse() : []), [data]);

  if (!token) {
    return (
      <main style={styles.page}>
        <div style={{ maxWidth: 360, margin: "20vh auto", textAlign: "center" }}>
          <div style={styles.eyebrow}>Geschützter Bereich</div>
          <h1 style={styles.h1}>KUEPER Research</h1>
          <form
            onSubmit={(ev) => {
              ev.preventDefault();
              if (tokenInput.trim()) setToken(tokenInput.trim());
            }}
            style={{ marginTop: "1.5rem" }}
          >
            <input type="password" value={tokenInput} onChange={(e) => setTokenInput(e.target.value)} placeholder="Zugriffscode" style={styles.input} />
            <button type="submit" style={styles.button}>Öffnen</button>
          </form>
          {error && <p style={{ color: "#c77", marginTop: "1rem" }}>{error}</p>}
        </div>
      </main>
    );
  }

  return (
    <main style={styles.page}>
      <header style={{ textAlign: "center", marginBottom: "1.6rem" }}>
        <div style={styles.eyebrow}>Küper Ecosystem · Internal · Forschungskoordination v0.2</div>
        <h1 style={styles.h1}>KUEPER Research</h1>
        <p style={styles.sub}>
          {data ? <>Stand {formatBerlin(data.generated_at)} · nächster Koordinatorlauf {nextRunLabel(now)} · Antragsliste vom {formatBerlin(data.requests_updated_at)}</> : loading ? "Lade …" : ""}
        </p>
        <button type="button" onClick={() => token && load(token)} style={styles.smallButton} disabled={loading}>
          {loading ? "Lädt …" : "Aktualisieren"}
        </button>
        <a href="/internal/universe/timeline" style={{ marginLeft: "0.8rem", color: "#a9c1e8" }}>→ Zeitstrahl</a>
      </header>

      {error && <div style={{ ...styles.box, borderLeftColor: "#c77", color: "#e2a0a0" }}>{error}</div>}
      {data && data.warnings.length > 0 && (
        <div style={{ ...styles.box, borderLeftColor: "#d39a5a" }}>
          <div style={styles.boxTitle}>Hinweise beim Laden</div>
          <ul style={styles.list}>{data.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </div>
      )}

      {data && (
        <>
          <Section title="Wartet auf dich" count={data.waiting_prs.length + waitingRequests.length}>
            {data.waiting_prs.length === 0 && waitingRequests.length === 0 && <p style={styles.muted}>Nichts offen.</p>}
            {data.waiting_prs.map((p) => (
              <div key={p.url} style={styles.card}>
                <div style={styles.cardMeta}>PR · {p.repo.split("/").pop()} #{p.number}{p.draft ? " · Entwurf" : ""} · seit {formatBerlin(p.created_at)}</div>
                <a href={p.url} target="_blank" rel="noreferrer" style={{ ...styles.cardTitle, display: "block", textDecoration: "none" }}>{p.title}</a>
                <button type="button" style={styles.answer} onClick={() => answer(p.title, `${p.repo.split("/").pop()} PR #${p.number}`)}>Entscheidung eintragen</button>
              </div>
            ))}
            {waitingRequests.map(({ r }) => (
              <div key={r.id} style={styles.card}>
                <div style={styles.cardMeta}>Antrag geparkt · {r.id} · {r.target}</div>
                <a href={r.url ?? undefined} target="_blank" rel="noreferrer" style={{ ...styles.cardTitle, display: "block", textDecoration: "none" }}>{r.title}</a>
                {r.notes && <div style={styles.cardText}><Md text={r.notes} /></div>}
                <button type="button" style={styles.answer} onClick={() => answer(`Antwort zu ${r.id}`, r.id)}>Antwort eintragen</button>
              </div>
            ))}
          </Section>

          <section id="eintragen" style={styles.section}>
            <h2 style={styles.h2}>Eintragen</h2>
            <OwnerPanel data={data} token={token} reload={() => token && load(token)} prefill={prefill} />
          </section>

          <Section title="Freigaben" count={data.releases.effective.length}>
            {data.releases.effective.length === 0 && <p style={styles.muted}>Noch keine Freigabeanträge. Ohne Datensatz gilt: keine Freigabe.</p>}
            {data.releases.effective.map((e) => (
              <div key={e.request_ids.join("|")} style={{ ...styles.row, borderLeftColor: e.status === "erteilt" ? "#7fae7f" : e.status === "beantragt" ? "#cba25f" : "#687385", marginBottom: "0.5rem" }}>
                <div style={styles.rowHead}>
                  <span style={styles.badge}>{e.target}</span>
                  <span style={styles.badge}>{e.purpose}</span>
                  <span style={{ ...styles.badge, background: "#1b2430" }}>{e.status}</span>
                  <span style={styles.rowAge}>{e.decision_id ?? e.request_ids[e.request_ids.length - 1]}</span>
                </div>
                <div style={styles.rowTitle}>{e.artifact} <span style={styles.muted}>@ {e.hash.slice(0, 12)}</span></div>
              </div>
            ))}
          </Section>

          <Section title="Anträge des Koordinators" count={rows.length}>
            <div style={styles.table}>
              {rows.map(({ r, status, esc }) => (
                <div key={r.id} style={{ ...styles.row, borderLeftColor: ESC_COLOR[esc.level] }}>
                  <div style={styles.rowHead}>
                    {r.url ? <a href={r.url} target="_blank" rel="noreferrer" style={styles.link}>{r.id}</a> : r.id}
                    <span style={styles.badge}>{r.target}</span>
                    <span style={{ ...styles.badge, background: "#1b2430", color: ESC_COLOR[esc.level] }}>{status}</span>
                    <span style={styles.rowAge}>{formatAge(esc.ageHours)} · {esc.label}</span>
                  </div>
                  <div style={styles.rowTitle}>{r.title}</div>
                  {r.notes && <div style={styles.rowNote}><Md text={r.notes} /></div>}
                  {((r.depends_on && r.depends_on.length > 0) || (r.blocks && r.blocks.length > 0)) && (
                    <div style={styles.rowNote}>
                      {r.depends_on && r.depends_on.length > 0 && <>hängt ab von {r.depends_on.join(", ")} </>}
                      {r.blocks && r.blocks.length > 0 && <>· blockiert {r.blocks.join(", ")}</>}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Section>

          <Section title="Koordinator">
            {data.report ? (
              <details style={styles.box} open>
                <summary style={styles.summary}>Letzter Laufbericht · {data.report.name.replace(/\.md$/, "")}</summary>
                <div style={styles.reportText}>
                  {(data.report.text ?? "").split("\n").filter((l) => l.trim() && !l.startsWith("# ")).map((l, i) => (
                    <p key={i} style={{ margin: "0.35rem 0" }}><Md text={l.replace(/^-\s*/, "")} fromDir="reports" /></p>
                  ))}
                </div>
              </details>
            ) : (
              <p style={styles.muted}>Kein Laufbericht gefunden.</p>
            )}
            <details style={styles.box}>
              <summary style={styles.summary}>Backlog ({data.backlog.length} Pakete)</summary>
              <div style={{ marginTop: "0.6rem" }}>
                {data.backlog.map((b) => (
                  <div key={b.id} style={styles.backlogRow}>
                    <span style={styles.backlogId}>{b.id}</span>
                    <span style={styles.badge}>{b.priority}</span>
                    <span style={{ flex: 1, minWidth: 180 }}>{b.task}</span>
                    <span style={styles.backlogState}>{backlogState(b.status)}</span>
                  </div>
                ))}
              </div>
            </details>
          </Section>

          <Section title="Entscheidungen" count={decisions.length}>
            {decisions.map((d) => (
              <details key={d.id} style={styles.box}>
                <summary style={styles.summary}>{d.id} · {d.date} · {d.title}</summary>
                <ul style={styles.list}>
                  {d.lines.map((l, i) => (
                    <li key={i}>{l.label && <strong style={{ color: "#cba25f" }}>{l.label}: </strong>}<Md text={l.text} fromDir="docs" /></li>
                  ))}
                </ul>
              </details>
            ))}
          </Section>

          <p style={{ ...styles.muted, textAlign: "center", marginTop: "2rem" }}>{data.note} Quelle: kueper-research · ECO-ARC-0043</p>
        </>
      )}
    </main>
  );
}

const styles: Record<string, CSSProperties> = {
  page: { minHeight: "100vh", background: "#05070c", color: "#d8dbe0", fontFamily: "Lora, serif", padding: "3rem 1rem" },
  eyebrow: { fontFamily: "Lato, sans-serif", fontSize: "0.62rem", fontWeight: 700, letterSpacing: "0.3em", textTransform: "uppercase", color: "#cba25f" },
  h1: { fontFamily: "'Crimson Text', serif", fontWeight: 400, fontSize: "2.4rem", color: "#f2ede1", margin: "0.5rem 0" },
  h2: { fontFamily: "Lato, sans-serif", fontSize: "0.75rem", letterSpacing: "0.2em", textTransform: "uppercase", color: "#cba25f", margin: "0 0 0.8rem", display: "flex", alignItems: "center", gap: "0.6rem" },
  sub: { color: "#7b8494", fontStyle: "italic", fontSize: "0.85rem", margin: "0.3rem 0 0.8rem" },
  count: { background: "#22314a", color: "#a9c1e8", borderRadius: "2px", padding: "0.1rem 0.45rem", fontSize: "0.7rem", letterSpacing: 0 },
  input: { background: "#0c1119", border: "1px solid #1e2733", color: "#d8dbe0", padding: "0.5rem 0.8rem", borderRadius: "2px", fontFamily: "Lora, serif" },
  button: { marginLeft: "0.5rem", background: "#cba25f", border: "none", color: "#05070c", padding: "0.5rem 1.1rem", borderRadius: "2px", fontFamily: "Lato, sans-serif", fontWeight: 700, cursor: "pointer" },
  smallButton: { background: "#111925", color: "#d8dbe0", border: "1px solid #2a3544", padding: "0.35rem 0.8rem", borderRadius: "3px", cursor: "pointer", fontFamily: "Lato, sans-serif", fontSize: "0.72rem" },
  section: { maxWidth: 980, margin: "0 auto 2rem" },
  box: { background: "#0c1119", border: "1px solid #1e2733", borderLeft: "3px solid #2a3544", borderRadius: "3px", padding: "0.75rem 1rem", marginBottom: "0.7rem" },
  boxTitle: { fontFamily: "Lato, sans-serif", fontSize: "0.72rem", fontWeight: 700, color: "#d39a5a", marginBottom: "0.3rem" },
  summary: { cursor: "pointer", fontFamily: "Lato, sans-serif", fontSize: "0.8rem", color: "#c9ced6" },
  list: { margin: "0.5rem 0 0", paddingLeft: "1.1rem", color: "#9aa3b2", fontSize: "0.82rem", lineHeight: 1.6 },
  card: { display: "block", textDecoration: "none", color: "inherit", background: "#0c1119", border: "1px solid #1e2733", borderLeft: "3px solid #cba25f", borderRadius: "3px", padding: "0.8rem 1rem", marginBottom: "0.6rem" },
  cardMeta: { fontFamily: "Lato, sans-serif", fontSize: "0.62rem", letterSpacing: "0.08em", textTransform: "uppercase", color: "#cba25f" },
  cardTitle: { fontFamily: "'Crimson Text', serif", fontSize: "1.15rem", color: "#f2ede1", marginTop: "0.2rem" },
  cardText: { marginTop: "0.35rem", fontSize: "0.8rem", color: "#9aa3b2", lineHeight: 1.5 },
  table: { display: "flex", flexDirection: "column", gap: "0.5rem" },
  row: { background: "#0c1119", border: "1px solid #1e2733", borderLeft: "3px solid", borderRadius: "3px", padding: "0.65rem 0.9rem" },
  rowHead: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.5rem", fontFamily: "Lato, sans-serif", fontSize: "0.72rem" },
  rowAge: { color: "#7b8494", marginLeft: "auto" },
  rowTitle: { marginTop: "0.3rem", fontSize: "0.92rem", color: "#e4e6ea" },
  rowNote: { marginTop: "0.25rem", fontSize: "0.76rem", color: "#8b94a3", lineHeight: 1.5 },
  badge: { fontSize: "0.6rem", fontFamily: "Lato, sans-serif", padding: "0.15rem 0.5rem", borderRadius: "2px", background: "#22314a", color: "#a9c1e8" },
  link: { color: "#8fb3e0", textDecoration: "none" },
  muted: { color: "#687385", fontSize: "0.8rem" },
  reportText: { marginTop: "0.5rem", fontSize: "0.8rem", color: "#9aa3b2", lineHeight: 1.55 },
  backlogRow: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.6rem", padding: "0.35rem 0", borderTop: "1px solid #151d28", fontSize: "0.8rem" },
  backlogId: { fontFamily: "Lato, sans-serif", fontWeight: 700, color: "#cba25f", width: 34 },
  backlogState: { fontFamily: "Lato, sans-serif", fontSize: "0.7rem", color: "#9aa3b2" },
  answer: { marginTop: "0.5rem", background: "#111925", border: "1px solid #cba25f", color: "#cba25f", padding: "0.3rem 0.7rem", borderRadius: "2px", fontFamily: "Lato, sans-serif", fontSize: "0.7rem", cursor: "pointer" },
};
