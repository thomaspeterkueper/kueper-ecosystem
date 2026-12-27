"""Original fictional Mars settlement layout from the three local reference GLBs."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=4:raise RuntimeError("expected three pinned GLBs and stage")
hab,solar,water,out=map(lambda p:Path(p).resolve(strict=True),args)
root=Path(__file__).resolve().parents[2]/"data"
if out.parent!=root or not out.name.startswith("settlement-v011-stage-"):raise RuntimeError("bad output")
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1
sites=[
    {"id":"HABITAT","reference":"habitat","file":hab,"center":[-30,-16,0],"footprint":[28,22],"clearance":3,"expected":[24.08,16.0687,3.85],"source_mesh_objects":1312},
    {"id":"SOLAR","reference":"solar","file":solar,"center":[0,28,0],"footprint":[60,40],"clearance":4,"expected":[51.2,32.2418,2.9797],"source_mesh_objects":16},
    {"id":"WATER","reference":"water_recycler","file":water,"center":[12,-16,0],"footprint":[36,26],"clearance":4,"expected":[24,19.5,4.7],"source_mesh_objects":11}]
def rect(site,clearance=False):
    x,y,_=site["center"];w,d=site["footprint"];c=site["clearance"] if clearance else 0
    return [x-w/2-c,y-d/2-c,x+w/2+c,y+d/2+c]
def overlap(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
for i,a in enumerate(sites):
    for b in sites[i+1:]:
        if overlap(rect(a,True),rect(b,True)):raise RuntimeError("clearance overlap")
def bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    return [[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
def group_for(o):
    k=o.get("compound_module")
    if k in ("HAB-A","HAB-B","HAB-C","UTIL-A"):return k
    for k in ("HAB-A","HAB-B","HAB-C","UTIL-A"):
        if o.name.startswith(k+"."):return k
    return "walkway"
def join(group,name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:o.select_set(True)
    bpy.context.view_layer.objects.active=group[0]
    if len(group)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;o.name=name
    return o
records=[]
for site in sites:
    before={o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(site["file"]))
    new=[o for o in bpy.data.objects if o.as_pointer() not in before]
    meshes=[o for o in new if o.type=="MESH"]
    if len(meshes)!=site["source_mesh_objects"]:raise RuntimeError(f"source mesh count differs {site['id']} {len(meshes)}")
    bpy.context.view_layer.update()
    local=bounds(meshes);extent=[local[1][i]-local[0][i] for i in range(3)]
    if any(abs(extent[i]-site["expected"][i])>.10 for i in range(3)):raise RuntimeError(f"source extent differs {site['id']} {extent}")
    groups={}
    for o in meshes:
        key=group_for(o) if site["id"]=="HABITAT" else o.name
        groups.setdefault(key,[]).append(o)
        mw=o.matrix_world.copy()
        o.data=o.data.copy();o.data.transform(mw);o.parent=None;o.matrix_world=Matrix.Identity(4)
    for o in new:
        if o.type!="MESH":bpy.data.objects.remove(o,do_unlink=True)
    baked=[]
    for key,group in groups.items():
        o=join(group,site["id"]+"."+key);o.location=Vector(site["center"]);o["reference_entity"]=site["reference"];o["candidate_only"]=True;baked.append(o)
    bpy.context.view_layer.update()
    world=bounds(baked);r=rect(site)
    if world[0][0]<r[0]-.02 or world[0][1]<r[1]-.02 or world[1][0]>r[2]+.02 or world[1][1]>r[3]+.02 or world[0][2]<-.04:raise RuntimeError(f"geometry outside service rectangle {site['id']} {world}")
    records.append({k:v for k,v in site.items() if k not in ("file","expected")}|{"actual_extent_m":[round(x,4) for x in extent],"world_bounds_m":world,"reference_rect_m":r,"clearance_rect_m":rect(site,True),"batched_meshes":len(baked)})
if records[0]["batched_meshes"]>5:raise RuntimeError("compound batching failed")
# Fictional terrain. Deliberately flat around service envelopes, terrain is not surveyed or gameplay data.
def mat(name,color,rough=.85):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=rough;return m
soil=[mat("mars.visual.soil."+str(i),c) for i,c in enumerate([(.28,.138,.079),(.33,.17,.10),(.30,.148,.085),(.36,.185,.111),(.31,.158,.095)])]
pad=mat("mars.visual.compacted.service",(.26,.17,.12));road=mat("mars.visual.road",(.22,.15,.105));edge=mat("mars.visual.road.edge",(.46,.29,.15))
def near_service(x,y):
    return any(r[0]-3<=x<=r[2]+3 and r[1]-3<=y<=r[3]+3 for r in [rect(t,True) for t in sites])
def height(x,y):
    if near_service(x,y):return -.10
    return -.10+.11*math.sin(x*.31)*math.cos(y*.25)+.045*math.sin((x+y)*.81)
v=[];f=[];mi=[];N=61;step=100/(N-1)
for j in range(N):
    for i in range(N):
        x=-55+i*step;y=-42+j*step;v.append((x,y,height(x,y)))
for j in range(N-1):
    for i in range(N-1):
        a=j*N+i;f.append((a,a+1,a+1+N,a+N));x=-55+(i+.5)*step;y=-42+(j+.5)*step
        mi.append(5 if any(r[0]<=x<=r[2] and r[1]<=y<=r[3] for r in [rect(t) for t in sites]) else int(abs(math.sin(x*.37+y*.19)*10007))%5)
me=bpy.data.meshes.new("fictional terrain");me.from_pydata(v,[],f);me.update()
for m in soil+[pad]:me.materials.append(m)
for p,i in zip(me.polygons,mi):p.material_index=i
terrain=bpy.data.objects.new("VISUAL_TERRAIN_ONLY",me);s.collection.objects.link(terrain);terrain["candidate_only"]=True
# Visual route strips lie outside occupied model volumes; not navigation or utilities.
def box(name,loc,dimensions,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dimensions;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);o["candidate_only"]=True;return o
roads=[]
roads.append(box("SERVICE_LANE_EW",(-4,1,-.052),(66,3.0,.07),road))
roads.append(box("SERVICE_LANE_N",(0,5.25,-.052),(3,5.5,.07),road))
for y in (-.46,2.46):roads.append(box("LANE_EDGE",(-4,y,-.008),(65.8,.08,.012),edge))
# No sealed corridors or authoritative door transitions.
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=24;s.cycles.use_denoising=True;s.render.threads_mode="FIXED";s.render.threads=3
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True;s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("mars.visual.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.17,.13,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.31
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.light_add(type="SUN",location=(-40,-50,60));sun=bpy.context.object;sun.data.energy=2.0;sun.data.angle=math.radians(9);sun.rotation_euler=(math.radians(27),math.radians(-28),math.radians(-35))
bpy.ops.object.light_add(type="AREA",location=(35,35,55));l=bpy.context.object;l.data.energy=42000;l.data.shape="DISK";l.data.size=55;l.data.color=(.73,.84,1);aim(l,(0,3,0))
bpy.ops.object.camera_add(location=(-105,-120,100));cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=130;aim(cam,(-5,8,0));s.camera=cam
s.render.resolution_x=1600;s.render.resolution_y=1100;s.render.resolution_percentage=100
s.render.filepath=str(out/"settlement-overview.png");bpy.ops.render.render(write_still=True)
cam.location=Vector((-112,-125,70));aim(cam,(-5,8,0));cam.data.ortho_scale=128
# exact 32 degree downward pitch, isometric family camera direction
az=math.radians(53.13);ang=math.radians(32);target=Vector((-5,8,0));cam.location=target+Vector((-math.cos(az)*math.cos(ang),-math.sin(az)*math.cos(ang),math.sin(ang)))*200;aim(cam,target)
cam.data.ortho_scale=150;s.render.resolution_x=1400;s.render.resolution_y=1400;s.render.filepath=str(out/"settlement-map.png");bpy.ops.render.render(write_still=True)
# Optional close view of habitation/water, no terrain clipping claims.
cam.location=Vector((-72,-80,44));aim(cam,(-9,-12,1));cam.data.ortho_scale=80;s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.filepath=str(out/"settlement-detail.png");bpy.ops.render.render(write_still=True)
meta={"id":"pilot.mars.reference-settlement.001","version":"0.1.1","created":"2026-12-27","status":"fictional noncanonical visual scene, no live game placement","coordinate_system":"LOCAL_ENU_METERS (candidate origin is fictional)","rights":"original procedural assets, no external art","sites":records,"clearance_overlap":False,"terrain":"fictional visual patch 100 x 100 m; not real terrain, height or map data","route":"illustrative service lane; no game navigation","limits":["reference dimensions checked, not engineering or collision certification","terrain not geographically identified","no simulation, player position, room transition, capacity or canonical import","GLB material export structurally verified only","no media publication"]}
(out/"manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"settlement.blend"))
bpy.ops.object.select_all(action="DESELECT")
for o in s.objects:
    if o.type=="MESH":o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"settlement.glb"),export_format="GLB",export_yup=True,export_extras=True,export_apply=True,use_selection=True)
