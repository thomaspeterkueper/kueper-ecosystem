// Server-only GitHub-Helfer für die interne Forschungsübersicht (ECO-ARC-0043/0044).
const API = "https://api.github.com";

export type Gh = { status: number; data: any };

export async function gh(path: string, token: string, init: { method?: string; body?: unknown } = {}): Promise<Gh> {
  const res = await fetch(API + path, {
    method: init.method ?? "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    },
    body: init.body ? JSON.stringify(init.body) : undefined,
    cache: "no-store",
  });
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  return { status: res.status, data };
}

export async function fileAt(repo: string, path: string, token: string, ref?: string): Promise<{ status: number; text: string | null; sha: string | null }> {
  const r = await gh(`/repos/${repo}/contents/${encodeURI(path)}${ref ? `?ref=${ref}` : ""}`, token);
  if (r.status !== 200 || typeof r.data?.content !== "string") return { status: r.status, text: null, sha: null };
  return { status: 200, text: Buffer.from(r.data.content, "base64").toString("utf-8"), sha: r.data.sha };
}

export async function listDir(repo: string, path: string, token: string, ref?: string): Promise<string[]> {
  const r = await gh(`/repos/${repo}/contents/${encodeURI(path)}${ref ? `?ref=${ref}` : ""}`, token);
  if (r.status !== 200 || !Array.isArray(r.data)) return [];
  return r.data.map((f: any) => String(f.name || ""));
}

export class GitWriteError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

/** Legt einen Commit mit mehreren Dateien auf dem Branch an (nur Vorspulen, nie Force).
 * build() bekommt den aktuellen Head und liefert die Dateien; bei Wettlauf wird bis zu
 * dreimal neu gelesen und neu gebaut. */
export async function commitFiles(
  repo: string,
  branch: string,
  token: string,
  build: (headSha: string) => Promise<{ files: { path: string; content: string }[]; message: string }>
): Promise<{ commit: string; files: string[] }> {
  for (let attempt = 0; attempt < 3; attempt++) {
    const ref = await gh(`/repos/${repo}/git/ref/heads/${branch}`, token);
    if (ref.status !== 200) throw new GitWriteError(`Branch ${branch} nicht lesbar (HTTP ${ref.status})`, ref.status);
    const head = ref.data.object.sha as string;
    const commit = await gh(`/repos/${repo}/git/commits/${head}`, token);
    if (commit.status !== 200) throw new GitWriteError(`Commit nicht lesbar (HTTP ${commit.status})`, commit.status);
    const { files, message } = await build(head);
    const tree = [];
    for (const f of files) {
      const blob = await gh(`/repos/${repo}/git/blobs`, token, { method: "POST", body: { content: f.content, encoding: "utf-8" } });
      if (blob.status !== 201) throw new GitWriteError(`Schreiben nicht erlaubt (Blob, HTTP ${blob.status}) – das Server-Token braucht Schreibrecht auf ${repo}`, blob.status);
      tree.push({ path: f.path, mode: "100644", type: "blob", sha: blob.data.sha });
    }
    const t = await gh(`/repos/${repo}/git/trees`, token, { method: "POST", body: { base_tree: commit.data.tree.sha, tree } });
    if (t.status !== 201) throw new GitWriteError(`Tree fehlgeschlagen (HTTP ${t.status})`, t.status);
    const c = await gh(`/repos/${repo}/git/commits`, token, { method: "POST", body: { message, tree: t.data.sha, parents: [head] } });
    if (c.status !== 201) throw new GitWriteError(`Commit fehlgeschlagen (HTTP ${c.status})`, c.status);
    const upd = await gh(`/repos/${repo}/git/refs/heads/${branch}`, token, { method: "PATCH", body: { sha: c.data.sha, force: false } });
    if (upd.status === 200) return { commit: c.data.sha, files: files.map((f) => f.path) };
    if (upd.status !== 422) throw new GitWriteError(`Branch-Update fehlgeschlagen (HTTP ${upd.status})`, upd.status);
  }
  throw new GitWriteError("Branch hat sich dreimal während des Schreibens geändert", 409);
}
