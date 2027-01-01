"""Orthographic map calibration; candidates only, no game footprint mutation."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
kind, out = sys.argv[sys.argv.index("--")+1:]
out=Path(out).resolve(strict=True)
root=Path(__file__).resolve().parents[2]/"data"
if kind not in ("utility","habitat") or out.parent!=root or not out.name.startswith("anchor-v020-stage-"): raise RuntimeError("unapproved output")
s=bpy.context.scene
for o in list(s.objects):
    if o.type in ("LIGHT","CAMERA"): bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(v) for o in s.objects if o.type=="MESH" and not o.hide_render for v in o.bound_box]
if not points: raise RuntimeError("no visible meshes")
lo=[min(p[i] for p in points) for i in range(3)]
hi=[max(p[i] for p in points) for i in range(3)]
# Pilot origin = midpoint of model envelope at support plane, not game placement origin.
anchor=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]))
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True
s.render.threads_mode="FIXED";s.render.threads=3
s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True
s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("anchor.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.30
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-6,-8,10),3400,7,(1,.86,.72)),((5,-4,6),1800,6,(.73,.84,1)),((3,7,9),2900,5,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,anchor+Vector((0,0,1.5)))
az=math.radians(53.13); pitch=math.radians(32)
direction=Vector((-math.cos(az)*math.cos(pitch),-math.sin(az)*math.cos(pitch),math.sin(pitch)))
bpy.ops.object.camera_add(location=anchor+direction*30)
cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=1;aim(cam,anchor);s.camera=cam
bpy.context.view_layer.update()
right=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0))
xs=[(p-anchor).dot(right) for p in points];ys=[(p-anchor).dot(up) for p in points]
# Center at normalized x=.5, y=.82 in top-left image coordinates. Safety margins 4%.
scale=max(max(xs)/.46,-min(xs)/.46,max(ys)/.78,-min(ys)/.14)*1.01
cam.data.ortho_scale=scale
cam.location+=up*(.32*scale)
bpy.context.view_layer.update()
uv=world_to_camera_view(s,cam,anchor)
proj=[world_to_camera_view(s,cam,p) for p in points]
bounds=[min(p.x for p in proj),min(1-p.y for p in proj),max(p.x for p in proj),max(1-p.y for p in proj)]
if abs(uv.x-.5)>1e-4 or abs((1-uv.y)-.82)>1e-4 or min(bounds)<.035 or max(bounds)>.965: raise RuntimeError(f"calibration failed {uv} {bounds}")
meta={"candidate":kind,"status":"noncanonical module; model-envelope support center, not game footprint","camera_pitch_deg":32,"canvas_px":[768,768],"anchor_normalized":[round(uv.x,6),round(1-uv.y,6)],"model_bounds_blender":[lo,hi],"model_extent_blender":[round(hi[i]-lo[i],4) for i in range(3)],"anchor_model":list(anchor),"projected_envelope_normalized":bounds,"ortho_scale":scale,"unit_settings":{"system":s.unit_settings.system,"scale_length":s.unit_settings.scale_length}}
(out/(kind+"-anchor.json")).write_text(json.dumps(meta,indent=2),encoding="utf-8")
s.render.filepath=str(out/(kind+"-map.png"));bpy.ops.render.render(write_still=True)
