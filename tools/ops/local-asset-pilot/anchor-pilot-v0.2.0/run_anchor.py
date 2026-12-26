import hashlib,json,os,struct,subprocess,tempfile,time
from pathlib import Path
C=Path(__file__).resolve().parent; R=C.parents[1]; D=R/"data"; PY=Path(r"C:\Program Files\Python312\python.exe")
B=R/"code"/"blender"/"blender-4.5.17-windows-x64"/"blender.exe"
SCRIPT=C/"render_anchor.py"
models={"utility":(D/"utility-pilot-v0.1.0"/"utility.blend","ec0fbb23272f7770d58f4b23773f136726f8ae5c94ea2a4ef02313510fc7e183"),"habitat":(R/"code"/"habitat-base.blend","9926e304ba4068d544430a5f40ca6746d2997270f4a4b7208891eaae4a30383f")}
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
dest=D/"anchor-pilot-v0.2.0"
if dest.exists() or (D/"drain.flag").exists():raise RuntimeError("existing or maintenance")
who=subprocess.run([r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=5).stdout
if b"S-1-5-19" not in who:raise RuntimeError("incorrect identity")
for p,h in [(B,"069aa91b6ecd38a3ff3c817ffb342f75dace53c757634c659e05b0349469c2d1"),(SCRIPT,"38f78e8d45f766a4f7003249b54ab30bd9cf61c800008113cc6f17519ef9af20"),(PY,"4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"),*models.values()]:
    if p.is_symlink() or p.is_junction() or hashfile(p)!=h:raise RuntimeError("pin mismatch")
env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES") if k in os.environ}
env["PATH"]=r"C:\Windows\System32;C:\Program Files\Python312"
start=time.monotonic()
with (D/"anchor-v020-run.log").open("xb") as log:
    stage=Path(tempfile.mkdtemp(prefix="anchor-v020-stage-",dir=D)); result={}
    for kind,(model,h) in models.items():
        subprocess.run([str(B),"--background","--factory-startup","--offline-mode","--disable-autoexec",str(model),"--python-exit-code","1","--python",str(SCRIPT),"--",kind,str(stage)],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
        p=stage/(kind+"-map.png"); m=stage/(kind+"-anchor.json")
        header=p.read_bytes()[:33]
        if header[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB",header[16:26])!=(768,768,8,6):raise RuntimeError("expected RGBA PNG")
        result[kind]={"png_sha256":hashfile(p),"metadata_sha256":hashfile(m),"source_sha256":h,"geometry":json.loads(m.read_text(encoding="utf-8"))}
    (stage/"receipt.json").write_text(json.dumps({"status":"candidate only; no map integration or publication","seconds":round(time.monotonic()-start,2),"account_sid":"S-1-5-19","files":result},indent=2),encoding="utf-8")
    if dest.exists():raise RuntimeError("destination conflict")
    stage.rename(dest)
