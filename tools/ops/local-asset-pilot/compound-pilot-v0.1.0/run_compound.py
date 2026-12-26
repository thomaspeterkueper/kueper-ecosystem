import hashlib,json,os,struct,subprocess,tempfile,time
from pathlib import Path
C=Path(__file__).resolve().parent; R=C.parents[1]; D=R/"data"; PY=Path(r"C:\Program Files\Python312\python.exe")
B=R/"code"/"blender"/"blender-4.5.17-windows-x64"/"blender.exe"
SCRIPT=C/"generate_compound.py"
H=R/"code"/"habitat-base.blend";U=D/"utility-pilot-v0.1.0"/"utility.blend"
pins=[(B,"069aa91b6ecd38a3ff3c817ffb342f75dace53c757634c659e05b0349469c2d1"),(SCRIPT,"71e2992c71528deae953cd030b56f4b95e3c82970c19586b53246ea440f99257"),(PY,"4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"),(H,"9926e304ba4068d544430a5f40ca6746d2997270f4a4b7208891eaae4a30383f"),(U,"ec0fbb23272f7770d58f4b23773f136726f8ae5c94ea2a4ef02313510fc7e183")]
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
dest=D/"compound-pilot-v0.1.0"
if dest.exists() or (D/"drain.flag").exists():raise RuntimeError("existing or maintenance")
who=subprocess.run([r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=5).stdout
if b"S-1-5-19" not in who:raise RuntimeError("incorrect identity")
for p,h in pins:
    if p.is_symlink() or p.is_junction() or hashfile(p)!=h:raise RuntimeError("pin mismatch")
env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES") if k in os.environ}
env["PATH"]=r"C:\Windows\System32;C:\Program Files\Python312"
start=time.monotonic()
with (D/"compound-v010-run.log").open("xb") as log:
    stage=Path(tempfile.mkdtemp(prefix="compound-v010-stage-",dir=D))
    subprocess.run([str(B),"--background","--factory-startup","--offline-mode","--disable-autoexec","--python-exit-code","1","--python",str(SCRIPT),"--",str(H),str(U),str(stage)],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=420)
    result={}
    for name in ("compound-map.png","compound-exterior.png","compound.blend","compound.glb","manifest.json"):
        p=stage/name
        if not p.is_file() or p.stat().st_size==0:raise RuntimeError("missing output")
        if name.endswith(".png"):
            hdr=p.read_bytes()[:33]; wh=(768,768) if name=="compound-map.png" else (1280,960)
            if hdr[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB",hdr[16:26])!=(*wh,8,6):raise RuntimeError("invalid RGBA PNG")
        result[name]={"sha256":hashfile(p),"bytes":p.stat().st_size}
    p=stage/"compound.glb"
    with p.open("rb") as f:
        magic,version,length=struct.unpack("<4sII",f.read(12)); n,t=struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or version!=2 or length!=p.stat().st_size or t!=b"JSON" or n>length-20:raise RuntimeError("invalid GLB header")
        doc=json.loads(f.read(n))
    if not doc.get("meshes") or len(doc.get("nodes",[]))<4 or doc.get("cameras"):raise RuntimeError("unexpected GLB content")
    (stage/"receipt.json").write_text(json.dumps({"status":"candidate only, structural header check, no map integration or publication","seconds":round(time.monotonic()-start,2),"account_sid":"S-1-5-19","inputs":{"habitat":pins[3][1],"utility":pins[4][1]},"glb_meshes":len(doc["meshes"]),"glb_nodes":len(doc["nodes"]),"files":result},indent=2),encoding="utf-8")
    if dest.exists():raise RuntimeError("destination conflict")
    stage.rename(dest)
