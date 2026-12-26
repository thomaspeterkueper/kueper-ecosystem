"""One fixed offline utility candidate; demand/one-shot scheduler only."""
import os, sys, json, hashlib, subprocess, tempfile, time
from pathlib import Path
C=Path(__file__).resolve().parent
R=C.parents[1]; D=R/"data"; GEN=C/"generate_utility.py"
BLENDER=R/"code"/"blender"/"blender-4.5.17-windows-x64"/"blender.exe"
VALIDATOR=R/"code"/"validate_glb.py"; PY=Path(r"C:\Program Files\Python312\python.exe")
PINS={GEN:"fd8bb0ea2305ef9dcc9208cf1eed7e78a9e3b636c3e2cec8f032fe155fa34a55",BLENDER:"069aa91b6ecd38a3ff3c817ffb342f75dace53c757634c659e05b0349469c2d1",VALIDATOR:"6e66d52bc5bfb10606058ccec666736feb9811a3deb3fdeb59f0ef48a8ed938f",PY:"4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"}
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
dest=D/"utility-pilot-v0.1.0"
if dest.exists() or (D/"drain.flag").exists():raise RuntimeError("destination or maintenance flag exists")
who=subprocess.run([r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=5).stdout
if b"S-1-5-19" not in who:raise RuntimeError("wrong account")
for p,h in PINS.items():
    if p.is_symlink() or p.is_junction() or sha(p)!=h:raise RuntimeError("pin mismatch")
if any(p.is_symlink() or p.is_junction() for p in (C,R,D)):raise RuntimeError("unexpected path")
env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES") if k in os.environ}
env["PATH"]=r"C:\Windows\System32;C:\Program Files\Python312"
logpath=D/"utility-v010-run.log"
with logpath.open("xb") as log:
    stage=Path(tempfile.mkdtemp(prefix="utility-v010-stage-",dir=D))
    start=time.monotonic()
    subprocess.run([str(BLENDER),"--background","--factory-startup","--offline-mode","--disable-autoexec","--python-exit-code","1","--python",str(GEN),"--",str(stage)],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=480)
    result=subprocess.run([str(PY),"-I","-B",str(VALIDATOR),str(stage/"utility.glb")],cwd=C,env=env,capture_output=True,check=True,timeout=30)
    validation=json.loads(result.stdout)
    if validation["status"]!="structural preflight passed":raise RuntimeError("structural validation failed")
    (stage/"validation.json").write_text(json.dumps(validation,indent=2),encoding="utf-8")
    files=("utility.blend","utility.glb","exterior.png","cutaway.png","manifest.json","validation.json")
    for n in files:
        p=stage/n
        if not p.is_file() or p.stat().st_size==0 or p.is_symlink():raise RuntimeError("missing output")
    receipt={"status":"candidate only; publication unapproved","job_id":"utility-pilot-v0.1.0","account_sid":"S-1-5-19","seconds":round(time.monotonic()-start,2),"validation":validation,"input_sha256":{p.name:h for p,h in PINS.items()},"sha256":{n:sha(stage/n) for n in files}}
    (stage/"receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")
    if dest.exists():raise RuntimeError("destination conflict")
    stage.rename(dest)
