// Bildet canon/timeline/zeittabelle.json (noxia-universe, privat) auf das Timeline-Format ab.
// Die Daten werden zur Laufzeit gelesen und nie in dieses (öffentliche) Repo geschrieben.
import type { UniverseEvent } from "./seed-projection";

type Row = { status?: string; quelle?: string; hinweis?: string };
export type Zeittabelle = {
  stand?: string;
  ereignisse?: (Row & { sort: number | null; zeit: string; ereignis: string })[];
  buecher?: (Row & { titel: string; von: number | null; bis: number | null; anzeige: string; universum?: string; art?: string })[];
  personen?: (Row & { name: string; geboren: number | null; gestorben: number | null; geboren_anzeige?: string; gestorben_anzeige?: string; werk?: string })[];
};

const SCOPE: Record<string, string> = { baumeister: "Baumeister", noxia: "NOXIA", "eigenständig": "Eigenständig", unklar: "Unklar" };

function base(row: Row, id: string): Pick<UniverseEvent, "id" | "summary" | "canonicality" | "epistemic_status" | "source_refs" | "relation_refs"> {
  const status = (row.status ?? "offen").toLowerCase();
  return {
    id,
    summary: [`Status: ${row.status ?? "offen"}`, row.hinweis].filter(Boolean).join(" · "),
    canonicality: status === "kanon" ? "canonical" : ["vorläufig", "belegt", "widerspruch"].includes(status) ? "provisional" : "draft",
    epistemic_status: "fictional",
    source_refs: row.quelle ? [row.quelle] : [],
    relation_refs: [],
  };
}

function time(start: number, end: number | null, display: string, status?: string): UniverseEvent["time"] {
  return {
    start: String(start),
    ...(end !== null && end !== start ? { end: String(end) } : {}),
    precision: "year",
    certainty: (status ?? "").toLowerCase() === "kanon" ? "exact" : "approximate",
    display,
  };
}

/** Einträge ohne Jahreszahl lassen sich nicht einzeichnen und werden gezählt. */
export function mapZeittabelle(z: Zeittabelle): { events: UniverseEvent[]; undated: number } {
  const events: UniverseEvent[] = [];
  let undated = 0;
  (z.ereignisse ?? []).forEach((e, i) => {
    if (typeof e.sort !== "number") return void undated++;
    events.push({
      ...base(e, `ZT:E:${i + 1}`),
      kind: "event",
      title: e.ereignis,
      universe_or_scope: "Romanwelt",
      time: time(Math.floor(e.sort), null, e.zeit, e.status),
    });
  });
  (z.buecher ?? []).forEach((b, i) => {
    if (typeof b.von !== "number") return void undated++;
    events.push({
      ...base(b, `ZT:B:${i + 1}`),
      kind: "book",
      title: b.titel,
      universe_or_scope: SCOPE[b.universum ?? "unklar"] ?? "Unklar",
      time: time(b.von, b.bis ?? b.von, b.anzeige, b.status),
    });
  });
  (z.personen ?? []).forEach((p, i) => {
    if (typeof p.geboren !== "number") return void undated++;
    const display = [p.geboren_anzeige || String(p.geboren), p.gestorben_anzeige].filter(Boolean).join(" – ");
    const item: UniverseEvent = {
      ...base(p, `ZT:P:${i + 1}`),
      kind: "life",
      title: p.name,
      universe_or_scope: "Figuren",
      characters: p.werk ? [p.werk] : [],
      // Ohne Todesjahr bleibt der Balken offen.
      time: time(p.geboren, p.gestorben, display, p.status),
    };
    events.push(item);
  });
  return { events, undated };
}
