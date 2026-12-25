import { NextRequest, NextResponse } from "next/server";
import { SEED_EVENTS, PROJECTION_NOTE, PROJECTION_CAVEATS } from "../../../../internal/universe/timeline/seed-projection";

// Server-only. Liefert die im Code gepflegte Projektion (canon-events.ts, seed-projection.ts)
// für den Zeitstrahl. Zugriffsschutz wie bei der Zeittabelle: Header gegen INTERNAL_ACCESS_TOKEN.
export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  const expected = process.env.INTERNAL_ACCESS_TOKEN;
  if (!expected || req.headers.get("x-internal-token") !== expected) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }
  return NextResponse.json(
    { note: PROJECTION_NOTE, caveats: PROJECTION_CAVEATS, events: SEED_EVENTS },
    { headers: { "cache-control": "no-store" } }
  );
}
