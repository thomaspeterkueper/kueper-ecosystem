#!/usr/bin/env python3
"""Declarative fail-closed external-check gate for PR review completion."""
from __future__ import annotations
import base64, fnmatch, json, os, subprocess, tempfile
from pathlib import Path
from typing import Any, Callable
import schema_compat
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY_PATH = ROOT / "registry" / "merge-gates.json"
class MergeGateError(RuntimeError): pass

DEFAULT_PROJECTS_PATH = ROOT / "registry" / "projects.json"

def registered_repositories(path: Path = DEFAULT_PROJECTS_PATH) -> list[str]:
    """Volle Namen (owner/name) aller Repos aus registry/projects.json."""
    data = json.loads(path.read_text(encoding="utf-8")); projects = data.get("projects") if isinstance(data, dict) else None
    if not isinstance(projects, list): raise MergeGateError("project registry has no projects array")
    return [str(p["repository"]) for p in projects if isinstance(p, dict) and isinstance(p.get("repository"), str) and p["repository"].count("/") == 1]

def resolve_repository(argument: str, projects_path: Path = DEFAULT_PROJECTS_PATH) -> str | None:
    """Repo-Argument auf genau ein registriertes Repo (owner/name) auflösen, ohne Groß-/Kleinschreibung.

    Fail-closed (EXT-KRES-ECO-20261211-006): Ein Kurzname wird nur übernommen, wenn er genau
    einen Eintrag trifft; unbekannte oder mehrdeutige Namen ergeben None und sperren."""
    text = str(argument or "").strip().casefold()
    if not text or text.count("/") > 1: return None
    repos = registered_repositories(projects_path)
    if "/" in text:
        owner, name = text.split("/")
        if not owner or not name: return None
        matches = [r for r in repos if r.casefold() == text]
    else:
        matches = [r for r in repos if r.split("/")[1].casefold() == text]
    return matches[0] if len(matches) == 1 else None

def load_policy(repository: str, path: Path = DEFAULT_POLICY_PATH) -> dict[str, Any] | None:
    data = json.loads(path.read_text(encoding="utf-8")); policies = data.get("policies")
    if not isinstance(policies, list): raise MergeGateError("merge gate registry has no policies array")
    wanted = str(repository or "").strip().casefold()
    matches = [p for p in policies if isinstance(p, dict) and str(p.get("repository") or "").casefold() == wanted]
    if len(matches) > 1: raise MergeGateError(f"multiple merge gate policies for {repository}")
    return matches[0] if matches else None

def _output_text(run: dict[str, Any]) -> str:
    output = run.get("output") if isinstance(run.get("output"), dict) else {}
    return "\n".join(str(output.get(k) or "") for k in ("title", "summary", "text")).casefold()

def build_not_needed(rule: dict[str, Any] | None, changed_files: list[str] | None) -> bool:
    """True, wenn jede geänderte Datei unter eine Ausnahme fällt (Thomas, 13.12.2026).

    Spiegelt das Vercel-Ignore-Skript des Zielrepos: Ändert ein PR nur solche
    Dateien, würde Vercel ohnehin nicht bauen. Fail-closed: keine Regel, keine
    oder unvollständige Dateiliste -> False."""
    if not rule or not changed_files:
        return False
    prefixes = tuple(str(p) for p in rule.get("prefixes") or [])
    globs = [str(g) for g in rule.get("globs") or []]
    return all(f.startswith(prefixes) or any(fnmatch.fnmatchcase(f, g) for g in globs) for f in changed_files)

def evaluate(policy: dict[str, Any], head_sha: str, status_payload: dict[str, Any], check_payload: dict[str, Any], skipped_fallback: Callable[[], list[str]] | None = None, changed_files: list[str] | None = None) -> dict[str, Any]:
    if policy.get("mode") != "fail-closed": raise MergeGateError("only fail-closed merge gate mode is supported")
    if str(status_payload.get("sha") or "").lower() != head_sha.lower(): return {"allowed": False, "reason": "stale-status-head", "details": []}
    check_runs, statuses = check_payload.get("check_runs"), status_payload.get("statuses")
    if not isinstance(check_runs, list) or not isinstance(statuses, list): return {"allowed": False, "reason": "unreadable-check-payload", "details": []}
    required = policy.get("required")
    if not isinstance(required, list) or not required: return {"allowed": False, "reason": "empty-required-check-policy", "details": []}
    details=[]; fallback_problems: list[str] | None = None
    for requirement in required:
        if not isinstance(requirement, dict): return {"allowed": False, "reason": "invalid-required-check-policy", "details": details}
        req_id=str(requirement.get("id") or "unnamed"); source=requirement.get("source")
        if source == "commit_status":
            matches=[s for s in statuses if isinstance(s,dict) and str(s.get("context") or "")==str(requirement.get("context") or "")]
            if not matches and build_not_needed(requirement.get("not_needed_if_only"),changed_files):
                # Kein Status, weil nichts zu bauen ist: nur Workflows, Tests, Doku usw. geändert.
                details.append({"id":req_id,"state":"not-needed"}); continue
            if len(matches)!=1: return {"allowed":False,"reason":f"required-check-{req_id}-missing-or-ambiguous","details":details+[{"id":req_id,"matches":len(matches)}]}
            state=str(matches[0].get("state") or "").lower(); details.append({"id":req_id,"state":state})
            if state!="success": return {"allowed":False,"reason":f"required-check-{req_id}-{state or 'unknown'}","details":details}
        elif source == "check_run":
            matches=[r for r in check_runs if isinstance(r,dict) and str(r.get("name") or "")==str(requirement.get("name") or "")]
            if len(matches)!=1: return {"allowed":False,"reason":f"required-check-{req_id}-missing-or-ambiguous","details":details+[{"id":req_id,"matches":len(matches)}]}
            run=matches[0]; run_head=str(run.get("head_sha") or "").lower()
            if run_head!=head_sha.lower(): return {"allowed":False,"reason":f"required-check-{req_id}-stale-head","details":details+[{"id":req_id,"head_sha":run_head}]}
            status=str(run.get("status") or "").lower(); conclusion=str(run.get("conclusion") or "").lower(); details.append({"id":req_id,"status":status,"conclusion":conclusion})
            if status!="completed": return {"allowed":False,"reason":f"required-check-{req_id}-incomplete","details":details}
            if conclusion=="skipped" and requirement.get("skipped_fallback")=="schema-compat" and skipped_fallback is not None:
                # Ersatzprüfung statt übersprungener Vorschau; jeder Befund blockiert.
                if fallback_problems is None: fallback_problems=skipped_fallback()
                details[-1]["fallback"]="schema-compat"
                if fallback_problems:
                    details[-1]["problems"]=fallback_problems[:20]
                    return {"allowed":False,"reason":f"required-check-{req_id}-skipped-schema-compat","details":details}
            elif conclusion!="success": return {"allowed":False,"reason":f"required-check-{req_id}-{conclusion or 'unknown'}","details":details}
            text=_output_text(run)
            for pattern in requirement.get("reject_output_patterns") or []:
                if str(pattern).casefold() in text: return {"allowed":False,"reason":f"required-check-{req_id}-output-error","details":details}
        else: return {"allowed":False,"reason":f"required-check-{req_id}-unknown-source","details":details}
    return {"allowed":True,"reason":"all-required-checks-green","details":details}

def _run_json(args:list[str])->dict[str,Any]:
    env=os.environ.copy(); token=env.get("KUEPER_BOT_TOKEN") or env.get("GITHUB_TOKEN")
    if token: env["GH_TOKEN"]=token
    cp=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,check=False)
    if cp.returncode!=0: raise MergeGateError(f"command failed ({cp.returncode}): {(cp.stdout or '')[-2000:]}")
    try: return json.loads(cp.stdout or "{}")
    except json.JSONDecodeError as exc: raise MergeGateError("invalid JSON from GitHub") from exc

def _git(root:Path, *args:str)->str:
    env=os.environ.copy(); env["GIT_TERMINAL_PROMPT"]="0"
    token=env.get("KUEPER_BOT_TOKEN") or env.get("GITHUB_TOKEN")
    if token:
        # Token nur über die Umgebung, nie in Argumenten oder URLs.
        auth=base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env.update(GIT_CONFIG_COUNT="1",GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {auth}")
    cp=subprocess.run(["git",*args],cwd=root,text=True,encoding="utf-8",errors="replace",stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,check=False,timeout=300)
    if cp.returncode!=0: raise MergeGateError(f"git {args[0]} failed ({cp.returncode})")
    return cp.stdout

def schema_compat_problems(repository:str, head_sha:str, base_ref:str, config:dict[str,Any])->list[str]:
    """Befunde der Ersatzprüfung. Nicht lesbar heißt: ein Befund, also blockiert."""
    blocked=config.get("blocked_paths"); migrations=config.get("migrations_dir")
    if not blocked or not migrations: return ["schema_compat nicht konfiguriert"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); _git(root,"init","-q"); _git(root,"remote","add","origin",f"https://github.com/{repository}")
            _git(root,"config","remote.origin.promisor","true"); _git(root,"config","remote.origin.partialclonefilter","blob:none")
            _git(root,"fetch","-q","--filter=blob:none","origin",f"+refs/heads/{base_ref}:refs/gate/base",head_sha)
            merge_base=_git(root,"merge-base","refs/gate/base",head_sha).strip()
            # --no-renames: Umbenennung zählt als Löschen und Anlegen, beide Pfade werden geprüft.
            rows=_git(root,"diff","--no-renames","--name-status","-z",merge_base,head_sha).split("\0")[:-1]
            changes=[]
            for status,path in zip(rows[::2],rows[1::2]):
                text=path.endswith(schema_compat.CODE+(".py",".sh")) or bool(schema_compat.WORKFLOW.match(path))
                old=_git(root,"show",f"{merge_base}:{path}") if text and status!="A" else ""
                new=_git(root,"show",f"{head_sha}:{path}") if text and status!="D" else ""
                changes.append((path,old,new))
            _git(root,"sparse-checkout","set","--no-cone",f"/{migrations.strip('/')}/*.sql"); _git(root,"checkout","-q","refs/gate/base")
            files=sorted((root/migrations).glob("*.sql"))
            if not files: return ["keine Migrationen auf dem Ziel-Branch gefunden"]
            schema=schema_compat.parse_schema([f.read_text(encoding="utf-8") for f in files])
            return schema_compat.check_changes(schema,changes,list(blocked),config.get("ci_workflow_exemption"))
    except Exception as exc:  # noqa: BLE001 – fail-closed: jeder Fehler blockiert
        return [f"Ersatzprüfung fehlgeschlagen: {type(exc).__name__}: {str(exc)[:200]}"]

def changed_files(repository:str, number:int|str)->list[str]|None:
    """Dateien des PR über REST. None, wenn die Liste nicht vollständig lesbar ist."""
    env=os.environ.copy(); token=env.get("KUEPER_BOT_TOKEN") or env.get("GITHUB_TOKEN")
    if token: env["GH_TOKEN"]=token
    cp=subprocess.run(["gh","api","--paginate",f"repos/{repository}/pulls/{number}/files?per_page=100","--jq",".[].filename"],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,check=False)
    if cp.returncode!=0: return None
    files=[l for l in cp.stdout.splitlines() if l.strip()]
    # GitHub liefert höchstens 3000 Dateien; dann ist die Liste nicht vollständig.
    return files if 0<len(files)<3000 else None

def _is_permission_denied(message:str)->bool:
    text=message.casefold()
    return "http 403" in text or "resource not accessible" in text

def evaluate_pr(repository:str, pr_url:str, policy_path:Path=DEFAULT_POLICY_PATH, projects_path:Path=DEFAULT_PROJECTS_PATH)->dict[str,Any]:
    resolved=resolve_repository(repository,projects_path)
    if resolved is None: return {"allowed":False,"reason":"unknown-repository","details":[{"repository":repository}],"head_sha":None}
    repository=resolved; policy=load_policy(repository,policy_path)
    if policy is None: return {"allowed":True,"reason":"no-required-check-policy","details":[],"head_sha":None}
    meta=_run_json(["gh","pr","view",pr_url,"--json","headRefOid,state,baseRefName"])
    if str(meta.get("state") or "").upper()!="OPEN": return {"allowed":False,"reason":"pr-not-open","details":[],"head_sha":meta.get("headRefOid")}
    head_sha=str(meta.get("headRefOid") or "").strip()
    if not head_sha: return {"allowed":False,"reason":"missing-current-head","details":[],"head_sha":None}
    status_payload=_run_json(["gh","api",f"repos/{repository}/commits/{head_sha}/status"])
    try:
        check_payload=_run_json(["gh","api","-H","Accept: application/vnd.github+json",f"repos/{repository}/commits/{head_sha}/check-runs"])
    except MergeGateError as exc:
        if not _is_permission_denied(str(exc)): raise
        # Fail-closed, aber kein Absturz: Ein Token ohne Leserecht auf Check-Runs blockiert das Gate,
        # statt den ganzen Review-Lauf mit REVIEW_ERROR rot zu machen. Owner-Handlung: Token-Rechte.
        return {"allowed":False,"reason":"unreadable-check-payload","details":[{"error":"check-runs-permission-denied","repository":repository}],"head_sha":head_sha}
    config=policy.get("schema_compat"); base_ref=str(meta.get("baseRefName") or "")
    fallback=(lambda: schema_compat_problems(repository,head_sha,base_ref,config)) if isinstance(config,dict) and base_ref else None
    files=changed_files(repository,pr_url.rstrip("/").split("/")[-1])
    result=evaluate(policy,head_sha,status_payload,check_payload,fallback,files); result["head_sha"]=head_sha; return result

def main()->int:
    """Gate für einen PR nur über REST (Claude-Läufe): merge_gate.py <owner/repo> <nummer>. Ändert nichts.

    Das Repo muss in registry/projects.json stehen; ein Kurzname wird nur bei eindeutigem Treffer aufgelöst,
    sonst allowed false (unknown-repository)."""
    import sys
    if len(sys.argv)!=3: print(main.__doc__); return 2
    repository,number=resolve_repository(sys.argv[1]),int(sys.argv[2])
    if repository is None: print(json.dumps({"allowed":False,"reason":"unknown-repository","repository":sys.argv[1]})); return 1
    policy=load_policy(repository)
    if policy is None: print(json.dumps({"allowed":True,"reason":"no-required-check-policy"})); return 0
    pr=_run_json(["gh","api",f"repos/{repository}/pulls/{number}"]); head_sha=pr["head"]["sha"]
    if pr["state"]!="open": print(json.dumps({"allowed":False,"reason":"pr-not-open"})); return 1
    status=_run_json(["gh","api",f"repos/{repository}/commits/{head_sha}/status"])
    checks=_run_json(["gh","api",f"repos/{repository}/commits/{head_sha}/check-runs?per_page=100"])
    config=policy.get("schema_compat")
    fallback=(lambda: schema_compat_problems(repository,head_sha,pr["base"]["ref"],config)) if isinstance(config,dict) else None
    result=evaluate(policy,head_sha,status,checks,fallback,changed_files(repository,number)); result["head_sha"]=head_sha
    print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result["allowed"] else 1

if __name__=="__main__": raise SystemExit(main())
