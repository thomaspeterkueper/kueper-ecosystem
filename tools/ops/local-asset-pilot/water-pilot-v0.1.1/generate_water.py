"""Original fictional water-recovery site; geometry and visual representation only."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise RuntimeError("expected staging path")
out=Path(args[0]).resolve(strict=True)
root=Path(__file__).resolve().parents[2]/"data"
if out.parent!=root or not out.name.startswith("water-v011-stage-"):raise RuntimeError("invalid output")
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1
def material(name,col,rough=.6,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal;return m
mats=[material("pale ceramic",(.68,.69,.65),.58),material("gunmetal seals",(.075,.10,.115),.68,.3),material("brushed alloy",(.42,.49,.5),.44,.55),material("dust base",(.46,.31,.22),.83),material("utility orange",(.72,.30,.065),.57),material("muted blue lines",(.07,.28,.39),.45,.2),material("water status",(.13,.46,.60),.32),material("dark window",(.03,.085,.12),.3,.25),material("filter housing",(.26,.32,.34),.6,.25),material("walkway",(.22,.24,.25),.8)]
class Mesh:
    def __init__(self):self.v=[];self.f=[];self.mi=[]
    def add(self,verts,faces,mat):
        i=len(self.v);self.v.extend([tuple(v) for v in verts]);self.f.extend(tuple(i+k for k in f) for f in faces);self.mi.extend([mat]*len(faces))
    def box(self,c,d,mat):
        x,y,z=c;a,b,e=[q/2 for q in d]
        self.add([(x-a,y-b,z-e),(x+a,y-b,z-e),(x+a,y+b,z-e),(x-a,y+b,z-e),(x-a,y-b,z+e),(x+a,y-b,z+e),(x+a,y+b,z+e),(x-a,y+b,z+e)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def lathe(self,x,y,profile,mat,n=40):
        v=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z) for z,r in profile for i in range(n)]
        f=[tuple(reversed(range(n)))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]+[tuple(range((len(profile)-1)*n,len(profile)*n))]
        self.add(v,f,mat)
    def pipe(self,a,b,r,mat,n=16):
        a,b=Vector(a),Vector(b);d=b-a
        if d.length<1e-5:return
        rot=d.to_track_quat("Z","Y");v=[(a if j==0 else b)+rot@Vector((r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),0)) for j in range(2) for i in range(n)]
        self.add(v,[tuple(reversed(range(n)))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n,2*n))],mat)
    def path(self,pts,r,mat):
        for a,b in zip(pts,pts[1:]):self.pipe(a,b,r,mat)
    def create(self,name):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
        for m in mats:me.materials.append(m)
        for p,i in zip(me.polygons,self.mi):p.material_index=i
        o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o
# Facility service slab, insulated equipment hall and a protected outdoor tank court.
base=Mesh();base.box((0,-4,.16),(20.0,9.6,.32),3);base.box((0,-4,.38),(18.7,8.7,.12),9)
base.box((0,6.1,.14),(19.8,9.2,.28),3)
base.box((-11.15,-4,.10),(2.3,2.6,.20),9)
for i in range(4):base.box((-10.8-.28*i,-4,.21-.045*i),(.28,2.15,.09),2)
base.create("FOUNDATIONS")
hall=Mesh()
# Rear and end walls. Front wall and roof are independent cutaway groups.
hall.box((0,.24,2.02),(18.6,.24,3.35),0)
hall.box((9.18,-4,2.03),(.24,8.2,3.35),0)
hall.box((-9.18,-6.45,2.03),(.24,3.3,3.35),0);hall.box((-9.18,-1.55,2.03),(.24,3.3,3.35),0)
hall.box((-9.18,-4,3.28),(.24,1.62,.86),0)
hall.box((-9.33,-4,1.58),(.11,1.68,2.37),1);hall.box((-9.40,-4,1.59),(.075,1.44,2.12),4)
hall.box((-9.45,-4.43,1.59),(.04,.12,.32),2)
for x in (-8.9,-6,-3,0,3,6,8.9):
    hall.box((x,.39,2.02),(.15,.16,3.45),2)
for y in (-7.9,-5.8,-2.2,-.12):
    hall.box((9.34,y,2.02),(.18,.16,3.45),2)
hall.create("HALL_FIXED_SHELL")
front=Mesh();front.box((0,-8.19,2.02),(18.6,.24,3.35),0)
for x in (-7.5,-4.5,-1.5,1.5,4.5,7.5):
    front.box((x,-8.34,2.02),(.14,.16,3.48),2)
for x in (-6.0,0,6.0):
    front.box((x,-8.34,2.35),(1.6,.09,.92),1)
    front.box((x,-8.40,2.35),(1.34,.04,.68),7)
    front.box((x,-8.43,1.50),(1.24,.05,.22),8)
front.create("CUTAWAY_NEAR_WALL")
roof=Mesh()
for i in range(6):
    x=-7.75+i*3.1;roof.box((x,-4,3.88),(3.04,8.72,.27),0)
    roof.box((x-1.54,-4,4.04),(.10,8.8,.12),2)
for x in (-5.8,5.8):
    roof.box((x,-1.2,4.19),(2.0,1.35,.35),2)
    for dx in (-.6,-.3,0,.3,.6):roof.box((x+dx,-1.21,4.40),(.10,1.13,.09),1)
roof.create("CUTAWAY_ROOF")
# Equipment hall: two illustrative process trains, non-engineered.
for side,y in enumerate((-6.15,-1.78)):
    e=Mesh()
    for x in (-6.7,-3.3,0.1,3.5,6.6):
        e.box((x,y,.57),(2.55,1.60,.26),1)
        if x in (-6.7,3.5):
            e.lathe(x,y,[(.70,.57),(1.0,.76),(2.48,.76),(2.77,.57)],2,28)
            for z in (1.15,2.35):e.lathe(x,y,[(z,.78),(z+.14,.78)],1,28)
            e.pipe((x,y,2.78),(x,y,3.12),.13,5)
        else:
            e.box((x,y,1.46),(2.05,1.24,1.55),8);e.box((x,y+(.64 if side==0 else -.64),1.58),(1.83,.07,1.22),0)
            for dx in (-.62,-.31,0,.31,.62):e.box((x+dx,y+(.69 if side==0 else -.69),1.49),(.07,.03,.69),1)
            e.box((x,y+(.70 if side==0 else -.70),2.02),(.50,.04,.13),6)
    e.path([(-7.3,y,3.05),(7.50,y,3.05),(7.50,y,2.55)],.105,5)
    for x in (-6.7,-3.3,.1,3.5,6.6):e.pipe((x,y,3.05),(x,y,2.48),.075,5)
    e.create("PROCESS_TRAIN_"+str(side+1))
walk=Mesh()
for x in (-6,-3,0,3,6):walk.box((x,-4,.448),(2.8,1.40,.035),9)
for y in (-3.22,-4.78):walk.box((0,y,.461),(15.1,.045,.02),4)
walk.create("INTERIOR_WALKWAY")
# Insulated external storage tanks: two visual functional volumes, no capacity inference.
for idx,x in enumerate((-5.7,5.7)):
    b=Mesh();y=6.0
    b.lathe(x,y,[(.29,2.78),(.48,2.78)],1)
    b.lathe(x,y,[(.48,2.22),(.72,2.56),(1.04,2.68),(3.62,2.68),(3.98,2.50),(4.25,2.10),(4.44,1.25),(4.52,.40)],0)
    for z in (.90,2.05,3.35):b.lathe(x,y,[(z,2.72),(z+.12,2.72)],2)
    for i in range(12):
        ang=i*math.tau/12
        z1=1.05;z2=3.62
        a=(x+2.665*math.cos(ang),y+2.665*math.sin(ang),z1);c=(a[0],a[1],z2)
        b.pipe(a,c,.025,2,8)
    b.lathe(x,y,[(4.51,.45),(4.70,.45)],1,24)
    b.box((x,y-2.67,1.85),(.90,.17,.55),1);b.box((x,y-2.78,1.85),(.64,.06,.33),6)
    b.create("INSULATED_TANK_"+str(idx+1))
pipes=Mesh()
for x in (-5.7,5.7):
    for dx,clr in ((-.32,5),(.32,2)):
        xx=x+dx
        pipes.path([(xx,3.32,1.2),(xx,2.5,1.2),(xx,2.5,.72),(xx,.43,.72)],.15,clr)
        for y in (1.05,2.05):pipes.box((xx,y,.39),(.35,.34,.32),1)
    pipes.box((x,2.46,.30),(1.35,1.20,.15),3)
    pipes.box((x,2.46,.84),(.55,.48,1.02),8)
    pipes.box((x,2.19,1.03),(.36,.06,.24),6)
pipes.create("PROTECTED_TRANSFER_MANIFOLD")
service=Mesh()
for x in (-10.9,10.9):
    service.box((x,5.5,.13),(1.6,2.0,.26),3)
    service.box((x,5.5,1.06),(1.35,1.65,1.58),0)
    service.box((x,4.65,1.06),(1.1,.09,1.38),1)
    service.box((x,4.59,1.52),(.75,.05,.16),4)
    for z in (.72,.90,1.08):service.box((x,4.59,z),(.78,.04,.06),2)
service.create("SERVICE_CABINETS")
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(v) for o in s.objects if o.type=="MESH" for v in o.bound_box]
lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
if lo[0]<-18 or hi[0]>18 or lo[1]<-13 or hi[1]>13 or lo[2]<-.001:raise RuntimeError(f"geometry exceeds reference {lo} {hi}")
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True;s.render.threads_mode="FIXED";s.render.threads=3
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("water.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.32
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-20,-26,34),26000,21,(1,.86,.72)),((25,-18,23),15000,18,(.73,.84,1)),((12,29,30),22000,17,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,(0,0,1.5))
anchor=Vector((0,0,0));az=math.radians(53.13);ang=math.radians(32)
direction=Vector((-math.cos(az)*math.cos(ang),-math.sin(az)*math.cos(ang),math.sin(ang)))
bpy.ops.object.camera_add(location=anchor+direction*80);cam=bpy.context.object;cam.data.type="ORTHO";s.camera=cam
def map_render(name,y_top):
    cam.location=anchor+direction*80;aim(cam,anchor);cam.data.ortho_scale=1
    s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100;bpy.context.view_layer.update()
    right=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0));xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
    y_bottom=1-y_top;scale=max(max(xs)/.46,-min(xs)/.46,max(ys)/(1-y_bottom-.04),-min(ys)/(y_bottom-.04))*1.01
    cam.data.ortho_scale=scale;cam.location+=up*((.5-y_bottom)*scale);bpy.context.view_layer.update()
    uv=world_to_camera_view(s,cam,anchor);proj=[world_to_camera_view(s,cam,p) for p in points]
    bounds=[min(p.x for p in proj),min(1-p.y for p in proj),max(p.x for p in proj),max(1-p.y for p in proj)]
    if abs(uv.x-.5)>1e-4 or abs(1-uv.y-y_top)>1e-4 or min(bounds)<.035 or max(bounds)>.965:raise RuntimeError("bad map calibration")
    s.render.filepath=str(out/name);bpy.ops.render.render(write_still=True)
    return {"file":name,"anchor_normalized":[round(uv.x,6),round(1-uv.y,6)],"camera_pitch_deg":32,"canvas_px":[768,768],"projected_bounds":bounds}
default=map_render("water-map-default.png",.82);wide=map_render("water-map-wide.png",.68)
cam.location=Vector((-40,-48,32));aim(cam,(0,0,1.8));cam.data.ortho_scale=35;s.render.resolution_x=1280;s.render.resolution_y=960;s.render.filepath=str(out/"water-exterior.png");bpy.ops.render.render(write_still=True)
# Save and export complete exterior geometry before the cutaway.
meta={"id":"pilot.water.recycler.001","version":"0.1.1","created":"2026-12-27","status":"noncanonical visual design candidate","entity_reference":"water_recycler","world_reference":"mars","rights":"original procedural mesh/materials, no external assets","reference_service_envelope_m":[36,26],"reference_clearance_m":4,"actual_geometry_extent_m":[round(hi[i]-lo[i],4) for i in range(3)],"geometry_bounds_m":[lo,hi],"visual_groups":["insulated hall","two illustrative process trains","two insulated storage tanks","transfer manifold","service cabinets"],"map_default":default,"map_wide_candidate":wide,"limits":["fictional appearance only; no water-quality, yield, capacity, pressure, thermal or engineering validation","cutaway is not a navigable game interior","wide anchor requires metadata-aware renderer","no simulation integration or publication approval"]}
(out/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"water.blend"))
bpy.ops.object.select_all(action="DESELECT")
for o in s.objects:
    if o.type=="MESH":o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"water.glb"),export_format="GLB",export_yup=True,export_extras=True,export_apply=True,use_selection=True)
for name in ("CUTAWAY_ROOF","CUTAWAY_NEAR_WALL"):bpy.data.objects[name].hide_render=True
cam.location=Vector((-18,-34,28));aim(cam,(0,-3.5,1.2));cam.data.ortho_scale=26;s.render.filepath=str(out/"water-cutaway.png");bpy.ops.render.render(write_still=True)
