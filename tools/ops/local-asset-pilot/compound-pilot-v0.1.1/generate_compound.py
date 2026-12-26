"""Original 3D modular housing compound, visual design study only."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=3: raise RuntimeError("expected approved models and staging directory")
hab,util,out=map(lambda p:Path(p).resolve(strict=True),args)
root=Path(__file__).resolve().parents[2]/"data"
if out.parent!=root or not out.name.startswith("compound-v011-stage-"):raise RuntimeError("wrong staging directory")
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system="METRIC";s.unit_settings.scale_length=1
def load_model(path,expected):
    with bpy.data.libraries.load(str(path),link=False) as (f,t): t.objects=list(f.objects)
    source=[o for o in t.objects if o is not None and o.type=="MESH" and not o.hide_render]
    if not source or any(o.parent for o in source):raise RuntimeError("unexpected source geometry")
    temp=bpy.data.collections.new("temporary input");s.collection.children.link(temp)
    for o in source:temp.objects.link(o)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(v) for o in source for v in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    if any(abs((hi[i]-lo[i])-expected[i])>.015 for i in range(3)):raise RuntimeError(f"source envelope changed {hi-lo}")
    items=[(o,o.matrix_world.copy()) for o in source]
    for o in source:temp.objects.unlink(o)
    bpy.data.collections.remove(temp)
    return items,Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
models={"habitat":load_model(hab,(10.48,5.106,3.735)),"utility":load_model(util,(9.0562,5.4375,3.85))}
placements=[("HAB-A","habitat",6.8,-5.35,0),("HAB-B","habitat",6.8,5.35,0),("HAB-C","habitat",-6.8,-5.35,180),("UTIL-A","utility",-6.8,5.35,180)]
modules=[]
for ident,kind,x,y,deg in placements:
    items,anchor=models[kind]
    col=bpy.data.collections.new(ident);s.collection.children.link(col)
    transform=Matrix.Translation(Vector((x,y,0)))@Matrix.Rotation(math.radians(deg),4,"Z")@Matrix.Translation(-anchor)
    objs=[]
    for src,m in items:
        o=src.copy();o.name=ident+"."+src.name;col.objects.link(o);o.matrix_world=transform@m;o["compound_module"]=ident;objs.append(o)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(v) for o in objs for v in o.bound_box]
    mn=[min(p[i] for p in pts) for i in range(3)];mx=[max(p[i] for p in pts) for i in range(3)]
    if mn[0]<-14 or mx[0]>14 or mn[1]<-11 or mx[1]>11 or mn[2]<-.02:raise RuntimeError("module outside envelope")
    modules.append({"id":ident,"source":kind,"center_enu_m":[x,y,0],"rotation_z_deg":deg,"bounds_m":[mn,mx]})
for i,a in enumerate(modules):
    for b in modules[i+1:]:
        al,ah=a["bounds_m"];bl,bh=b["bounds_m"]
        if min(ah[0],bh[0])>max(al[0],bl[0]) and min(ah[1],bh[1])>max(al[1],bl[1]):raise RuntimeError("modules overlap")
def mat(name,color,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=rough;return m
steel=mat("compound.service.deck",(.16,.19,.205),.76);yellow=mat("compound.path.edge",(.66,.34,.075),.65)
def box(name,loc,dimensions,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dimensions;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);o["asset_role"]="unpressurized_visual_walkway";return o
# Open-air service court only, no modeled airtight connection or navigation.
box("central.deck",(0,0,.045),(2.4,16,.09),steel)
for y in (-5.35,5.35):
    for x in (-1.8,1.8):box("access.deck",(x,y,.045),(1.2,1.8,.09),steel)
for x in (-1.12,1.12):
    for y,length in [(-7.17,1.64),(0,8.85),(7.17,1.64)]:box("edge.marker",(x,y,.099),(.055,length,.018),yellow)
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(v) for o in s.objects if o.type=="MESH" for v in o.bound_box]
lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
assert lo[0]>=-14 and hi[0]<=14 and lo[1]>=-11 and hi[1]<=11
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True;s.render.threads_mode="FIXED";s.render.threads=3
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("compound.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.32
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-16,-20,28),22000,16,(1,.86,.72)),((20,-12,18),13000,14,(.73,.84,1)),((8,22,25),19000,15,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,(0,0,1.5))
anchor=Vector((0,0,0));az=math.radians(53.13);pitch=math.radians(32)
direction=Vector((-math.cos(az)*math.cos(pitch),-math.sin(az)*math.cos(pitch),math.sin(pitch)))
bpy.ops.object.camera_add(location=anchor+direction*70);cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=1;aim(cam,anchor);s.camera=cam
s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100
bpy.context.view_layer.update()
right=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0))
xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
scale=max(max(xs)/.46,-min(xs)/.46,max(ys)/.78,-min(ys)/.14)*1.01
cam.data.ortho_scale=scale;cam.location+=up*(.32*scale);bpy.context.view_layer.update()
uv=world_to_camera_view(s,cam,anchor);proj=[world_to_camera_view(s,cam,p) for p in points]
bounds=[min(p.x for p in proj),min(1-p.y for p in proj),max(p.x for p in proj),max(1-p.y for p in proj)]
if abs(uv.x-.5)>1e-4 or abs(1-uv.y-.82)>1e-4 or min(bounds)<.035 or max(bounds)>.965:raise RuntimeError("bad map anchor")
meta={"id":"pilot.habitat.compound.001","version":"0.1.1","created":"2026-12-26","status":"noncanonical visual design candidate","rights":"original procedural models and materials; no external assets","reference_service_envelope_m":[28,22],"actual_geometry_extent_m":[round(hi[i]-lo[i],4) for i in range(3)],"geometry_bounds_m":[lo,hi],"modules":modules,"map":{"anchor_normalized":[round(uv.x,6),round(1-uv.y,6)],"camera_pitch_deg":32,"canvas_px":[768,768],"projected_bounds":bounds},"limits":["envelope check is visual not collision validation","open-air visual walkway; no airtight connector","no simulation integration or capacity inference","no official glTF conformance or publication approval"]}
(out/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
s.render.filepath=str(out/"compound-map.png");bpy.ops.render.render(write_still=True)
cam.location=Vector((-35,-45,31));aim(cam,(0,0,1.5));cam.data.ortho_scale=34;s.render.resolution_x=1280;s.render.resolution_y=960;s.render.filepath=str(out/"compound-exterior.png");bpy.ops.render.render(write_still=True)
# Mesh-only export; no cameras or lights. Keep visual scene in .blend.
bpy.ops.wm.save_as_mainfile(filepath=str(out/"compound.blend"))
bpy.ops.object.select_all(action="DESELECT")
for o in s.objects:
    if o.type=="MESH":o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"compound.glb"),export_format="GLB",export_yup=True,export_extras=True,export_apply=True,use_selection=True)
