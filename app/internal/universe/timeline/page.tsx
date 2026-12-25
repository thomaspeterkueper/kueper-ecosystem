"use client";

import { useCallback, useEffect, useState, type CSSProperties, type FormEvent } from "react";

type Row = { status?: string; quelle?: string; hinweis?: string };
type Ereignis = Row & { sort: number | null; zeit: string; ereignis: string };
type Buch = Row & { titel: string; von: number | null; anzeige: string; universum?: string; art?: string };
type Person = Row & {
  name: string; geboren: number | null; gestorben: number | null;
  geboren_anzeige?: string; gestorben_anzeige?: string; werk?: string; bio?: string;
};
type Tabelle = { stand?: string; ereignisse: Ereignis[]; buecher: Buch[]; personen: Person[] };

import type { UniverseEvent } from "./seed-projection";
import { temporalToYear } from "./timeline-math";

type Projection = { note?: string; caveats?: string[]; events: UniverseEvent[] };
type View = "zeit" | "ereignisse" | "buecher" | "personen" | "projektion";
type Line = { jahr: number | null; zeit: string; art: string; titel: string; zusatz: string; status: string; hinweis: string; quelle: string };

const TOKEN_KEY = "kres-research-token";
const VIEWS: [View, string][] = [["zeit", "Zeitstrahl (alles)"], ["ereignisse", "Ereignisse"], ["buecher", "Bücher"], ["personen", "Figuren"], ["projektion", "Projektion (Code)"]];

function lines(t: Tabelle, view: View): Line[] {
  const rest = (r: Row) => ({ status: r.status ?? "offen", hinweis: r.hinweis ?? "", quelle: r.quelle ?? "" });
  const out: Line[] = [];
  if (view === "zeit" || view === "ereignisse")
    for (const e of t.ereignisse) out.push({ jahr: e.sort, zeit: e.zeit, art: "Ereignis", titel: e.ereignis, zusatz: "", ...rest(e) });
  if (view === "zeit" || view === "buecher")
    for (const b of t.buecher)
      out.push({ jahr: b.von, zeit: b.anzeige, art: "Buch", titel: b.titel, zusatz: [b.universum, b.art].filter(Boolean).join(" · "), ...rest(b) });
  if (view === "zeit" || view === "personen")
    for (const p of t.personen) {
      const tod = p.gestorben_anzeige ? `gestorben ${p.gestorben_anzeige}` : "";
      const geb = p.geboren_anzeige ? `geboren ${p.geboren_anzeige}` : "";
      out.push({
        jahr: p.geboren ?? p.gestorben, zeit: [geb, tod].filter(Boolean).join(", "), art: "Figur", titel: p.name,
        zusatz: [p.werk, p.bio].filter(Boolean).join(" · "), ...rest(p),
      });
    }
  // Ohne Jahreszahl ans Ende, sonst chronologisch.
  return out.sort((a, b) => (a.jahr ?? Infinity) - (b.jahr ?? Infinity));
}

export default function ZeitstrahlPage() {
  const [input, setInput] = useState("");
  const [token, setToken] = useState<string | null>(null);
  const [data, setData] = useState<Tabelle | null>(null);
  const [proj, setProj] = useState<Projection | null>(null);
  const [scope, setScope] = useState("");
  const [hideOld, setHideOld] = useState(true);
  const [error, setError] = useState("");
  const [view, setView] = useState<View>("zeit");
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");

  useEffect(() => {
    setToken(sessionStorage.getItem(TOKEN_KEY));
  }, []);

  const load = useCallback(async (t: string) => {
    setError("");
    try {
      const res = await fetch("/api/internal/universe-timeline", { headers: { "x-internal-token": t }, cache: "no-store" });
      if (res.status === 401) {
        sessionStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setError("Zugriffscode falsch.");
        return;
      }
      const json = await res.json();
      if (!res.ok) throw new Error(json?.error || `HTTP ${res.status}`);
      sessionStorage.setItem(TOKEN_KEY, t);
      setData(json);
      try {
        const pr = await fetch("/api/internal/universe-timeline/projection", { headers: { "x-internal-token": t }, cache: "no-store" });
        if (pr.ok) setProj(await pr.json());
      } catch {
        /* Projektion ist optional */
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unbekannter Fehler");
    }
  }, []);

  useEffect(() => {
    if (token) load(token);
  }, [token, load]);

  if (!token) {
    const submit = (ev: FormEvent) => {
      ev.preventDefault();
      if (input.trim()) setToken(input.trim());
    };
    return (
      <main style={s.page}>
        <h1>Zeitstrahl – geschützter Bereich</h1>
        <form onSubmit={submit}>
          <input type="password" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Zugriffscode" style={s.input} />{" "}
          <button type="submit" style={s.input}>Öffnen</button>
        </form>
        <p style={s.error}>{error}</p>
      </main>
    );
  }

  const all = data && view !== "projektion" ? lines(data, view) : [];
  const q = query.trim().toLowerCase();
  const shown = all.filter(
    (l) => (!status || l.status === status) && (!q || Object.values(l).join(" ").toLowerCase().includes(q))
  );

  const pq = q;
  const pAll = (proj?.events ?? [])
    .map((e) => ({ e, y: temporalToYear(e.time) }))
    .sort((a, b) => (a.y ?? Infinity) - (b.y ?? Infinity));
  const scopes = Array.from(new Set(pAll.map((x) => x.e.universe_or_scope))).sort();
  const pShown = pAll.filter(
    ({ e }) =>
      (!scope || e.universe_or_scope === scope) &&
      (!hideOld || e.canonicality !== "deprecated" || scope === "Historisch") &&
      (!pq || JSON.stringify(e).toLowerCase().includes(pq))
  );

  return (
    <main style={s.page}>
      <h1 style={{ margin: "0 0 4px" }}>Zeitstrahl Baumeister · Zereya · NOXIA</h1>
      <p style={{ margin: "0 0 12px" }}>
        {data?.stand ? `Stand ${data.stand}. Zusammenschau, keine Quelle der Wahrheit. ` : ""}
        <a href="/internal/research">Forschungsübersicht</a>
      </p>
      <div style={s.bar}>
        {VIEWS.map(([k, label]) => (
          <button key={k} type="button" onClick={() => setView(k)} aria-pressed={view === k}
            style={{ ...s.input, ...(view === k ? s.active : {}) }}>
            {label}
          </button>
        ))}
        <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Suchen (Name, Werk, Jahr …)" style={{ ...s.input, minWidth: 240 }} />
        {view === "projektion" ? (
          <>
            <select value={scope} onChange={(e) => setScope(e.target.value)} style={s.input}>
              <option value="">jeder Scope</option>
              {scopes.map((x) => <option key={x}>{x}</option>)}
            </select>
            <label style={{ ...s.input, border: "none" }}>
              <input type="checkbox" checked={hideOld} onChange={(e) => setHideOld(e.target.checked)} /> historische Einträge ausblenden
            </label>
          </>
        ) : (
          <select value={status} onChange={(e) => setStatus(e.target.value)} style={s.input}>
            <option value="">jeder Status</option>
            {Array.from(new Set(all.map((l) => l.status))).sort().map((x) => <option key={x}>{x}</option>)}
          </select>
        )}
      </div>
      {error && <p style={s.error}>{error}</p>}
      {!data && !error && <p>Lädt …</p>}
      {data && view === "projektion" && (
        <>
          {!proj && <p>Projektion nicht geladen.</p>}
          {proj && (
            <>
              <p>{pShown.length} von {pAll.length} Einträgen aus dem Code. {proj.note}</p>
              <div style={{ overflowX: "auto" }}>
                <table style={s.table}>
                  <thead>
                    <tr>{["Zeit", "Scope", "Titel", "Status", "Quellen"].map((h) => <th key={h} style={s.th}>{h}</th>)}</tr>
                  </thead>
                  <tbody>
                    {pShown.map(({ e }, i) => (
                      <tr key={e.id} style={{ background: e.canonicality === "deprecated" ? "#fdf3e0" : i % 2 ? "#f4f4f4" : "#fff" }}>
                        <td style={{ ...s.td, width: 170 }}>{e.time.display}</td>
                        <td style={s.td}>{e.universe_or_scope}</td>
                        <td style={{ ...s.td, minWidth: 280 }}>
                          <strong>{e.title}</strong>
                          <div style={s.small}>{e.summary}</div>
                          <div style={s.small}>{e.id}</div>
                        </td>
                        <td style={s.td}>{e.canonicality} · {e.epistemic_status} · {e.time.certainty}</td>
                        <td style={{ ...s.td, ...s.small, maxWidth: 260, overflowWrap: "anywhere" }}>
                          {e.source_refs.map((r) =>
                            /^https:\/\//.test(r)
                              ? <div key={r}><a href={r} target="_blank" rel="noreferrer noopener">{decodeURIComponent(r.split("/").pop() ?? r)}</a></div>
                              : <div key={r}>{r}</div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
      {data && view !== "projektion" && (
        <>
          <p>{shown.length} von {all.length} Einträgen</p>
          <div style={{ overflowX: "auto" }}>
            <table style={s.table}>
              <thead>
                <tr>{["Zeit", "Was", "Titel / Name", "Status", "Hinweis", "Quelle"].map((h) => <th key={h} style={s.th}>{h}</th>)}</tr>
              </thead>
              <tbody>
                {shown.map((l, i) => (
                  <tr key={i} style={{ background: l.status.toLowerCase() === "widerspruch" ? "#fdecea" : i % 2 ? "#f4f4f4" : "#fff" }}>
                    <td style={{ ...s.td, width: 170 }}>{l.zeit || "ohne Jahr"}</td>
                    <td style={s.td}>{l.art}</td>
                    <td style={{ ...s.td, minWidth: 220 }}>
                      <strong>{l.titel}</strong>
                      {l.zusatz && <div style={s.small}>{l.zusatz}</div>}
                    </td>
                    <td style={s.td}>{l.status}</td>
                    <td style={{ ...s.td, minWidth: 260 }}>{l.hinweis}</td>
                    <td style={{ ...s.td, ...s.small, maxWidth: 220, overflowWrap: "anywhere" }}>{l.quelle}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </main>
  );
}

const s: Record<string, CSSProperties> = {
  page: { minHeight: "100vh", background: "#fff", color: "#111", fontFamily: "system-ui, sans-serif", fontSize: 16, lineHeight: 1.4, padding: "20px 24px" },
  bar: { display: "flex", flexWrap: "wrap", gap: 8 },
  input: { font: "inherit", padding: "6px 12px", border: "1px solid #888", borderRadius: 4, background: "#fff", color: "#111" },
  active: { background: "#111", color: "#fff" },
  error: { color: "#b00020" },
  table: { borderCollapse: "collapse", width: "100%" },
  th: { textAlign: "left", padding: "8px 10px", borderBottom: "2px solid #111" },
  td: { verticalAlign: "top", padding: "8px 10px", borderBottom: "1px solid #ddd" },
  small: { fontSize: 13, color: "#555" },
};
