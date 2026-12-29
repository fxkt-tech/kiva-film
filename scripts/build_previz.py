"""Build the 30-second previz (animatic) from the test_lookdev scene.

What this does
--------------
Opens scenes/shots/test_lookdev.blend, adds:
- one camera ("CAM_Previz_30s") with a per-frame keyed, 4-shot camera move:
  SH010  f001-144  low push-in / lateral drift (empty platform)
  SH020  f145-312  lateral tracking reveal of the character, slight push
  SH030  f313-528  low arc orbit around the character + push-in, focal lengthens
  SH040  f529-720  crane up + pull back + tilt up to reveal megastructures
- placeholder-character blocking: hidden in SH010, walks into position during
  SH020, turns slightly during SH030/SH040 (rigid root motion; previz only)
- timeline markers SH010..SH040 and metadata
Saves scenes/shots/previz_30s.blend (EEVEE preview settings, 1920x1080 @ 24fps,
720 frames = 30.0s).

The camera motion is sampled at every frame from analytic curves so the result
does not depend on F-curve handle behaviour or Blender's new layered Action API.

Run:
  scripts/blender.cmd -b --factory-startup --python scripts/build_previz.py
"""

from __future__ import annotations

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "config", "project.json"), "r", encoding="utf-8") as fh:
    CFG = json.load(fh)

FMT = CFG["format"]
FPS = int(FMT["fps"])
F_START = int(FMT["frame_start"])
F_END = int(FMT["frame_end"])  # 720 => 30.0 s at 24 fps

SHOTS = {
    "SH010": (1, 144),
    "SH020": (145, 312),
    "SH030": (313, 528),
    "SH040": (529, 720),
}
CUTS = {1, 145, 313, 529}

blend_in = os.path.join(ROOT, CFG["test_scene"]["blend"])
blend_out = os.path.join(ROOT, "scenes", "shots", "previz_30s.blend")
bpy.ops.wm.open_mainfile(filepath=blend_in)
scene = bpy.context.scene
scene.name = "SHOT_previz_30s"
scene.frame_start = F_START
scene.frame_end = F_END
scene.render.fps = FPS
scene.frame_set(1)

# Preview-oriented settings saved in the .blend. render_shot.py can override.
scene.render.engine = "BLENDER_EEVEE"
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 8
scene.render.resolution_x = int(FMT["width"])
scene.render.resolution_y = int(FMT["height"])
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.use_motion_blur = False
scene["kiva_shot"] = "previz_30s"
scene["kiva_status"] = "previz_placeholder_character_EEVEE"
scene["kiva_note"] = "30.0s / 720f @24fps / 4 shots; character is a procedural placeholder; look is NOT final"


def clamp01(t: float) -> float:
    return max(0.0, min(1.0, t))


def smooth(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def smoother(t: float) -> float:
    t = clamp01(t)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


# ----------------------------------------------------------------------------
# Character blocking (placeholder root; all parts are parented to it)
# ----------------------------------------------------------------------------
char_root = bpy.data.objects.get("CHAR_Placeholder_root")
if char_root is None:
    raise RuntimeError("CHAR_Placeholder_root not found in test_lookdev.blend")
char_root.rotation_mode = "XYZ"
char_children = list(char_root.children_recursive)

try:
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
except Exception as exc:  # pragma: no cover
    print("[kiva] WARN could not set default interpolation:", exc)

# Hidden during SH010, visible from frame 145 onward.
for obj in char_children:
    for f, hidden in ((1, True), (144, True), (145, False), (720, False)):
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_render", frame=f)

CHAR_FINAL = Vector((1.30, 0.15, 0.0))
CHAR_ENTRY = Vector((2.35, 1.10, 0.0))

for f in range(F_START, F_END + 1):
    if f < 145:
        loc = CHAR_FINAL
        rz = math.radians(-25.0)
    elif f <= 312:
        t = (f - 145) / (312 - 145)
        s = smooth(t)
        loc = CHAR_ENTRY.lerp(CHAR_FINAL, s)
        rz = math.radians(lerp(-55.0, -25.0, s))
    elif f <= 528:
        t = (f - 313) / (528 - 313)
        s = smooth(t)
        loc = CHAR_FINAL
        rz = math.radians(lerp(-25.0, -16.0, s))
    else:
        t = (f - 529) / (720 - 529)
        s = smooth(t)
        loc = CHAR_FINAL
        rz = math.radians(lerp(-16.0, -22.0, s))
    # Tiny breathing bob in close-up shots (keeps the placeholder alive).
    if f >= 313:
        loc = Vector((loc.x, loc.y, 0.004 + 0.004 * math.sin(2.0 * math.pi * f / 72.0)))
    char_root.location = loc
    char_root.rotation_euler = (0.0, 0.0, rz)
    char_root.keyframe_insert(data_path="location", frame=f)
    char_root.keyframe_insert(data_path="rotation_euler", frame=f)


# ----------------------------------------------------------------------------
# Camera: 4 analytic moves sampled every frame
# ----------------------------------------------------------------------------
def camera_pose(f: int):
    """Return (position: Vector, target: Vector, lens_mm: float) for frame f."""
    if f <= 144:  # SH010 — establishing, low push-in + lateral drift
        t = (f - 1) / (144 - 1)
        s = smoother(t)
        pos = vlerp((5.20, -10.80, 1.02), (3.85, -8.90, 1.18), s)
        tgt = vlerp((0.20, 0.80, 2.05), (0.75, 0.35, 1.72), s)
        lens = lerp(32.0, 36.0, s)
    elif f <= 312:  # SH020 — lateral tracking reveal + slight push
        t = (f - 145) / (312 - 145)
        s = smooth(t)
        pos = vlerp((4.95, -8.70, 1.12), (2.65, -7.35, 1.32), s)
        tgt = vlerp((0.95, 0.45, 1.75), (1.15, 0.15, 1.35), s)
        lens = lerp(36.0, 42.0, s)
    elif f <= 528:  # SH030 — low arc orbit right -> left + push-in
        t = (f - 313) / (528 - 313)
        s = smoother(t)
        angle = math.radians(lerp(28.0, -20.0, s))
        radius = lerp(7.0, 6.0, s)
        cam_z = lerp(1.08, 1.26, s)
        tgt = Vector((1.30, 0.15, lerp(1.16, 1.20, s)))
        pos = Vector((tgt.x + radius * math.sin(angle), tgt.y - radius * math.cos(angle), cam_z))
        lens = lerp(45.0, 52.0, s)
    else:  # SH040 — crane up + pull back + tilt up reveal
        t = (f - 529) / (720 - 529)
        s = smoother(t)
        pos = vlerp((2.90, -4.80, 1.12), (5.70, -13.20, 4.40), s)
        tgt = vlerp((1.30, 0.15, 1.30), (0.25, 0.45, 2.65), s)
        lens = lerp(50.0, 30.0, s)
    return Vector(pos), Vector(tgt), float(lens)


# Reuse or create the previz camera.
cam_obj = bpy.data.objects.get("CAM_Previz_30s")
if cam_obj is None:
    cam_data = bpy.data.cameras.new("CAM_Previz_30s")
    cam_obj = bpy.data.objects.new("CAM_Previz_30s", cam_data)
    scene.collection.objects.link(cam_obj)
else:
    cam_data = cam_obj.data
cam_data.lens = 36.0
cam_data.sensor_width = 36.0
cam_data.sensor_fit = "HORIZONTAL"
cam_data.clip_start = 0.1
cam_data.clip_end = 1000.0
cam_data.dof.use_dof = False
cam_obj.rotation_mode = "QUATERNION"
scene.camera = cam_obj

prev_q = None
for f in range(F_START, F_END + 1):
    pos, tgt, lens = camera_pose(f)
    q = (tgt - pos).to_track_quat("-Z", "Y")
    if f in CUTS:
        prev_q = None
    elif prev_q is not None and q.dot(prev_q) < 0.0:
        q.negate()
    cam_obj.location = pos
    cam_obj.rotation_quaternion = q
    cam_data.lens = lens
    cam_obj.keyframe_insert(data_path="location", frame=f)
    cam_obj.keyframe_insert(data_path="rotation_quaternion", frame=f)
    cam_data.keyframe_insert(data_path="lens", frame=f)
    prev_q = q.copy()

# Timeline markers for navigation in Blender (labels only; one animated camera).
for m in list(scene.timeline_markers):
    scene.timeline_markers.remove(m)
for name, (start, end) in SHOTS.items():
    scene.timeline_markers.new(name, frame=start)

# Set a sensible default output prefix for direct rendering from the .blend.
scene.render.filepath = "//../../renders/raw/previz_30s/previz_"
scene.frame_set(1)

os.makedirs(os.path.dirname(blend_out), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

print(f"[kiva] BUILT previz scene={scene.name} frames={scene.frame_start}-{scene.frame_end} fps={scene.render.fps} duration={(scene.frame_end - scene.frame_start + 1) / scene.render.fps:.2f}s")
print(f"[kiva] camera={cam_obj.name} keys_per_frame=720 shots={SHOTS}")
print(f"[kiva] character_children={len(char_children)} hidden_frames=1-144 visible_frames=145-720")
print(f"[kiva] SAVED {blend_out}")
