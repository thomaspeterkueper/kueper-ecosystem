import { NextRequest, NextResponse } from "next/server";
import {
  latestReport,
  parseBacklog,
  parseDecisions,
} from "../../../internal/research/research-parse";
import { effectiveReleases, type ReleaseRequest } from "../../../internal/research/owner-shared";
import { verifyOwnerEvidence, type OwnerKey } from "./owner-verify";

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

  // Owner-Schlüssel und Freigaberegister (ECO-ARC-0044).
  const readDir = async (dir: string): Promise<Json[]> => {
    const r = await gh(`/repos/${KRES}/contents/${dir}`, token);
    if (r.status !== 200 || !Array.isArray(r.data)) return [];
    const files = r.data.filter((f: Json) => String(f.name).endsWith(".json"));
    const out = await Promise.all(files.map((f: Json) => fileText(KRES, `${dir}/${f.name}`, token)));
    return out.flatMap((x) => {
      if (!x.text) return [];
      try {
        return [JSON.parse(x.text)];
      } catch {
        warnings.push(`${dir}: ungültiges JSON`);
        return [];
      }
    });
  };
  const keysFile = await fileText(KRES, "research/releases/owner-keys.json", token);
  let ownerKeys: OwnerKey[] = [];
  if (keysFile.text) {
    try {
      ownerKeys = JSON.parse(keysFile.text).keys ?? [];
    } catch {
      warnings.push("owner-keys.json ist kein gültiges JSON.");
    }
  }
  const [relRequests, relDecisions, relRevocations, ownerDecisions] = await Promise.all([
    readDir("research/releases/requests"),
    readDir("research/releases/decisions"),
    readDir("research/releases/revocations"),
    readDir("research/decisions"),
  ]);
  const check = (rec: Json) => {
    const v = verifyOwnerEvidence(rec?.signed_payload, rec?.owner_evidence, ownerKeys);
    return v.ok ? { valid: true, key_id: v.key.key_id } : { valid: false, reason: v.reason };
  };
  const decisionsChecked = relDecisions.map((d) => ({ ...d, check: check(d) }));
  const revocationsChecked = relRevocations.map((d) => ({ ...d, check: check(d) }));
  const ownerDecisionsChecked = ownerDecisions.map((d) => ({ id: d.id, title: d?.signed_payload?.title, check: check(d) }));
  for (const d of [...decisionsChecked, ...revocationsChecked, ...ownerDecisionsChecked]) {
    if (!d.check.valid) warnings.push(`${d.id}: Signatur ungültig (${(d.check as Json).reason}) – zählt nicht.`);
  }
  const releases = effectiveReleases(
    relRequests as ReleaseRequest[],
    decisionsChecked.filter((d) => d.check.valid),
    revocationsChecked.filter((d) => d.check.valid),
    new Date()
  );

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
    note: "Ansicht aus kueper-research und den Zielrepos. Keine eigene Datenhaltung; Owner-Einträge gelten nur mit gültiger Passkey-Signatur.",
    warnings,
    requests_updated_at: requestsUpdated,
    requests: requestsOut,
    waiting_prs: waitingPrs,
    decisions: decisionsFile.text ? parseDecisions(decisionsFile.text) : [],
    backlog: backlogFile.text ? parseBacklog(backlogFile.text) : [],
    report,
    owner_keys: ownerKeys.map((k) => ({ key_id: k.key_id, label: k.label, status: k.status, credential_id: k.credential_id, rp_id: k.rp_id, origin: k.origin, added_at: k.added_at, confirmed_by: k.confirmed_by ?? null })),
    releases: {
      requests: relRequests,
      decisions: decisionsChecked,
      revocations: revocationsChecked,
      effective: releases,
    },
    owner_decisions: ownerDecisionsChecked,
  });
}
