import hashlib,json,os,struct,subprocess,tempfile,time
from pathlib import Path
C=Path(__file__).resolve().parent; R=C.parents[1]; D=R/"data"; PY=Path(r"C:\Program Files\Python312\python.exe")
B=R/"code"/"blender"/"blender-4.5.17-windows-x64"/"blender.exe";SCRIPT=C/"generate_water.py"
pins=[(B,"069aa91b6ecd38a3ff3c817ffb342f75dace53c757634c659e05b0349469c2d1"),(SCRIPT,"211d9cea18f599c80d46c9441f97296cd1dbf07c51e42b9e2aaa16c360d4856d"),(PY,"4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a")]
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
dest=D/"water-pilot-v0.1.1"
if dest.exists() or (D/"drain.flag").exists():raise RuntimeError("existing or maintenance")
who=subprocess.run([r"C:\Windows\System32\whoami.exe","/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=5).stdout
if b"S-1-5-19" not in who:raise RuntimeError("incorrect identity")
for p,h in pins:
    if p.is_symlink() or p.is_junction() or hashfile(p)!=h:raise RuntimeError("pin mismatch")
env={k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES") if k in os.environ}
env["PATH"]=r"C:\Windows\System32;C:\Program Files\Python312"
start=time.monotonic()
with (D/"water-v011-run.log").open("xb") as log:
    stage=Path(tempfile.mkdtemp(prefix="water-v011-stage-",dir=D))
    subprocess.run([str(B),"--background","--factory-startup","--offline-mode","--disable-autoexec","--python-exit-code","1","--python",str(SCRIPT),"--",str(stage)],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=420)
    result={}
    for name in ("water-map-default.png","water-map-wide.png","water-exterior.png","water-cutaway.png","water.blend","water.glb","manifest.json"):
        p=stage/name
        if not p.is_file() or p.stat().st_size==0:raise RuntimeError("missing output")
        if name.endswith(".png"):
            hdr=p.read_bytes()[:33];wh=(768,768) if "-map-" in name else (1280,960)
            if hdr[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB",hdr[16:26])!=(*wh,8,6):raise RuntimeError("bad PNG")
        result[name]={"sha256":hashfile(p),"bytes":p.stat().st_size}
    p=stage/"water.glb"
    with p.open("rb") as f:
        magic,version,length=struct.unpack("<4sII",f.read(12));n,t=struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or version!=2 or length!=p.stat().st_size or t!=b"JSON" or n>length-20:raise RuntimeError("bad GLB header")
        doc=json.loads(f.read(n))
    if len(doc.get("meshes",[]))!=11 or doc.get("cameras"):raise RuntimeError("unexpected GLB content")
    tris=0
    for m in doc["meshes"]:
        for pr in m["primitives"]:
            ix=pr.get("indices")
            if pr.get("mode",4)!=4 or ix is None:raise RuntimeError("unexpected primitive")
            tris+=doc["accessors"][ix]["count"]//3
    (stage/"receipt.json").write_text(json.dumps({"status":"candidate only; structural GLB preflight, no integration or publication","seconds":round(time.monotonic()-start,2),"account_sid":"S-1-5-19","glb_meshes":len(doc["meshes"]),"glb_nodes":len(doc["nodes"]),"glb_triangles":tris,"files":result},indent=2),encoding="utf-8")
    if dest.exists():raise RuntimeError("destination conflict")
    stage.rename(dest)
