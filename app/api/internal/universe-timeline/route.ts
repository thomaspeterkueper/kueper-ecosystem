import { NextRequest, NextResponse } from "next/server";
import { fileAt } from "../research/github";

// Server-only. Liest die Zeittabelle zur Laufzeit aus dem privaten Kanon-Repo
// (ECO-ARC-0018-2026-DE: reiner Consumer, keine Source of Truth).
// Die Daten werden nie in dieses öffentliche Repo geschrieben.
// Zugriffsschutz: geteilter Code über Header gegen INTERNAL_ACCESS_TOKEN.
export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  const expected = process.env.INTERNAL_ACCESS_TOKEN;
  if (!expected || req.headers.get("x-internal-token") !== expected) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  let problem = "Kein GitHub-Token (GH_TOKEN/KUEPER_BOT_TOKEN) in der Server-Umgebung.";
  for (const gh of [process.env.GH_TOKEN, process.env.KUEPER_BOT_TOKEN]) {
    if (!gh) continue;
    try {
      const file = await fileAt("thomaspeterkueper/noxia-universe", "canon/timeline/zeittabelle.json", gh);
      if (file.text !== null) return NextResponse.json(JSON.parse(file.text), { headers: { "cache-control": "no-store" } });
      problem = `Zeittabelle nicht lesbar (GitHub ${file.status}).`;
    } catch (e) {
      problem = e instanceof Error ? e.message : "unbekannter Fehler";
    }
  }
  return NextResponse.json({ error: problem }, { status: 502 });
}
