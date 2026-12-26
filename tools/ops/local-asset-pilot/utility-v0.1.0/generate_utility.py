"""NOXIA utility pilot: fictional visual asset, not engineering or canon."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]).resolve(strict=True)
base=Path(__file__).resolve().parents[2]/"data"
if out.parent!=base or not out.name.startswith("utility-v010-stage-"):
    raise RuntimeError("unapproved staging directory")
if any(out.iterdir()):raise RuntimeError("staging not empty")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
s.unit_settings.system="METRIC";s.unit_settings.length_unit="METERS"
s["asset_id"]="pilot.utility.001";s["coordinate_system"]="LOCAL_ENU_METERS";s["status"]="fictional noncanonical candidate"
def mat(n,c,m=0,r=.4,e=0):
    a=bpy.data.materials.new("pilot."+n);a.diffuse_color=(*c,1);a.use_nodes=True
    p=a.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*c,1);p.inputs["Metallic"].default_value=m;p.inputs["Roughness"].default_value=r
    if e:p.inputs["Emission Color"].default_value=(*c,1);p.inputs["Emission Strength"].default_value=e
    return a
cer=mat("shell.ivory_ceramic",(.68,.72,.68),.28,.32);sand=mat("shell.sand_gray",(.51,.56,.54),.3,.38)
dark=mat("frame.graphite",(.045,.065,.075),.62,.35);alu=mat("fastener.brushed_metal",(.28,.34,.37),.8,.26)
orange=mat("ochre_safety",(.84,.24,.055),.2,.39);blue=mat("indicator.cool",(.12,.55,.72),.1,.3,1.3)
white=mat("interior.warm_white",(.71,.74,.66),0,.55);floor=mat("floor.rubber",(.15,.19,.20),0,.72)
black=mat("display.black",(.015,.028,.045),.1,.23);lamp=mat("indicator.softwhite",(.78,.93,1),0,.3,1.4)
def finish(o,n,m,role):
    o.name=n;o.data.materials.append(m);o["asset_role"]=role;o["material_ref"]=m.name;return o
def box(n,p,d,m,b=.025,role="detail"):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if b:
        mod=o.modifiers.new("edge_round","BEVEL");mod.width=min(b,min(d)/3);mod.segments=3
        o.modifiers.new("normal_quality","WEIGHTED_NORMAL")
    return finish(o,n,m,role)
def cyl(n,p,r,h,m,axis="z",role="detail"):
    rot=(0,math.pi/2,0) if axis=="x" else ((math.pi/2,0,0) if axis=="y" else (0,0,0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=h,location=p,rotation=rot)
    o=bpy.context.object;mod=o.modifiers.new("edge_round","BEVEL");mod.width=min(.025,r/4,h/5);mod.segments=2
    o.modifiers.new("normal_quality","WEIGHTED_NORMAL");return finish(o,n,m,role)
def pipe(n,pts,r,m,role="detail"):
    q=bpy.data.curves.new(n,"CURVE");q.dimensions="3D";q.resolution_u=1;q.bevel_depth=r;q.bevel_resolution=3
    sp=q.splines.new("POLY");sp.points.add(len(pts)-1)
    for i,p in enumerate(pts):sp.points[i].co=(*p,1)
    o=bpy.data.objects.new(n,q);s.collection.objects.link(o);return finish(o,n,m,role)
# Shared modular family: rectangular utility bay with segmented, replaceable shell panels.
box("deck.structure",(0,0,.37),(7.7,4.76,.32),dark,.1,"base")
box("deck.interior",(0,0,.54),(7.32,4.38,.10),floor,.035,"floor")
for y in (-1.88,1.88):
    box("skid.long."+str(y),(0,y,.19),(7.7,.23,.22),dark,.05,"base")
    for x in (-3,-1,1,3):
        box("load_pad.%s.%s"%(x,y),(x,y,.06),(.77,.68,.12),sand,.065,"base")
        pipe("brace.%s.%s"%(x,y),[(x-.24,y,.29),(x,y,.11),(x+.24,y,.29)],.055,alu,"base")
# Long sides: panels, expressed ribs, front removable for cutaway.
for y in (-2.32,2.32):
    role="near_wall" if y<0 else "shell"
    for i in range(5):
        x=-3.04+i*1.52
        box("skin.panel.%s.%s"%(y,i),(x,y,1.83),(1.49,.18,2.56),cer if i%2 else sand,.075,role)
        box("skin.lower_band.%s.%s"%(y,i),(x,y+( -.11 if y<0 else .11),.73),(1.43,.07,.29),dark,.035,role)
        box("skin.upper_band.%s.%s"%(y,i),(x,y+(-.11 if y<0 else .11),2.93),(1.43,.075,.22),dark,.035,role)
        if i in (0,4):box("safety.tab.%s.%s"%(y,i),(x,y+(-.16 if y<0 else .16),2.86),(.38,.035,.075),orange,.012,role)
    for i,x in enumerate((-3.83,-2.28,-.76,.76,2.28,3.83)):
        box("skin.rib.%s.%s"%(y,i),(x,y,1.85),(.12,.29,2.70),dark,.045,role)
# Closed east end; actual unobstructed west portal around 1.6 m wide and 2.15 m high.
box("end.east",(3.76,0,1.83),(.2,4.64,2.56),cer,.075,"shell")
for sign in (-1,1):
    box("end.west.pier."+str(sign),(-3.76,sign*1.58,1.83),(.2,1.48,2.56),sand,.07,"shell")
    box("portal.jamb."+str(sign),(-3.91,sign*.84,1.70),(.26,.16,2.26),orange,.045,"entry")
box("portal.header",(-3.91,0,2.87),(.26,1.84,.25),dark,.055,"entry")
box("portal.threshold",(-3.91,0,.55),(.38,1.84,.12),dark,.035,"floor")
box("end.west.header",(-3.76,0,2.98),(.20,1.72,.26),cer,.055,"shell")
box("door.parked",(-4.00,1.64,1.65),(.16,1.42,2.18),dark,.09,"door_visual_open")
box("door.inset",(-4.10,1.64,1.65),(.05,1.22,1.90),orange,.045,"door_visual_open")
box("door.handle",(-4.15,1.21,1.65),(.12,.13,.31),alu,.03,"door_visual_open")
box("entry.ramp",(-4.63,0,.29),(1.06,1.88,.18),dark,.05,"floor").rotation_euler[1]=-.24
for i in range(5):
    box("ramp.tread."+str(i),(-5.04+i*.20,0,.20+i*.047),(.08,1.73,.035),alu,.006,"floor")
for sign in (-1,1):
    pipe("entry.grab."+str(sign),[(-4.0,sign*.95,1.05),(-4.02,sign*.95,2.1)],.035,alu,"entry")
box("entry.indicator",(-3.91,-1.06,2.51),(.065,.14,.23),blue,.018,"entry")
# Roof modules, segmented ridge rails and equipment.
for i in range(5):
    x=-3.04+i*1.52
    for sign in (-1,1):
        a=box("roof.tile.%s.%s"%(i,sign),(x,sign*1.17,3.24),(1.49,2.42,.24),cer if i%2 else sand,.08,"roof")
        a.rotation_euler[0]=sign*-.09
    box("roof.rib."+str(i),(x,0,3.41),(.10,4.60,.14),dark,.036,"roof")
box("roof.ridge",(0,0,3.44),(7.6,.30,.15),dark,.045,"roof")
for x in (-2.7,2.7):
    box("roof.service.pedestal."+str(x),(x,.66,3.43),(1.02,.85,.25),dark,.065,"roof")
    box("roof.service.housing."+str(x),(x,.66,3.65),(.85,.67,.40),sand,.075,"roof")
    for k in range(5):
        box("roof.vent.%s.%s"%(x,k),(x-.28+k*.14,.29,3.64),(.07,.06,.24),dark,.012,"roof")
# Exterior equipment: radiator fins and detachable connection panel.
for k,x in enumerate((-2.5,-1.20,.10)):
    box("radiator.mount."+str(k),(x,-2.48,1.83),(1.09,.18,1.70),dark,.055,"near_wall")
    for j in range(9):
        box("radiator.fin.%s.%s"%(k,j),(x,-2.61,1.11+j*.18),(1.02,.24,.065),alu,.012,"near_wall")
box("service.housing",(2.22,-2.51,1.84),(1.85,.30,1.72),dark,.085,"near_wall")
box("service.face",(2.22,-2.70,1.84),(1.65,.10,1.53),sand,.06,"near_wall")
for x in (1.72,2.22,2.72):
    cyl("service.port."+str(x),(x,-2.81,1.92),.15,.17,orange,"y","near_wall")
    cyl("port.cap."+str(x),(x,-2.91,1.92),.095,.06,dark,"y","near_wall")
box("service.status",(2.22,-2.78,2.43),(.79,.04,.075),blue,.012,"near_wall")
for x in (1.53,2.91):
    for z in (1.22,2.46):
        cyl("panel.fastener.%s.%s"%(x,z),(x,-2.77,z),.035,.035,alu,"y","near_wall")
# Interior: 1.5 m aisle, separate rack and tank side. All visual only.
for i in range(7):
    box("aisle.panel."+str(i),(-3+i,0,.606),(.96,1.48,.028),sand,.006,"floor")
for y in (-.77,.77):
    box("aisle.guide."+str(y),(0,y,.61),(7.2,.035,.017),orange,.005,"floor")
for i in range(3):
    x=-2.38+i*1.62
    box("rack.%s.body"%i,(x,1.55,1.69),(1.38,1.02,2.13),dark,.085,"interior")
    for j in range(4):
        z=.93+j*.47
        box("rack.%s.drawer.%s"%(i,j),(x,1.00,z),(1.22,.13,.39),white if j%2 else sand,.04,"interior")
        box("rack.%s.handle.%s"%(i,j),(x-.2,.91,z),(.46,.065,.075),alu,.018,"interior")
        box("rack.%s.status.%s"%(i,j),(x+.45,.908,z+.07),(.14,.025,.048),blue,.008,"interior")
for i,x in enumerate((-1.87,-.56,.75)):
    cyl("tank.%s.body"%i,(x,-1.57,1.44),.47,1.56,sand,role="interior")
    cyl("tank.%s.top"%i,(x,-1.57,2.22),.39,.15,dark,role="interior")
    for z in (.86,1.95):cyl("tank.%s.ring.%s"%(i,z),(x,-1.57,z),.49,.09,alu,role="interior")
    cyl("tank.%s.visual_connector"%i,(x,-1.57,2.37),.12,.19,orange,role="interior")
    pipe("tank.%s.line"%i,[(x,-1.57,2.46),(x,-1.57,2.67),(x,-2.0,2.67)],.045,alu,"interior")
pipe("utility.manifold",[(-2.44,-2.02,2.67),(2.77,-2.02,2.67),(2.77,-2.02,1.45)],.065,dark,"interior")
box("control.console",(2.71,-1.47,1.10),(1.27,1.03,.96),white,.065,"interior")
box("control.counter",(2.71,-1.47,1.64),(1.37,1.10,.10),dark,.055,"interior")
box("control.display",(2.71,-1.89,2.03),(.96,.12,.58),black,.06,"interior")
box("control.display.status",(2.71,-1.82,1.93),(.68,.025,.048),blue,.009,"interior")
for x in (-2.8,0,2.8):
    for y in (-.6,.6):
        box("ceiling.light.%s.%s"%(x,y),(x,y,3.04),(1.1,.10,.045),lamp,.012,"roof")
for o in list(s.objects):
    if o.type=="CURVE":
        bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target="MESH")
bpy.ops.object.select_all(action="DESELECT")
s["portal_id"]="pilot.utility.001.portal.west"
bpy.ops.wm.save_as_mainfile(filepath=str(out/"utility.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"utility.glb"),export_format="GLB",export_yup=True,export_extras=True,export_apply=True)
manifest={"id":"pilot.utility.001","version":"0.1.0","created":"2026-12-26","status":"fictional noncanonical candidate; visual only","references":["noxiagame#945","noxiagame#1645","kueper-ecosystem#193"],"style_reference":"pilot.habitat.001 v0.2.0","rights":"original procedural geometry and materials, no external assets","unit":"m","source_coordinate_system":"LOCAL_ENU_METERS","gltf_axes":"X East, Y Up, Z minus North; adapter pending","nominal_shell_m":[7.7,4.76,3.6],"room_candidate":{"id":"pilot.utility.001.room.utility","floor_z_m":0.59,"center_aisle_width_m":1.48},"portal_candidate":{"id":"pilot.utility.001.portal.west","position_enu_m":[-3.91,0,0.59],"nominal_clear_width_m":1.52,"nominal_clear_height_m":2.15,"state":"visual open, static"},"limits":["no geometry-derived collision or room transition test","no engineering, pressure or thermal validation","no canonical import or publication approval","full glTF conformance pending"]}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
# Render staging excluded from saved .blend / GLB.
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=16;s.cycles.use_denoising=True
s.render.threads_mode="FIXED";s.render.threads=3
s.render.resolution_x=960;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.image_settings.file_format="PNG"
s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("preview.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.32
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.045));g=bpy.context.object;g.data.materials.append(mat("preview.ground",(.12,.14,.15),0,.86))
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-6,-8,10),3400,7,(1,.86,.72)),((5,-4,6),1800,6,(.73,.84,1)),((3,7,9),2900,5,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,(-.5,0,1.5))
bpy.ops.object.camera_add(location=(-12,-16,10));cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=12.8;s.camera=cam;aim(cam,(-.65,0,1.5))
s.render.filepath=str(out/"exterior.png");bpy.ops.render.render(write_still=True)
for o in s.objects:
    if o.get("asset_role") in ("roof","near_wall"):o.hide_render=True
cam.location=(-10,-16,17);aim(cam,(-.5,0,1.05));cam.data.ortho_scale=12.6
s.render.filepath=str(out/"cutaway.png");bpy.ops.render.render(write_still=True)
print("KUEPER UTILITY COMPLETE")
