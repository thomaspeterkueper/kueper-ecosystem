"""Original procedural solar field, visual candidate only."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise RuntimeError("expected staging path")
out=Path(args[0]).resolve(strict=True)
root=Path(__file__).resolve().parents[2]/"data"
if out.parent!=root or not out.name.startswith("solar-v010-stage-"):raise RuntimeError("invalid output")
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1
def material(name,col,rough=.6,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal;return m
mats=[material("anodized frame",(.48,.52,.52),.43,.65),material("dark support",(.115,.145,.16),.65,.4),material("PV blue A",(.022,.069,.132),.28,.26),material("PV blue B",(.033,.095,.166),.3,.28),material("PV silver grid",(.21,.30,.37),.42,.5),material("dust ceramic",(.49,.35,.26),.8),material("service ceramic",(.64,.65,.61),.65),material("muted orange",(.69,.31,.075),.56),material("cable dark",(.045,.054,.06),.8),material("status blue",(.12,.42,.55),.45)]
class Mesh:
    def __init__(self):self.v=[];self.f=[];self.mi=[]
    def box(self,center,dims,mat,transform=None):
        x,y,z=center;a,b,c=[q/2 for q in dims]
        pts=[(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),(x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
        i=len(self.v);self.v += [tuple(transform@Vector(p)) if transform is not None else p for p in pts]
        self.f += [tuple(i+k for k in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]];self.mi += [mat]*6
    def create(self,name):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
        for m in mats:me.materials.append(m)
        for p,i in zip(me.polygons,self.mi):p.material_index=i
        o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o
pitch=math.radians(24)
tables=[]
for row,y in enumerate((-11,0,11)):
    for col,x in enumerate((-20,-10,0,10,20)):
        # Table as one explicit mesh object with individual cell/frame geometry.
        b=Mesh();tr=Matrix.Translation(Vector((x,y,1.9)))@Matrix.Rotation(pitch,4,"X")
        b.box((0,0,-.07),(8.2,4.5,.14),1,tr)
        for xx in (-4.12,4.12):b.box((xx,0,.065),(.12,4.62,.15),0,tr)
        for yy in (-2.28,2.28):b.box((0,yy,.065),(8.24,.12,.15),0,tr)
        for ix in range(4):
            for iy in range(2):
                cx=(ix-1.5)*2.02;cy=(iy-.5)*2.20
                b.box((cx,cy,.035),(1.96,2.14,.07),0,tr)
                b.box((cx,cy,.081),(1.88,2.06,.025),2+(ix+iy+row)%2,tr)
                for k in range(1,6):b.box((cx-.94+k*1.88/6,cy,.097),(.013,2.06,.006),4,tr)
                for k in range(1,7):b.box((cx,cy-1.03+k*2.06/7,.097),(1.88,.013,.006),4,tr)
        for dx in (-2.8,2.8):
            b.box((x+dx,y,.11),(1.05,1.05,.22),5)
            b.box((x+dx,y,.91),(.25,.25,1.72),1)
            b.box((x+dx,y,1.77),(.5,.6,.25),0)
        b.box((x,y,1.71),(6.1,.22,.20),1)
        o=b.create(f"PV_TABLE_{row+1}_{col+1}");o["role"]="fixed visual panel table";o["pitch_deg"]=24
        tables.append({"id":o.name,"center_enu_m":[x,y,0],"fixed_visual_tilt_deg":24,"panel_count":8})
infra=Mesh()
# buried-route visual covers, end cabinets, separate service deck; no electrical validation.
for y in (-11,0,11):
    infra.box((0,y-3.0,.07),(49,.21,.14),1)
    for x in (-20,-10,0,10,20):infra.box((x,y-1.5,.06),(.17,2.8,.12),8)
    infra.box((25,y-3,.12),(.85,.85,.24),5)
    infra.box((25,y-3,.65),(.64,.65,1.05),6)
    infra.box((25,y-3.34,.73),(.42,.035,.68),1)
    infra.box((25,y-3.366,1.0),(.13,.018,.08),9)
infra.box((25,-1.7,.07),(.28,24.5,.14),1)
infra.box((25,-16,.08),(.30,4.0,.16),1)
infra.box((24,-17.2,.15),(5.4,3.8,.30),5)
for x in (22.5,25.4):
    infra.box((x,-17.2,1.25),(2.2,1.65,2.2),6)
    infra.box((x,-18.04,1.25),(1.88,.08,1.86),1)
    infra.box((x,-18.09,1.7),(1.52,.04,.18),7)
    for z in (.65,.86,1.07):infra.box((x,-18.10,z),(1.5,.035,.055),0)
    infra.box((x+.73,-18.12,1.45),(.16,.06,.12),9)
infra.create("SERVICE_INFRA")
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(v) for o in s.objects if o.type=="MESH" for v in o.bound_box]
lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
if lo[0]<-30 or hi[0]>30 or lo[1]<-20 or hi[1]>20 or lo[2]<-.001:raise RuntimeError("geometry exceeds canonical reference")
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True;s.render.threads_mode="FIXED";s.render.threads=3
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("solar.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.32
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-35,-45,60),75000,35,(1,.86,.72)),((45,-30,42),44000,32,(.73,.84,1)),((16,50,55),65000,30,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,(0,0,1.5))
anchor=Vector((0,0,0));az=math.radians(53.13);ang=math.radians(32)
direction=Vector((-math.cos(az)*math.cos(ang),-math.sin(az)*math.cos(ang),math.sin(ang)))
bpy.ops.object.camera_add(location=anchor+direction*140);cam=bpy.context.object;cam.data.type="ORTHO";s.camera=cam
def map_render(name,y_top):
    cam.location=anchor+direction*140;aim(cam,anchor);cam.data.ortho_scale=1
    s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100
    bpy.context.view_layer.update()
    right=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0));xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
    y_bottom=1-y_top;scale=max(max(xs)/.46,-min(xs)/.46,max(ys)/(1-y_bottom-.04),-min(ys)/(y_bottom-.04))*1.01
    cam.data.ortho_scale=scale;cam.location+=up*((.5-y_bottom)*scale);bpy.context.view_layer.update()
    uv=world_to_camera_view(s,cam,anchor);proj=[world_to_camera_view(s,cam,p) for p in points]
    bounds=[min(p.x for p in proj),min(1-p.y for p in proj),max(p.x for p in proj),max(1-p.y for p in proj)]
    if abs(uv.x-.5)>1e-4 or abs(1-uv.y-y_top)>1e-4 or min(bounds)<.035 or max(bounds)>.965:raise RuntimeError("bad map calibration")
    s.render.filepath=str(out/name);bpy.ops.render.render(write_still=True)
    return {"file":name,"anchor_normalized":[round(uv.x,6),round(1-uv.y,6)],"camera_pitch_deg":32,"canvas_px":[768,768],"projected_bounds":bounds,"ortho_scale":scale}
default=map_render("solar-map-default.png",.82)
wide=map_render("solar-map-wide.png",.68)
cam.location=Vector((-75,-85,58));aim(cam,(0,-1,1.4));cam.data.ortho_scale=68;s.render.resolution_x=1280;s.render.resolution_y=960;s.render.filepath=str(out/"solar-exterior.png");bpy.ops.render.render(write_still=True)
meta={"id":"pilot.solar.field.001","version":"0.1.0","created":"2026-12-26","status":"noncanonical visual design candidate","entity_reference":"solar","world_reference":"mars","rights":"original procedural mesh/materials, no external assets","reference_service_envelope_m":[60,40],"reference_clearance_m":4,"actual_geometry_extent_m":[round(hi[i]-lo[i],4) for i in range(3)],"geometry_bounds_m":[lo,hi],"tables":tables,"visual_panel_count":len(tables)*8,"map_default":default,"map_wide_candidate":wide,"limits":["fixed illustrative tilt, not location-optimized","panel count and geometry do not determine energy yield, cost or capacity","not an electrical or structural design","wide anchor requires metadata-aware renderer and review","no simulation integration or publication approval"]}
(out/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"solar.blend"))
bpy.ops.object.select_all(action="DESELECT")
for o in s.objects:
    if o.type=="MESH":o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"solar.glb"),export_format="GLB",export_yup=True,export_extras=True,export_apply=True,use_selection=True)
