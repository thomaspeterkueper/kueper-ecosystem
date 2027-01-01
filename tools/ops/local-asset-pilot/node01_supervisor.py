"""KUEPER Local Asset Pilot v0.1.0; fixed existing offline jobs only."""
import hashlib, json, os, sqlite3, subprocess, sys, time, tempfile
from pathlib import Path
C=Path(__file__).resolve().parent
D=C.parent/"data"
PY=Path(r"C:\Program Files\Python312\python.exe")
EXPECTED={"19a8e9ca9d7ab0cd83369706":"lunar-slate","f651de5b601fd138273ec9fb":"mars-ochre","278f7f3972015c78a1a013d3":"polar-ivory"}
PINS={PY:"4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a",
      C/"batch_worker.py":"3a29e543847071a0c27ec594663d087e803fdae193f35f2209648df3a9bbd804",
      C/"approved-inputs.json":"2b4970c161a2b9939b42d72583c6b9d85361904c9f6e61a6ed1fa4a3a7713365"}
FILES={"habitat.blend","habitat.glb","preview.png","validation.json"}
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def now():return time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
def safe_file(p):
    if p.is_symlink() or p.is_junction() or not p.is_file():raise RuntimeError("unexpected path")
    return p
def snapshot():
    with sqlite3.connect((D/"batch.sqlite").as_uri()+"?mode=ro",uri=True,timeout=5) as db:
        rows=db.execute("SELECT id,variant,state,attempts,lease FROM jobs").fetchall()
    if len(rows)!=3 or {i:v for i,v,*_ in rows}!=EXPECTED:raise RuntimeError("unexpected job inventory")
    for i,v,s,a,l in rows:
        if s not in {"pending","running","done","quarantine"}:raise RuntimeError("unexpected state")
        if s=="done":
            root=D/"results"/i
            if root.is_symlink() or root.is_junction():raise RuntimeError("unexpected result path")
            receipt=json.loads(safe_file(root/"receipt.json").read_text(encoding="utf-8"))
            if receipt["job_id"]!=i or receipt["variant"]!=v or set(receipt["sha256"])!=FILES:raise RuntimeError("bad receipt")
            if any(digest(safe_file(root/n))!=receipt["sha256"][n] for n in FILES):raise RuntimeError("outcome hash mismatch")
    return rows
def save(report):
    with tempfile.NamedTemporaryFile(dir=D,prefix="health-",suffix=".tmp",delete=False,mode="w",encoding="utf-8") as f:
        name=f.name;json.dump(report,f,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(name,D/"supervisor-health.json")
def main():
    report={"version":"0.1.0","scope":"local-only fixed asset pilot","started_utc":now(),"status":"error","dispatch":False}
    rc=1
    try:
        who=subprocess.run([r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=5).stdout
        if b"S-1-5-19" not in who:raise RuntimeError("wrong account")
        report["account_sid"]="S-1-5-19"
        for p,h in PINS.items():
            if digest(safe_file(p))!=h:raise RuntimeError("pinned runtime mismatch")
        if any(p.is_symlink() or p.is_junction() for p in (C,D,D/"results")):raise RuntimeError("unexpected runtime path")
        rows=snapshot()
        if (D/"drain.flag").exists():
            report["status"]="drained";rc=0
        elif any(s=="quarantine" for i,v,s,a,l in rows):
            raise RuntimeError("job quarantined; no automatic retry")
        elif any(s=="running" and l is not None and l>time.time() for i,v,s,a,l in rows):
            report["status"]="busy";rc=0
        elif any(s!="done" for i,v,s,a,l in rows):
            if any(a>=3 for i,v,s,a,l in rows if s!="done"):raise RuntimeError("retry limit")
            report["dispatch"]=True
            env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES") if k in os.environ}
            env["PATH"]=r"C:\Windows\System32;C:\Program Files\Python312"
            with (D/"supervisor-worker.log").open("ab") as log:
                subprocess.run([str(PY),"-I","-B",str(C/"batch_worker.py")],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=510)
            rows=snapshot()
            if any(s!="done" for i,v,s,a,l in rows):raise RuntimeError("batch incomplete")
            report["status"]="healthy";rc=0
        else:
            report["status"]="healthy";rc=0
        report["jobs"]=[{"id":i,"variant":v,"state":s,"attempts":a} for i,v,s,a,l in rows]
    except Exception as e:
        report["error"]=type(e).__name__+": "+str(e)[:250]
    report["finished_utc"]=now()
    save(report)
    return rc
if __name__=="__main__":sys.exit(main())
