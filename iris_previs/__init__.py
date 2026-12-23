# SPDX-License-Identifier: GPL-3.0-or-later
"""Iris Previs Toolkit — non-destructive camera blocking for Blender."""
bl_info = {
    "name": "Iris Previs Toolkit",
    "author": "IvanMihienko",
    "version": (0, 2, 0),
    "blender": (5, 3, 0),
    "location": "View3D > Sidebar > Iris",
    "description": "Block camera moves on isolated, editable takes",
    "category": "Camera",
}

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty
from mathutils import Vector
from .motion import MOVES, EASINGS, Pose, ease, sample

SCENE_NAME = "IRIS • PREVIS"
TAKE_COLLECTION = "IRIS • TAKES"


def _scene(context):
    scene = bpy.data.scenes.get(SCENE_NAME)
    if scene is None:
        raise RuntimeError("Create the Iris previs stage first.")
    return scene


def _take_collection(scene):
    col = bpy.data.collections.get(TAKE_COLLECTION)
    if col is None:
        col = bpy.data.collections.new(TAKE_COLLECTION)
        scene.collection.children.link(col)
    return col


def _camera(context):
    scene = _scene(context)
    cam = scene.camera
    if cam is None or cam.type != 'CAMERA':
        raise RuntimeError("The previs stage has no active camera.")
    return scene, cam


def _pose(cam):
    bpy.context.view_layer.update()
    d = cam.data
    return Pose(cam.matrix_world.translation.copy(), cam.matrix_world.to_quaternion(),
                d.lens, max(0.001, d.dof.focus_distance),
                max(0.001, d.dof.aperture_fstop), d.shift_x, d.shift_y)


def _assign_pose(cam, pose):
    cam.location = pose.position
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = pose.rotation
    cam.data.lens = pose.lens
    cam.data.dof.focus_distance = pose.focus
    cam.data.dof.aperture_fstop = pose.fstop
    cam.data.shift_x, cam.data.shift_y = pose.shift_x, pose.shift_y


def _snapshot(props, pose):
    for prefix, value in (
        ("position", tuple(pose.position)), ("rotation", tuple(pose.rotation)),
        ("lens", pose.lens), ("focus", pose.focus), ("fstop", pose.fstop),
        ("shift_x", pose.shift_x), ("shift_y", pose.shift_y),
    ):
        setattr(props, prefix + "_" + props.take_slot.lower(), value)


def _read_snapshot(props, slot):
    suffix = slot.lower()
    position = Vector(getattr(props, "position_" + suffix))
    from mathutils import Quaternion
    return Pose(position, Quaternion(getattr(props, "rotation_" + suffix)),
                getattr(props, "lens_" + suffix), getattr(props, "focus_" + suffix),
                getattr(props, "fstop_" + suffix),
                getattr(props, "shift_x_" + suffix), getattr(props, "shift_y_" + suffix))


def _key_pose(cam, pose, frame):
    _assign_pose(cam, pose)
    for path in ("location", "rotation_quaternion"):
        cam.keyframe_insert(data_path=path, frame=frame, group="Iris Camera")
    data = cam.data
    for path in ("lens", "shift_x", "shift_y"):
        data.keyframe_insert(data_path=path, frame=frame, group="Iris Lens")
    for path in ("focus_distance", "aperture_fstop"):
        data.dof.keyframe_insert(data_path=path, frame=frame, group="Iris Focus")


def _target_point(scene, props):
    target = props.subject
    if target is None:
        target = bpy.data.objects.get("IRIS • Subject")
    if target is None:
        raise RuntimeError("Set a subject target, or create the example stage.")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return target.evaluated_get(depsgraph).matrix_world.translation.copy()


def _focus_point(scene, props):
    target = props.foreground
    if target is None:
        target = bpy.data.objects.get("IRIS • Near focus")
    if target is None:
        raise RuntimeError("Rack Focus needs a foreground focus mark.")
    return target.matrix_world.translation.copy()


def _create_material(name, color, roughness=0.7):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.roughness = roughness
    return mat


def _link_object(scene, obj):
    _take_collection(scene).objects.link(obj)
    return obj


def _uv_sphere(scene, name, loc, scale, material):
    mesh = bpy.data.meshes.new(name + " Mesh")
    # Build with a temporary operator-free mesh from bmesh for clean background use.
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    _link_object(scene, obj)
    obj.location, obj.scale = loc, scale
    obj.data.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return obj


def _box(scene, name, loc, scale, material):
    mesh = bpy.data.meshes.new(name + " Mesh")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    _link_object(scene, obj)
    obj.location, obj.scale = loc, scale
    obj.data.materials.append(material)
    return obj


def _cylinder_between(scene, name, start, end, radius, material):
    start, end = Vector(start), Vector(end)
    delta = end - start
    mesh = bpy.data.meshes.new(name + " Mesh")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                          segments=12, radius1=radius, radius2=radius,
                          depth=max(delta.length, 0.001))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    _link_object(scene, obj)
    obj.location = (start + end) * 0.5
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    obj.data.materials.append(material)
    return obj


def create_stage(context):
    """Create a dedicated stage; never clear or overwrite the user's current scene."""
    if bpy.data.scenes.get(SCENE_NAME):
        raise RuntimeError("The Iris stage already exists. Switch to it, or rename it before making another.")
    scene = bpy.data.scenes.new(SCENE_NAME)
    scene.render.resolution_x, scene.render.resolution_y = 720, 1280
    scene.render.resolution_percentage = 50
    scene.render.fps, scene.frame_start, scene.frame_end = 24, 1, 72
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = "//renders/iris_"
    scene.render.use_file_extension = True
    scene.render.film_transparent = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.display.shading.type = 'SOLID'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.show_cavity = True
    scene.display.shading.color_type = 'MATERIAL'
    if scene.world is None:
        scene.world = bpy.data.worlds.new("IRIS • Stage World")
    scene.world.color = (0.10, 0.13, 0.18)

    floor_mat = _create_material("IRIS • Stage blue-grey", (0.12, 0.17, 0.24))
    figure_mat = _create_material("IRIS • Porcelain", (0.68, 0.76, 0.83), 0.48)
    accent = _create_material("IRIS • Amber", (0.95, 0.35, 0.09), 0.42)
    guide = _create_material("IRIS • Distance markers", (0.16, 0.39, 0.55))
    stage = _box(scene, "IRIS • Floor", (0, 0, -0.12), (12, 14, 0.20), floor_mat)
    stage["iris_role"] = "set"
    # One-metre grid markings make parallax and camera travel legible.
    for i in range(-5, 6):
        for axis in ("X", "Y"):
            if axis == "X":
                loc, scale = (i, 0, -0.012), (0.012, 14, 0.008)
            else:
                loc, scale = (0, i, -0.012), (12, 0.012, 0.008)
            _box(scene, "IRIS • Grid " + axis + " " + str(i), loc, scale, guide)

    # Simple editable, gender-neutral mannequin. Local +Y is camera-facing.
    _uv_sphere(scene, "IRIS • Head", (0, 0, 1.69), (0.19, 0.17, 0.23), figure_mat)
    _box(scene, "IRIS • Torso", (0, 0, 1.16), (0.48, 0.31, 0.67), figure_mat)
    _box(scene, "IRIS • Pelvis", (0, 0, 0.77), (0.38, 0.29, 0.25), figure_mat)
    joints = [(0, 0, 1.50), (-0.35, 0, 1.43), (-0.68, 0.02, 1.17),
              (0, 0, 0.73), (-0.12, 0, 0.43), (-0.14, 0.10, 0.12),
              (0, 0, 0.73), (0.12, 0, 0.43), (0.14, 0.10, 0.12)]
    # Symmetric shoulder/elbow/hand and hip/knee/foot landmarks.
    pairs = [
        ((-.24, 0, 1.43), (-.35, 0, 1.43), .075),
        ((-.35, 0, 1.43), (-.57, .02, 1.20), .065),
        ((-.57, .02, 1.20), (-.70, .08, 1.14), .050),
        (( .24, 0, 1.43), ( .35, 0, 1.43), .075),
        (( .35, 0, 1.43), ( .57, .02, 1.20), .065),
        (( .57, .02, 1.20), ( .70, .08, 1.14), .050),
        ((-.12, 0, .72), (-.14, 0, .40), .085),
        ((-.14, 0, .40), (-.14, .08, .11), .065),
        (( .12, 0, .72), ( .14, 0, .40), .085),
        (( .14, 0, .40), ( .14, .08, .11), .065),
    ]
    for i, (a, b, radius) in enumerate(pairs):
        mat = accent if i in (2, 5) else figure_mat
        _cylinder_between(scene, "IRIS • Limb %02d" % i, a, b, radius, mat)
        _uv_sphere(scene, "IRIS • Joint %02d" % i, a, (radius,)*3, mat)
    subject = bpy.data.objects.get("IRIS • Torso")
    subject["iris_role"] = "subject"
    near = _uv_sphere(scene, "IRIS • Near focus", (-0.75, 1.15, 0.18), (0.10, 0.10, 0.18), accent)
    near["iris_role"] = "focus"
    far = _box(scene, "IRIS • Far depth marker", (1.3, -2.0, 0.5), (0.35, 0.35, 1), guide)
    far["iris_role"] = "depth"

    camera_data = bpy.data.cameras.new("IRIS • Free camera")
    camera = bpy.data.objects.new("IRIS • Free camera", camera_data)
    _take_collection(scene).objects.link(camera)
    camera.location = (0.35, 5.1, 1.70)
    target = Vector((0, 0, 1.25))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera_data.lens, camera_data.sensor_width, camera_data.sensor_fit = 42, 36, 'AUTO'
    camera_data.show_safe_areas = True
    camera_data.dof.use_dof = True
    camera_data.dof.focus_object = subject
    camera_data.dof.focus_distance = (target - camera.location).length
    camera_data.dof.aperture_fstop = 2.8
    scene.camera = camera
    scene.frame_set(1)
    # Switch this window first so the new camera belongs to its active view layer.
    if context.window:
        context.window.scene = scene
    for obj in context.selected_objects:
        obj.select_set(False)
    camera.select_set(True)
    context.view_layer.objects.active = camera
    props = scene.iris_previs
    props.subject = subject
    props.foreground = near
    props.take_slot = 'A'
    # Save a copy of the operator's viewport state and switch only this window.
    if context.window:
        context.window.scene = scene
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.region_3d.view_camera_zoom = 10
    return scene


def capture_camera(context, slot):
    scene, cam = _camera(context)
    scene.iris_previs.take_slot = slot
    _snapshot(scene.iris_previs, _pose(cam))
    scene.iris_previs.status = "Saved camera " + slot
    return cam


def restore_camera(context, slot):
    scene, cam = _camera(context)
    _assign_pose(cam, _read_snapshot(scene.iris_previs, slot))
    scene.iris_previs.take_slot = slot
    scene.iris_previs.status = "Restored camera " + slot
    return cam


def animate_take(context):
    scene, cam = _camera(context)
    props = scene.iris_previs
    a, b = _read_snapshot(props, 'A'), _read_snapshot(props, 'B')
    start, end = props.start_frame, props.end_frame
    if end <= start:
        raise ValueError("End frame must be later than start frame.")
    if cam.data.animation_data and cam.data.animation_data.action:
        raise RuntimeError("This camera already has animation. Save a fresh camera take first.")
    depsgraph = context.evaluated_depsgraph_get()
    subject_obj = props.subject or bpy.data.objects.get("IRIS • Torso")
    near_obj = props.foreground or bpy.data.objects.get("IRIS • Near focus")
    for frame in range(start, end + 1):
        u = (frame - start) / (end - start)
        progress = ease(u, props.easing)
        scene.frame_set(frame)
        mark = subject_obj.evaluated_get(depsgraph).matrix_world.translation.copy()
        near = near_obj.matrix_world.translation.copy() if near_obj else None
        if props.move == 'TRACK':
            target_pos = mark
            base_mark = _read_snapshot(props, 'A').position + _read_snapshot(props, 'A').forward * _read_snapshot(props, 'A').depth(mark)
            tracked = b.position + (mark - base_mark)
            pose = sample(a, props.move, progress, (frame-start)/scene.render.fps,
                          mark, track=tracked, distance=props.travel, side=props.side,
                          angle=props.angle, strength=props.strength, near=near)
            # Blend towards the saved B framing as an offset relative to the subject.
            pose = Pose(pose.position.lerp(b.position + (mark-base_mark), progress),
                        pose.rotation.slerp(b.rotation, progress), a.lens + (b.lens-a.lens)*progress,
                        a.focus + (b.focus-a.focus)*progress, a.fstop+(b.fstop-a.fstop)*progress,
                        a.shift_x+(b.shift_x-a.shift_x)*progress,
                        a.shift_y+(b.shift_y-a.shift_y)*progress).checked()
        else:
            pose = sample(a, props.move, progress, (frame-start)/scene.render.fps,
                          mark, distance=props.travel, side=props.side, angle=props.angle,
                          strength=props.strength, track=mark, near=near)
            pose = Pose(pose.position, pose.rotation,
                        a.lens + (b.lens-a.lens)*progress if props.move not in {'ZOOM','VERTIGO','FACE_CUT','INSERT'} else pose.lens,
                        pose.focus if props.move == 'RACK' else a.focus+(b.focus-a.focus)*progress,
                        a.fstop+(b.fstop-a.fstop)*progress,
                        a.shift_x+(b.shift_x-a.shift_x)*progress,
                        a.shift_y+(b.shift_y-a.shift_y)*progress).checked()
        _key_pose(cam, pose, frame)
    scene.frame_set(start)
    props.status = "Animated %s · frames %d–%d" % (props.move, start, end)


class IrisProperties(bpy.types.PropertyGroup):
    move: EnumProperty(items=[(a,b,c) for a,b,c in MOVES], default='IN')
    easing: EnumProperty(items=[(a,b,c) for a,b,c in EASINGS], default='GLIDE')
    take_slot: EnumProperty(items=[('A','A','Start pose'),('B','B','End pose')], default='A')
    travel: FloatProperty(name="Travel", description="Travel in Blender units (metres)", default=1.2, min=0.01, max=20, unit='LENGTH')
    side: FloatProperty(name="Side / Height", default=0.65, min=-8, max=8, unit='LENGTH')
    angle: FloatProperty(name="Orbit angle (degrees)", default=65, min=-180, max=180)
    strength: FloatProperty(name="Motion strength", default=1.0, min=0, max=4)
    start_frame: IntProperty(name="Start", default=1, min=1)
    end_frame: IntProperty(name="End", default=72, min=2)
    subject: PointerProperty(name="Subject", type=bpy.types.Object)
    foreground: PointerProperty(name="Foreground focus mark", type=bpy.types.Object)
    status: bpy.props.StringProperty(default="Capture A and B from the camera view.")
    position_a: bpy.props.FloatVectorProperty(size=3)
    position_b: bpy.props.FloatVectorProperty(size=3)
    rotation_a: bpy.props.FloatVectorProperty(size=4, default=(1,0,0,0))
    rotation_b: bpy.props.FloatVectorProperty(size=4, default=(1,0,0,0))
    lens_a: FloatProperty(default=50)
    lens_b: FloatProperty(default=50)
    focus_a: FloatProperty(default=5, min=.001)
    focus_b: FloatProperty(default=5, min=.001)
    fstop_a: FloatProperty(default=2.8, min=.1)
    fstop_b: FloatProperty(default=2.8, min=.1)
    shift_x_a: FloatProperty(default=0)
    shift_x_b: FloatProperty(default=0)
    shift_y_a: FloatProperty(default=0)
    shift_y_b: FloatProperty(default=0)


class IRIS_OT_stage(bpy.types.Operator):
    bl_idname = "iris.create_stage"
    bl_label = "Create Isolated Stage"
    bl_description = "Create a new editable scene without clearing your current scene"
    def execute(self, context):
        try:
            create_stage(context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        self.report({'INFO'}, "Created the Iris stage in a separate scene.")
        return {'FINISHED'}


class IRIS_OT_capture(bpy.types.Operator):
    bl_idname = "iris.capture_camera"
    bl_label = "Capture Camera"
    slot: EnumProperty(items=[('A','A','Save start camera'),('B','B','Save end camera')])
    def execute(self, context):
        try:
            capture_camera(context, self.slot)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class IRIS_OT_restore(bpy.types.Operator):
    bl_idname = "iris.restore_camera"
    bl_label = "Restore A/B"
    slot: EnumProperty(items=[('A','A','Restore saved camera A'),('B','B','Restore saved camera B')])
    def execute(self, context):
        try:
            restore_camera(context, self.slot)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class IRIS_OT_move(bpy.types.Operator):
    bl_idname = "iris.apply_move"
    bl_label = "Build Camera Move"
    bl_description = "Animate an editable copy of the camera between the chosen frames"
    def execute(self, context):
        try:
            animate_take(context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class IRIS_OT_export(bpy.types.Operator):
    bl_idname = "iris.export_video"
    bl_label = "Render This Take"
    bl_description = "Render only the Iris scene using its configured output settings"
    def execute(self, context):
        try:
            scene = _scene(context)
            if scene.render.frame_end <= scene.render.frame_start:
                raise RuntimeError("Set the scene frame range before rendering.")
            if not scene.render.filepath or scene.render.filepath == "//":
                raise RuntimeError("Choose a render output path first.")
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        context.window.scene = scene
        bpy.ops.render.render('INVOKE_DEFAULT', animation=True, scene=scene.name)
        return {'FINISHED'}


class IRIS_PT_main(bpy.types.Panel):
    bl_label = "Iris Previs Toolkit"
    bl_idname = "IRIS_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Iris"
    @classmethod
    def poll(cls, context):
        return context.scene and (context.scene.name == SCENE_NAME or bpy.data.scenes.get(SCENE_NAME))
    def draw(self, context):
        layout, props = self.layout, context.scene.iris_previs
        if context.scene.name != SCENE_NAME:
            layout.operator("iris.create_stage", icon='SCENE_DATA')
            layout.label(text="Makes a separate scene; keeps your current one.")
            return
        row=layout.row(align=True)
        row.operator("iris.capture_camera", text="Save A", icon='KEYFRAME_HLT').slot='A'
        row.operator("iris.capture_camera", text="Save B", icon='KEYFRAME').slot='B'
        row=layout.row(align=True)
        row.operator("iris.restore_camera", text="Go A").slot='A'
        row.operator("iris.restore_camera", text="Go B").slot='B'
        layout.separator()
        layout.prop(props, "subject")
        layout.prop(props, "move")
        layout.prop(props, "easing")
        layout.prop(props, "start_frame")
        layout.prop(props, "end_frame")
        layout.prop(props, "travel")
        if props.move in {'ORBIT','FPV','SPIRAL','ORBIT_RISE','ARC_TILT','PUSH_ORBIT'}: layout.prop(props, "angle" if props.move != 'FPV' else "strength")
        if props.move in {'TRUCK','CRANE','DIAGONAL','FPV','SPIRAL','ORBIT_RISE','PASS_BY','ZIGZAG','REVEAL','WHIP_PAN','PUSH_ORBIT'}: layout.prop(props,"side")
        if props.move in {'HAND','FPV','ARC_TILT','WHIP_PAN'}: layout.prop(props,"strength")
        if props.move == 'RACK': layout.prop(props,"foreground")
        layout.operator("iris.apply_move", icon='FORWARD')
        layout.separator()
        layout.label(text=props.status, icon='INFO')
        layout.operator("iris.export_video", icon='RENDER_ANIMATION')


CLASSES=(IrisProperties,IRIS_OT_stage,IRIS_OT_capture,IRIS_OT_restore,IRIS_OT_move,IRIS_OT_export,IRIS_PT_main)


def register():
    for cls in CLASSES: bpy.utils.register_class(cls)
    bpy.types.Scene.iris_previs = PointerProperty(type=IrisProperties)


def unregister():
    if hasattr(bpy.types.Scene,"iris_previs"): del bpy.types.Scene.iris_previs
    for cls in reversed(CLASSES):
        try: bpy.utils.unregister_class(cls)
        except RuntimeError: pass


if __name__ == "__main__":
    register()
