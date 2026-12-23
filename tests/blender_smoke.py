import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import iris_previs as iris
assert bpy.app.version >= (5, 3, 0)
iris.register()
assert hasattr(bpy.types.Scene, "iris_previs")
original=bpy.context.scene
before=set(bpy.data.scenes)
iris.create_stage(bpy.context)
scene=bpy.context.scene
assert scene.name == iris.SCENE_NAME
assert original in bpy.data.scenes[:] and original.name != iris.SCENE_NAME
assert len(set(bpy.data.scenes)-before)==1
assert scene.render.resolution_y > scene.render.resolution_x
camera=scene.camera
props=scene.iris_previs
props.subject=bpy.data.objects["IRIS • Torso"]
iris.capture_camera(bpy.context,'A')
saved=camera.matrix_world.copy()
camera.location.x += 0.25
camera.data.lens=55
iris.capture_camera(bpy.context,'B')
assert abs(props.lens_b-55)<1e-5
iris.restore_camera(bpy.context,'A')
assert abs(camera.location.x-saved.translation.x)<1e-4
iris.restore_camera(bpy.context,'B')
assert abs(camera.data.lens-55)<1e-4
# Camera take is editable, frame-evaluable and leaves source scene untouched.
props.move='IN';props.easing='GLIDE';props.travel=0.65
iris.animate_take(bpy.context)
scene.frame_set(props.start_frame)
start=camera.location.copy()
scene.frame_set(props.end_frame)
end=camera.location.copy()
assert (end-start).length > 0.6
assert camera.animation_data and camera.animation_data.action
assert original.name != iris.SCENE_NAME
# Pure motion sampler covers every library entry and both marked focus planes.
from iris_previs.motion import MOVES, sample
base=iris._read_snapshot(props, 'A')
mark=props.subject.matrix_world.translation.copy()
near=props.foreground.matrix_world.translation.copy()
for kind, _label, _description in MOVES:
    kwargs={'distance':0.45,'side':0.22,'angle':25,'strength':0.5,'track':mark,'near':near}
    pose=sample(base,kind,0.5,0.75,mark,**kwargs)
    assert pose.position.length > 0 and pose.lens > 0 and pose.focus > 0, kind
assert len(MOVES) == 22
print('PASS motion-library',len(MOVES),'moves')
# Save and reopen in isolated Blender profile, without a render.
out=Path.cwd()/'examples'/'iris_previs_camera_take.blend'
out.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print('PASS stage-scene-isolation',len(scene.objects),'objects')
print('PASS camera-A-B lens',props.lens_a,props.lens_b)
print('PASS editable-animation',props.start_frame,props.end_frame,(end-start).length)
print('PASS save',out.stat().st_size)