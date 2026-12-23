"""Render compact, real Blender previews for the README (no video export)."""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "motion-previews"
OUT.mkdir(parents=True, exist_ok=True)
SCENE_FILE = ROOT / "examples" / "iris_previs_camera_take.blend"
sys.path.insert(0, str(ROOT))
import iris_previs
from iris_previs import _pose
from iris_previs.motion import MOVES, ease, sample

bpy.ops.wm.open_mainfile(filepath=str(SCENE_FILE))
iris_previs.register()
scene = bpy.data.scenes["IRIS • PREVIS"]
camera = scene.camera
props = scene.iris_previs
subject = props.subject
near = props.foreground
if camera.animation_data:
    camera.animation_data_clear()
if camera.data.animation_data:
    camera.data.animation_data_clear()
props.subject = bpy.data.objects["IRIS • Torso"]
props.foreground = bpy.data.objects["IRIS • Near focus"]

# Make a compact, lit portrait preview while keeping the source scene untouched.
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 320
scene.render.resolution_y = 569
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.render.image_settings.compression = 30
scene.render.filepath = str(OUT / "frame.png")
scene.render.fps = 8
scene.render.use_file_extension = True
scene.eevee.taa_render_samples = 8
scene.render.image_settings.color_management = "FOLLOW_SCENE"
scene.view_settings.view_transform = "AgX"
if scene.world is None:
    scene.world = bpy.data.worlds.new("IRIS • Preview World")
scene.world.color = (0.025, 0.035, 0.055)

def add_area(name, loc, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (subject.location - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj

add_area("IRIS preview key", (3.5, 4.0, 6.0), 650, 4.0, (0.78, 0.86, 1.0))
add_area("IRIS preview rim", (-3.0, -1.5, 3.3), 420, 3.0, (0.20, 0.48, 1.0))

# A clearly visible foreground object makes Rack Focus legible in motion.
focus_mesh = bpy.data.meshes.new("IRIS preview focus prop mesh")
import bmesh
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
bm.to_mesh(focus_mesh)
bm.free()
focus_prop = bpy.data.objects.new("IRIS preview near-focus prop", focus_mesh)
scene.collection.objects.link(focus_prop)
focus_prop.location = (0.58, 2.55, 1.18)
focus_prop.scale = (0.17, 0.17, 0.17)
focus_material = bpy.data.materials.new("IRIS preview focus prop amber")
focus_material.diffuse_color = (1.0, 0.32, 0.04, 1.0)
focus_material.roughness = 0.34
focus_prop.data.materials.append(focus_material)
for face in focus_prop.data.polygons:
    face.use_smooth = True
near.location = focus_prop.location

# Group only mannequin geometry so the tracking example has a readable moving subject.
actor = bpy.data.objects.new("IRIS preview actor path", None)
scene.collection.objects.link(actor)
actor.empty_display_type = "SPHERE"
actor.empty_display_size = 0.08
body_prefixes = ("IRIS • Head", "IRIS • Torso", "IRIS • Pelvis",
                 "IRIS • Limb ", "IRIS • Joint ")
for obj in list(scene.objects):
    if obj.name.startswith(body_prefixes):
        world = obj.matrix_world.copy()
        obj.parent = actor
        obj.matrix_world = world

base = _pose(camera)
mark0 = subject.matrix_world.translation.copy()
near_point = near.matrix_world.translation.copy()
props.move = "IN"
props.easing = "GLIDE"
props.travel = 1.05
props.side = 0.8
props.angle = 55
props.strength = 0.65
TOTAL = 9  # 1.0 s at 8 fps; samples span the full move.
for kind, _label, _description in MOVES:
    frames = []
    for index in range(TOTAL):
        u = index / (TOTAL - 1)
        progress = ease(u, props.easing)
        # Tracking needs a moving target; translate the mannequin group on this example.
        actor.location.x = 0.48 * progress if kind == "TRACK" else 0.0
        scene.frame_set(1)
        bpy.context.view_layer.update()
        mark = subject.matrix_world.translation.copy()
        near_now = near.matrix_world.translation.copy()
        pose = sample(
            base, kind, progress, index / scene.render.fps, mark,
            distance=props.travel, side=props.side, angle=props.angle,
            strength=props.strength, track=mark, near=near_now,
        )
        camera.location = pose.position
        camera.rotation_mode = "QUATERNION"
        camera.rotation_quaternion = pose.rotation
        camera.data.lens = pose.lens
        camera.data.dof.use_dof = True
        camera.data.dof.focus_object = None
        camera.data.dof.focus_distance = pose.focus
        camera.data.dof.aperture_fstop = pose.fstop
        camera.data.shift_x, camera.data.shift_y = pose.shift_x, pose.shift_y
        scene.render.filepath = str(OUT / f"{kind.lower()}_{index:02d}.png")
        bpy.ops.render.render(write_still=True)
        frames.append(scene.render.filepath)
    print("PREVIEW", kind, len(frames), flush=True)
print("DONE", OUT, flush=True)
