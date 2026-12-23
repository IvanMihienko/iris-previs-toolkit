# SPDX-License-Identifier: GPL-3.0-or-later
"""Stateless camera geometry. Blender units, radians internally, millimetres for lenses."""
from dataclasses import dataclass, replace
from math import cos, isfinite, radians, sin, tau

from mathutils import Quaternion, Vector


MOVES = (
    ('IN', '01  Dolly In', 'Advance along the optical axis, fixed lens'),
    ('ZOOM', '02  Optical Zoom', 'Match the dolly magnification without translating'),
    ('OUT', '03  Dolly Out', 'Pull back along the optical axis'),
    ('ORBIT', '04  Orbit', 'Arc around the subject at constant radius'),
    ('TRUCK', '05  Truck', 'Slide sideways without panning'),
    ('CRANE', '06  Crane', 'Rise or descend while keeping the subject in place'),
    ('TRACK', '07  Tracking', 'Follow the evaluated world motion of the subject'),
    ('HAND', '08  Handheld', 'Reproducible operator sway at the scene frame rate'),
    ('FPV', '09  FPV', 'Bank through an S-curve and level off'),
    ('VERTIGO', '10  Dolly Zoom', 'Move closer while widening the lens to hold scale'),
    ('RACK', '11  Rack Focus', 'Shift the focal plane from a foreground mark to the subject'),
    ('DIAGONAL', '12  Diagonal Out', 'Retreat sideways with a through-cut finish'),
    ('SPIRAL', '13  Spiral Push', 'Advance on a rising spiral around the subject'),
    ('ORBIT_RISE', '14  Orbit Rise', 'Orbit while climbing through the shot'),
    ('ARC_TILT', '15  Arc and Tilt', 'Arc sideways with a controlled horizon roll'),
    ('PASS_BY', '16  Pass By', 'Cross the subject and reveal the space beyond'),
    ('ZIGZAG', '17  Zigzag', 'Weave laterally while advancing toward the subject'),
    ('REVEAL', '18  Reveal', 'Rise from a low occluded angle into the main framing'),
    ('FACE_CUT', '19  Cut to Face', 'Hard cut from the wide setup to a close face framing'),
    ('WHIP_PAN', '20  Whip Pan', 'Fast pan across the frame with a settle'),
    ('INSERT', '21  Insert Shot', 'Snap to a tight detail framing, then hold'),
    ('PUSH_ORBIT', '22  Push Orbit', 'Combine a forward push with a short orbit'),
)
EASINGS = (
    ('LINEAR', 'Linear', 'Constant progress'),
    ('SMOOTH', 'Soft ends', 'Ease in and out'),
    ('GLIDE', 'Through cut', 'Slow at the edges, keep moving through the cut'),
)
AXIS = Vector((0, 0, 1))


@dataclass(frozen=True)
class Pose:
    position: Vector
    rotation: Quaternion
    lens: float
    focus: float
    fstop: float
    shift_x: float = 0.0
    shift_y: float = 0.0

    @property
    def forward(self):
        return self.rotation @ Vector((0, 0, -1))

    def depth(self, point):
        return (point - self.position).dot(self.forward)

    def checked(self):
        values = (*self.position, *self.rotation, self.lens, self.focus,
                  self.fstop, self.shift_x, self.shift_y)
        if not all(map(isfinite, values)) or self.lens < 1 or self.focus <= 0:
            raise ValueError('Invalid camera values. Reduce travel or check the focus marks.')
        return self


def ease(u, mode):
    if mode == 'LINEAR':
        return u
    smooth = u * u * (3 - 2 * u)
    if mode == 'GLIDE':
        return 0.32 * u + 0.68 * smooth
    if mode == 'SMOOTH':
        return smooth
    raise ValueError('Unknown easing')


def blend(a, b, u):
    def mix(x, y):
        return x + u * (y - x)
    return Pose(a.position.lerp(b.position, u), a.rotation.slerp(b.rotation, u),
                mix(a.lens, b.lens), mix(a.focus, b.focus), mix(a.fstop, b.fstop),
                mix(a.shift_x, b.shift_x), mix(a.shift_y, b.shift_y)).checked()


def sample(base, kind, u, seconds, mark, *, distance=1.2, side=0.65,
           angle=65, strength=1, track=None, near=None):
    """Sample one frame relative to a fixed start. Never integrate from the last frame."""
    eye, rot, mm, focus = base.position, base.rotation, base.lens, base.focus
    right = rot @ Vector((1, 0, 0))
    up = rot @ Vector((0, 1, 0))
    front = base.forward
    depth = base.depth(mark)
    if depth <= 0.001:
        raise ValueError('Subject must be in front of the starting camera')
    travel = distance * u
    if kind in {'IN', 'ZOOM', 'VERTIGO'} and distance >= depth - 0.01:
        raise ValueError('Travel reaches the subject. Reduce Travel or move the mark.')
    if kind in {'IN', 'VERTIGO'}:
        eye = eye + front * travel
        if kind == 'VERTIGO':
            mm *= (depth - travel) / depth
    elif kind == 'ZOOM':
        mm *= depth / (depth - travel)
    elif kind == 'OUT':
        eye = eye - front * travel
    elif kind == 'ORBIT':
        turn = Quaternion(AXIS, radians(angle) * u)
        eye = mark + turn @ (eye - mark)
        rot = turn @ rot
    elif kind == 'TRUCK':
        eye = eye + right * (side * u)
    elif kind in {'CRANE', 'DIAGONAL'}:
        offset = AXIS * (side * u) if kind == 'CRANE' else right * (side * u) - front * travel
        eye = eye + offset
        line = mark - eye
        if line.length < 0.001:
            raise ValueError('Path intersects the subject')
        rot = (mark - base.position).rotation_difference(line) @ rot
    elif kind == 'TRACK':
        if track is None:
            raise ValueError('Tracking needs an animated subject')
        eye = eye + (track - mark)
    elif kind == 'HAND':
        t = seconds * tau
        x = sin(0.71 * t) + 0.24 * sin(2.19 * t)
        y = sin(0.92 * t) + 0.18 * sin(2.73 * t)
        eye = eye + (right * x + up * y) * (0.014 * strength)
        rot = (rot @ Quaternion((0, 1, 0), 0.004 * y * strength)
               @ Quaternion((1, 0, 0), 0.003 * x * strength)
               @ Quaternion(AXIS, 0.009 * strength * sin(0.56 * t)))
    elif kind == 'FPV':
        wave = sin(tau * u)
        drift = side * wave * (1 - cos(tau * u)) * 0.5
        eye = eye + front * travel + right * drift + up * (0.12 * (1 - cos(tau * u)))
        rot = rot @ Quaternion(AXIS, radians(12) * wave * strength)
    elif kind == 'RACK':
        if near is None:
            raise ValueError('Choose a foreground focus mark')
        first = base.depth(near)
        if not 0.001 < first < depth - 0.001:
            raise ValueError('Near mark must be in front of the camera and closer than the subject')
        # Pull smoothly in optical power, not in linear metres.
        focus = 1.0 / ((1 - u) / first + u / depth)
    elif kind == 'SPIRAL':
        turn = Quaternion(AXIS, radians(angle) * u)
        eye = mark + turn @ (eye - mark) + front * travel + up * (side * u)
        rot = (mark - eye).rotation_difference(base.forward) @ base.rotation
    elif kind == 'ORBIT_RISE':
        turn = Quaternion(AXIS, radians(angle) * u)
        eye = mark + turn @ (eye - mark) + up * (side * u)
        rot = (mark - eye).rotation_difference(base.forward) @ base.rotation
    elif kind == 'ARC_TILT':
        turn = Quaternion(AXIS, radians(angle) * u)
        eye = mark + turn @ (eye - mark)
        rot = (mark - eye).rotation_difference(base.forward) @ base.rotation
        rot = rot @ Quaternion(base.forward, radians(18) * sin(tau * u) * strength)
    elif kind == 'PASS_BY':
        eye = eye + right * (side * 2.0 * sin(3.141592653589793 * u)) - front * (distance * 0.25 * u)
        line = mark - eye
        rot = (mark - base.position).rotation_difference(line) @ base.rotation
    elif kind == 'ZIGZAG':
        eye = eye + right * (side * sin(3 * 3.141592653589793 * u)) + front * travel
        line = mark - eye
        rot = (mark - base.position).rotation_difference(line) @ base.rotation
    elif kind == 'REVEAL':
        eye = eye + up * (side * (1 - u)) - front * (distance * 0.35 * (1 - u))
        line = mark - eye
        rot = (mark - base.position).rotation_difference(line) @ base.rotation
    elif kind == 'FACE_CUT':
        # Deliberate discontinuity at the midpoint: this is an editorial cut, not a move.
        if u < 0.5:
            return replace(base, focus=base.focus).checked()
        close = min(depth * 0.55, max(0.05, distance))
        eye = base.position + front * close
        line = mark - eye
        rot = (mark - base.position).rotation_difference(line) @ base.rotation
        mm = max(base.lens, base.lens * 1.35)
    elif kind == 'WHIP_PAN':
        turn = Quaternion(up, radians(95) * sin(3.141592653589793 * u) * strength)
        rot = turn @ base.rotation
        eye = eye + right * (side * 0.18 * sin(3.141592653589793 * u))
    elif kind == 'INSERT':
        close = min(depth * 0.62, max(0.05, distance))
        eye = base.position + front * close
        line = mark - eye
        rot = (mark - base.position).rotation_difference(line) @ base.rotation
        mm = base.lens * (1.0 + 0.75 * u)
    elif kind == 'PUSH_ORBIT':
        turn = Quaternion(AXIS, radians(angle * 0.55) * u)
        eye = mark + turn @ (eye - mark) + front * travel
        rot = (mark - eye).rotation_difference(base.forward) @ base.rotation
    else:
        raise ValueError('Unknown camera move')
    return replace(base, position=eye, rotation=rot.normalized(), lens=mm, focus=focus).checked()
