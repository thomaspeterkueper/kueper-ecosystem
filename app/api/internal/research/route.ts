import { NextRequest, NextResponse } from "next/server";
import {
  latestReport,
  parseBacklog,
  parseDecisions,
} from "../../../internal/research/research-parse";

// Server-only. Interne Forschungsübersicht (ECO-ARC-0043).
// Consumer, keine Source of Truth: liest research/requests.json, docs/DECISIONS.md,
// research/BACKLOG.md und reports/ aus kueper-research sowie den Request-Status in den
// Zielrepos (external-tasks/{open,done,parked,rejected}) und offene PRs mit
// „Claude-Status: wartet auf Thomas“. Schreibt nichts.
// Zugriffsschutz wie /api/internal/universe-timeline: geteilter Code im Header
// x-internal-token, serverseitig gegen INTERNAL_ACCESS_TOKEN geprüft; zusätzlich
// Vercel Deployment Protection des Projekts. GitHub-Lesezugriff über GH_TOKEN bzw.
// KUEPER_BOT_TOKEN (wie /api/status).

export const dynamic = "force-dynamic";
export const revalidate = 0;
export const runtime = "nodejs";

const API = "https://api.github.com";
const OWNER = "thomaspeterkueper";
const KRES = `${OWNER}/kueper-research`;
const FOLDERS = ["open", "done", "parked", "rejected"] as const;

type Json = any;

async function gh(path: string, token: string): Promise<{ status: number; data: Json }> {
  const res = await fetch(API + path, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    cache: "no-store",
  });
  if (!res.ok) return { status: res.status, data: null };
  return { status: res.status, data: await res.json() };
}

async function fileText(repo: string, path: string, token: string): Promise<{ status: number; text: string | null }> {
  const r = await gh(`/repos/${repo}/contents/${path}`, token);
  if (r.status !== 200 || !r.data?.content) return { status: r.status, text: null };
  return { status: 200, text: Buffer.from(r.data.content, "base64").toString("utf-8") };
}

export async function GET(req: NextRequest) {
  const provided = req.headers.get("x-internal-token");
  const expected = process.env.INTERNAL_ACCESS_TOKEN;
  if (!expected || provided !== expected) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  const token = process.env.GH_TOKEN || process.env.KUEPER_BOT_TOKEN || null;
  if (!token) {
    return NextResponse.json(
      { error: "Kein GitHub-Token (GH_TOKEN/KUEPER_BOT_TOKEN) in der Server-Umgebung." },
      { status: 503 }
    );
  }

  const warnings: string[] = [];

  const [requestsFile, decisionsFile, backlogFile, reportsDir, waitingSearch] = await Promise.all([
    fileText(KRES, "research/requests.json", token),
    fileText(KRES, "docs/DECISIONS.md", token),
    fileText(KRES, "research/BACKLOG.md", token),
    gh(`/repos/${KRES}/contents/reports`, token),
    gh(
      `/search/issues?per_page=50&q=${encodeURIComponent(`is:pr is:open user:${OWNER} "wartet auf Thomas" in:body`)}`,
      token
    ),
  ]);

  if (requestsFile.status !== 200 && decisionsFile.status !== 200 && backlogFile.status !== 200) {
    warnings.push(
      `kueper-research nicht lesbar (HTTP ${requestsFile.status}) – das Server-Token hat vermutlich keinen Zugriff auf das private Repo.`
    );
  }

  // Requests aus der Projektion, Status live im Zielrepo nachlesen.
  let requests: Json[] = [];
  let requestsUpdated: string | null = null;
  if (requestsFile.text) {
    try {
      const doc = JSON.parse(requestsFile.text);
      requests = Array.isArray(doc.requests) ? doc.requests : [];
      requestsUpdated = doc.updated_at ?? null;
    } catch {
      warnings.push("research/requests.json ist kein gültiges JSON.");
    }
  } else if (requestsFile.status !== 200) {
    warnings.push(`research/requests.json nicht gefunden (HTTP ${requestsFile.status}).`);
  }

  const repos = Array.from(new Set(requests.map((r) => String(r.repo || "")).filter(Boolean)));
  const liveStatus = new Map<string, string>();
  await Promise.all(
    repos.flatMap((repo) =>
      FOLDERS.map(async (folder) => {
        const r = await gh(`/repos/${repo}/contents/external-tasks/${folder}`, token);
        if (r.status === 200 && Array.isArray(r.data)) {
          for (const f of r.data) {
            const name = String(f.name || "");
            if (name.startsWith("EXT-KRES-") && name.endsWith(".md")) liveStatus.set(name.slice(0, -3), folder);
          }
        } else if (r.status !== 404) {
          warnings.push(`${repo}/external-tasks/${folder}: HTTP ${r.status}`);
        }
      })
    )
  );
  const requestsOut = requests.map((r) => {
    const live = liveStatus.get(String(r.id)) ?? null;
    const folder = live ?? r.target_status ?? "open";
    return {
      ...r,
      live_status: live,
      url: r.repo ? `https://github.com/${r.repo}/blob/HEAD/external-tasks/${folder}/${r.id}.md` : null,
    };
  });

  // Jüngster Laufbericht.
  let report: { name: string; text: string | null } | null = null;
  if (reportsDir.status === 200 && Array.isArray(reportsDir.data)) {
    const name = latestReport(reportsDir.data.map((f: Json) => String(f.name || "")));
    if (name) report = { name, text: (await fileText(KRES, `reports/${name}`, token)).text };
  }

  const waitingPrs =
    waitingSearch.status === 200 && Array.isArray(waitingSearch.data?.items)
      ? waitingSearch.data.items.map((i: Json) => ({
          repo: String(i.repository_url || "").replace(`${API}/repos/`, ""),
          number: i.number,
          title: i.title,
          url: i.html_url,
          created_at: i.created_at,
          updated_at: i.updated_at,
          draft: Boolean(i.draft),
        }))
      : [];
  if (waitingSearch.status !== 200) warnings.push(`PR-Suche „wartet auf Thomas“: HTTP ${waitingSearch.status}`);

  return NextResponse.json({
    generated_at: new Date().toISOString(),
    source: KRES,
    canonical: false,
    note: "Ansicht aus kueper-research und den Zielrepos. Keine eigene Datenhaltung, keine Freigaben.",
    warnings,
    requests_updated_at: requestsUpdated,
    requests: requestsOut,
    waiting_prs: waitingPrs,
    decisions: decisionsFile.text ? parseDecisions(decisionsFile.text) : [],
    backlog: backlogFile.text ? parseBacklog(backlogFile.text) : [],
    report,
  });
}
