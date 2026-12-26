"""Re-render fixed existing mesh assets for transparent map candidate review."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2 or args[0] not in ("utility","habitat"):raise RuntimeError("unapproved sprite")
kind,out=args[0],Path(args[1]).resolve(strict=True)
root=Path(__file__).resolve().parents[2]/"data"
if out.parent!=root or not out.name.startswith("sprite-v010-stage-"):raise RuntimeError("bad output")
target=out/(kind+"-map.png")
if target.exists():raise RuntimeError("no overwrite")
s=bpy.context.scene
for o in list(s.objects):
    if o.type in ("LIGHT","CAMERA"):bpy.data.objects.remove(o,do_unlink=True)
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=20;s.cycles.use_denoising=True
s.render.threads_mode="FIXED";s.render.threads=3
s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.film_transparent=True
s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("sprite.world");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.29,.4,1);s.world.node_tree.nodes["Background"].inputs[1].default_value=.30
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
for p,power,size,col in [((-6,-8,10),3400,7,(1,.86,.72)),((5,-4,6),1800,6,(.73,.84,1)),((3,7,9),2900,5,(.78,.88,1))]:
    bpy.ops.object.light_add(type="AREA",location=p);a=bpy.context.object;a.data.energy=power;a.data.shape="DISK";a.data.size=size;a.data.color=col;aim(a,(-.5,0,1.5))
bpy.ops.object.camera_add(location=(-12,-16,10));cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=12.4 if kind=="utility" else 14.0;aim(cam,(-.75,0,1.45));s.camera=cam
# No ground plane: existing map renderer supplies terrain, plinth and shadow.
s.render.filepath=str(target);bpy.ops.render.render(write_still=True)
