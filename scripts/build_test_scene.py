"""Build the kiva-film test look-dev scene (Blender 5.3.0, headless).

What this scene is
------------------
A *pipeline / lighting / composition* test for the "写实二次元" target:
- industrial dusk environment (wet concrete deck, railings, crates, megastructures)
- a stylized anime-proportioned *placeholder* character (helmet, white jacket,
  dark trousers, gear, scarf) built from procedural primitives
- warm low sunset rim light + cool fill + wet-ground reflections
- 1920x1080 camera framing and Cycles GPU render settings

This is NOT the final character asset and NOT final art. It exists to prove the
build -> save -> headless render -> inspect loop and to set a lighting baseline.

Run:
  scripts/blender.cmd -b --factory-startup --python scripts/build_test_scene.py
"""

from __future__ import annotations

import json
import math
import os
import random
import time

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "config", "project.json"), "r", encoding="utf-8") as fh:
    CFG = json.load(fh)

FMT = CFG["format"]
TEST = CFG["test_scene"]
RENDER = CFG["render"]
RNG = random.Random(20261228)

# ----------------------------------------------------------------------------
# Fresh scene + project render settings
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "SHOT_test_lookdev"
scene.render.resolution_x = int(FMT["width"])
scene.render.resolution_y = int(FMT["height"])
scene.render.resolution_percentage = 100
scene.render.fps = int(FMT["fps"])
scene.frame_start = int(FMT["frame_start"])
scene.frame_end = int(FMT["frame_end"])
scene.frame_set(int(TEST["test_frame"]))

scene.render.engine = RENDER["final_engine"]
scene.cycles.samples = int(RENDER["samples_test"])
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 2
scene.cycles.transparent_max_bounces = 4
scene.cycles.volume_bounces = 0
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.render.film_transparent = False
scene.render.use_motion_blur = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 30

# Colour management: AgX, medium-high contrast gives a filmic dusk look without
# crushing the saturated anime accent colours.
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = RENDER.get("color_look", "AgX - Medium High Contrast")
except Exception as exc:  # pragma: no cover - depends on Blender's look list
    print("[kiva] WARN could not set look:", exc)
scene.view_settings.exposure = 0.35
scene.view_settings.gamma = 1.0


# ----------------------------------------------------------------------------
# Collections
# ----------------------------------------------------------------------------
def make_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


COL_ENV = make_collection("ENV_Deck")
COL_TOWER = make_collection("ENV_Megastructure")
COL_PROPS = make_collection("ENV_Props")
COL_CHAR = make_collection("CHAR_Placeholder")
COL_LIGHT = make_collection("LIGHTS")
COL_CAM = make_collection("CAMERA")


def move_to_collection(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(value: str, alpha: float = 1.0):
    value = value.lstrip("#")
    r, g, b = (int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def make_pbr(
    name: str,
    base_hex: str,
    metallic: float = 0.0,
    roughness: float = 0.5,
    coat: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(base_hex)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = min(0.25, roughness)
    if emission_hex is not None:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = hex_rgba(base_hex)
    return mat


MAT_WET_CONCRETE = bpy.data.materials.new("MAT_WetConcrete")
MAT_WET_CONCRETE.use_nodes = True
_nt = MAT_WET_CONCRETE.node_tree
_bsdf = _nt.nodes.get("Principled BSDF")
_nt.nodes.remove(_bsdf)
_out = next((n for n in _nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
if _out is None:
    _out = _nt.nodes.new("ShaderNodeOutputMaterial")
_bsdf = _nt.nodes.new("ShaderNodeBsdfPrincipled")
_nt.links.new(_bsdf.outputs["BSDF"], _out.inputs["Surface"])
_bsdf.inputs["Metallic"].default_value = 0.0
_tc = _nt.nodes.new("ShaderNodeTexCoord")
_noise = _nt.nodes.new("ShaderNodeTexNoise")
_noise.inputs["Scale"].default_value = 2.6
_noise.inputs["Detail"].default_value = 7.0
_noise.inputs["Roughness"].default_value = 0.58
_nt.links.new(_tc.outputs["Object"], _noise.inputs["Vector"])
_col_ramp = _nt.nodes.new("ShaderNodeValToRGB")
_col_ramp.color_ramp.elements[0].position = 0.38
_col_ramp.color_ramp.elements[0].color = (0.018, 0.020, 0.024, 1.0)
_col_ramp.color_ramp.elements[1].position = 0.68
_col_ramp.color_ramp.elements[1].color = (0.085, 0.088, 0.095, 1.0)
_nt.links.new(_noise.outputs["Fac"], _col_ramp.inputs["Fac"])
_nt.links.new(_col_ramp.outputs["Color"], _bsdf.inputs["Base Color"])
_rough_ramp = _nt.nodes.new("ShaderNodeValToRGB")
_rough_ramp.color_ramp.elements[0].position = 0.36
_rough_ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1.0)  # wet / puddle-like
_rough_ramp.color_ramp.elements[1].position = 0.70
_rough_ramp.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)  # damp concrete
_nt.links.new(_noise.outputs["Fac"], _rough_ramp.inputs["Fac"])
_nt.links.new(_rough_ramp.outputs["Color"], _bsdf.inputs["Roughness"])
_bump = _nt.nodes.new("ShaderNodeBump")
_bump.inputs["Strength"].default_value = 0.12
_bump.inputs["Distance"].default_value = 0.015
_nt.links.new(_noise.outputs["Fac"], _bump.inputs["Height"])
_nt.links.new(_bump.outputs["Normal"], _bsdf.inputs["Normal"])

MAT_LOWER_GROUND = make_pbr("MAT_LowerGround", "#12151c", metallic=0.0, roughness=0.75)

MAT_DECK_EDGE = make_pbr("MAT_DeckEdge", "#20242b", metallic=0.5, roughness=0.42)
MAT_METAL_DARK = make_pbr("MAT_MetalDark", "#1b2028", metallic=0.75, roughness=0.36)
MAT_METAL_RAIL = make_pbr("MAT_MetalRail", "#383e46", metallic=0.8, roughness=0.3)
MAT_CRATE = make_pbr("MAT_Crate", "#323a42", metallic=0.3, roughness=0.55)
MAT_CRATE_ACCENT = make_pbr("MAT_CrateAccent", "#d07a1a", metallic=0.2, roughness=0.45)
MAT_TOWER_DARK = make_pbr("MAT_TowerDark", "#171c25", metallic=0.55, roughness=0.42)
MAT_TOWER_MID = make_pbr("MAT_TowerMid", "#2a2f3c", metallic=0.35, roughness=0.55)
MAT_TOWER_FAR = make_pbr("MAT_TowerFar", "#2a2c44", metallic=0.1, roughness=0.8)
MAT_TOWER_WARM = make_pbr("MAT_TowerDust", "#4b3e3c", metallic=0.2, roughness=0.7)

MAT_NEON_AMBER = make_pbr("MAT_NeonAmber", "#1a0f05", emission_hex="#ff9b3d", emission_strength=18.0, roughness=0.3)
MAT_NEON_WARM = make_pbr("MAT_NeonWarm", "#1a0d04", emission_hex="#ff7a2a", emission_strength=8.0, roughness=0.3)
MAT_NEON_COOL = make_pbr("MAT_NeonCool", "#06121a", emission_hex="#7bd3ff", emission_strength=10.0, roughness=0.3)
MAT_NEON_RED = make_pbr("MAT_NeonRed", "#160404", emission_hex="#ff3b2a", emission_strength=14.0, roughness=0.3)

# Character placeholder palette: off-white jacket, charcoal under-suit, amber accents.
MAT_JACKET = make_pbr("MAT_CHAR_JacketWhite", "#c9c7c0", metallic=0.0, roughness=0.62, coat=0.12)
MAT_JACKET_SHADE = make_pbr("MAT_CHAR_JacketShade", "#8f9398", metallic=0.0, roughness=0.6)
MAT_CHAR_DARK = make_pbr("MAT_CHAR_Charcoal", "#1a1d25", metallic=0.05, roughness=0.62)
MAT_CHAR_DARK2 = make_pbr("MAT_CHAR_Pants", "#262b35", metallic=0.0, roughness=0.72)
MAT_CHAR_BOOT = make_pbr("MAT_CHAR_Boot", "#101318", metallic=0.15, roughness=0.3, coat=0.2)
MAT_CHAR_ARMOR = make_pbr("MAT_CHAR_ArmorWhite", "#d8d4cb", metallic=0.15, roughness=0.32, coat=0.25)
MAT_CHAR_VISOR = make_pbr("MAT_CHAR_Visor", "#05070b", metallic=0.9, roughness=0.08, coat=0.4)
MAT_CHAR_ACCENT = make_pbr("MAT_CHAR_AccentOrange", "#d56a1a", metallic=0.2, roughness=0.42)
MAT_CHAR_SCARF = make_pbr("MAT_CHAR_ScarfCrimson", "#8f2d2b", metallic=0.0, roughness=0.78)
MAT_CHAR_GLOVE = make_pbr("MAT_CHAR_Glove", "#14171d", metallic=0.0, roughness=0.55)
MAT_CHAR_NEON = make_pbr("MAT_CHAR_Neon", "#1a0f05", emission_hex="#ffae4d", emission_strength=16.0, roughness=0.25)


# ----------------------------------------------------------------------------
# Primitive helpers
# ----------------------------------------------------------------------------
def add_box(name, loc, dims, mat, col, rot=(0.0, 0.0, 0.0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dims
    move_to_collection(obj, col)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_sphere(name, loc, radii, mat, col, parent=None, segments=32, rings=16, rot=(0.0, 0.0, 0.0)):
    if isinstance(radii, (int, float)):
        radii = (radii, radii, radii)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = radii
    for poly in obj.data.polygons:
        poly.use_smooth = True
    move_to_collection(obj, col)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_tube(name, p1, p2, radius, mat, col, parent=None, vertices=24, flatten_y=1.0, radius2=None):
    """Cone/cylinder whose local +Z runs from p1 -> p2 (radius at p1 = radius1)."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    vec = p2 - p1
    length = vec.length
    r1 = float(radius)
    r2 = float(radius if radius2 is None else radius2)
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices,
        radius1=r1,
        radius2=r2,
        depth=length,
        location=(p1 + p2) * 0.5,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = vec.to_track_quat("Z", "Y")
    if flatten_y != 1.0:
        obj.scale = (1.0, flatten_y, 1.0)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    move_to_collection(obj, col)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


# ----------------------------------------------------------------------------
# World: dusk gradient
# ----------------------------------------------------------------------------
world = bpy.data.worlds.new("WORLD_DuskGradient")
scene.world = world
world.use_nodes = True
wnt = world.node_tree
for node in list(wnt.nodes):
    wnt.nodes.remove(node)
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
w_bg = wnt.nodes.new("ShaderNodeBackground")
w_tc = wnt.nodes.new("ShaderNodeTexCoord")
w_sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
w_ramp = wnt.nodes.new("ShaderNodeValToRGB")
w_ramp.color_ramp.interpolation = "EASE"
wnt.links.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wnt.links.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
wnt.links.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

sky_stops = [
    (0.00, (1.00, 0.330, 0.105, 1.0)),   # horizon: warm sunset orange
    (0.09, (0.78, 0.235, 0.215, 1.0)),   # low sky: hot rose
    (0.24, (0.215, 0.135, 0.285, 1.0)),  # mid sky: dusty violet
    (0.55, (0.028, 0.040, 0.110, 1.0)),  # upper sky: deep blue
    (1.00, (0.006, 0.012, 0.045, 1.0)),  # zenith: near navy
]
els = w_ramp.color_ramp.elements
els[0].position, els[0].color = sky_stops[0][0], sky_stops[0][1]
els[1].position, els[1].color = sky_stops[-1][0], sky_stops[-1][1]
for pos, color in sky_stops[1:-1]:
    el = els.new(pos)
    el.color = color
w_bg.inputs["Strength"].default_value = 1.15


# ----------------------------------------------------------------------------
# Environment: lower city ground, raised wet deck, railings, props
# ----------------------------------------------------------------------------
# Huge lower ground far below the platform.
bpy.ops.mesh.primitive_plane_add(size=500.0, location=(0.0, 40.0, -6.0))
lower_ground = bpy.context.active_object
lower_ground.name = "ENV_LowerGround"
move_to_collection(lower_ground, COL_ENV)
lower_ground.data.materials.append(MAT_LOWER_GROUND)

# Main deck: top surface at z = 0.0, camera and character stand on it.
add_box("ENV_Deck", (0.0, -4.0, -0.15), (34.0, 12.8, 0.30), MAT_WET_CONCRETE, COL_ENV)
add_box("ENV_DeckFrontLip", (0.0, 2.38, 0.05), (34.0, 0.10, 0.10), MAT_DECK_EDGE, COL_ENV)

# Railing behind the character at y = 2.2 (drop-off just beyond it).
RAIL_Y = 2.2
rail_objs = []
for x in [-5.5, -4.0, -2.5, -1.0, 0.5, 2.0, 3.5, 5.0, 6.5]:
    rail_objs.append(add_tube(f"ENV_RailPost_{x:+.1f}".replace(".", "_"), (x, RAIL_Y, 0.0), (x, RAIL_Y, 1.15), 0.045, MAT_METAL_RAIL, COL_ENV))
for zi, z in enumerate([0.38, 0.76, 1.15]):
    rail_objs.append(add_tube(f"ENV_RailBar_{zi}", (-6.0, RAIL_Y, z), (7.0, RAIL_Y, z), 0.038 if zi < 2 else 0.05, MAT_METAL_RAIL, COL_ENV))
# Amber warning lamps on a couple of posts.
for i, x in enumerate([-2.5, 3.5]):
    add_sphere(f"ENV_RailLamp_{i}", (x, RAIL_Y, 1.22), 0.055, MAT_NEON_AMBER, COL_PROPS, segments=24, rings=12)

# Small platform beacon on the left midground for depth and a bokeh-friendly hotspot.
add_tube("ENV_BeaconPole", (-4.6, 2.0, 0.0), (-4.6, 2.0, 2.6), 0.06, MAT_METAL_DARK, COL_PROPS)
add_box("ENV_BeaconHead", (-4.6, 2.0, 2.62), (0.42, 0.16, 0.08), MAT_METAL_DARK, COL_PROPS)
add_sphere("ENV_BeaconLight", (-4.6, 1.90, 2.58), 0.045, MAT_NEON_AMBER, COL_PROPS, segments=16, rings=8)

# Foreground crates on the left to frame the composition.
crate1 = add_box("ENV_Crate_A", (-2.85, 1.15, 0.55), (1.10, 0.85, 1.10), MAT_CRATE, COL_PROPS, rot=(0.0, 0.0, math.radians(14)))
add_box("ENV_Crate_A_Stripe", (-2.85, 1.15, 0.86), (1.125, 0.87, 0.12), MAT_CRATE_ACCENT, COL_PROPS, rot=(0.0, 0.0, math.radians(14)))
add_box("ENV_Crate_B", (-2.05, 1.55, 0.32), (0.63, 0.56, 0.64), MAT_CRATE, COL_PROPS, rot=(0.0, 0.0, math.radians(-8)))
add_box("ENV_Crate_B_Lid", (-2.05, 1.55, 0.655), (0.66, 0.59, 0.05), MAT_METAL_DARK, COL_PROPS, rot=(0.0, 0.0, math.radians(-8)))
# A dark barrel-like cylinder near the crates.
add_tube("ENV_Barrel", (-4.0, 1.5, 0.0), (-4.0, 1.5, 0.92), 0.30, MAT_METAL_DARK, COL_PROPS, vertices=32)
add_tube("ENV_BarrelRimTop", (-4.0, 1.5, 0.90), (-4.0, 1.5, 0.95), 0.315, MAT_METAL_RAIL, COL_PROPS, vertices=32)
add_tube("ENV_BarrelRimMid", (-4.0, 1.5, 0.45), (-4.0, 1.5, 0.49), 0.308, MAT_METAL_RAIL, COL_PROPS, vertices=32)


# ----------------------------------------------------------------------------
# Background megastructures / skyline
# ----------------------------------------------------------------------------
def add_window(name, loc, dims, mat):
    return add_box(name, loc, dims, mat, COL_TOWER)


# Tower A: dominant dark monolith on the left.
add_box("TWR_A_Main", (-6.6, 28.0, 9.5), (4.6, 5.0, 31.0), MAT_TOWER_DARK, COL_TOWER)
add_box("TWR_A_Shoulder", (-9.8, 29.0, 4.5), (2.8, 4.2, 21.0), MAT_TOWER_MID, COL_TOWER)
add_box("TWR_A_Crown", (-6.6, 28.0, 21.0), (5.4, 5.6, 1.2), MAT_TOWER_DARK, COL_TOWER)
# Emissive strip/hatch lights on the camera-facing face (front y = 25.45).
for i in range(14):
    wx = -8.15 + (i % 3) * 1.25 + RNG.uniform(-0.08, 0.08)
    wz = 0.6 + i * 1.15 + RNG.uniform(-0.2, 0.2)
    mat = MAT_NEON_WARM if i % 4 else MAT_NEON_AMBER
    add_window(f"TWR_A_Window_{i:02d}", (wx, 25.44, wz), (0.16, 0.08, 0.52), mat)
# Vertical service spine on tower A.
add_box("TWR_A_Spine", (-4.1, 25.7, 8.0), (0.22, 0.35, 17.0), MAT_METAL_RAIL, COL_TOWER)
for i in range(4):
    add_sphere(f"TWR_A_SpineLight_{i}", (-4.1, 25.45, 3.0 + i * 3.2), 0.10, MAT_NEON_AMBER, COL_TOWER, segments=16, rings=8)

# Tower B: right-side tall building with cool windows.
add_box("TWR_B_Main", (11.5, 41.0, 9.0), (4.2, 4.2, 30.0), MAT_TOWER_MID, COL_TOWER)
add_box("TWR_B_Cap", (11.5, 41.0, 24.4), (4.8, 4.8, 0.9), MAT_TOWER_DARK, COL_TOWER)
for i in range(11):
    wx = 10.4 + (i % 2) * 1.9
    wz = 1.0 + i * 1.5
    add_window(f"TWR_B_Window_{i:02d}", (wx, 38.88, wz), (0.22, 0.08, 0.62), MAT_NEON_COOL if i % 3 else MAT_NEON_WARM)
# Antenna mast + red beacon on tower B.
add_tube("TWR_B_Antenna", (11.5, 41.0, 24.8), (11.5, 41.0, 30.5), 0.10, MAT_METAL_DARK, COL_TOWER, vertices=12)
add_sphere("TWR_B_Beacon", (11.5, 41.0, 30.6), 0.20, MAT_NEON_RED, COL_TOWER, segments=16, rings=8)

# Midground lower blocks between deck and the far towers.
add_box("BLD_MidLeft", (-4.4, 14.0, -1.0), (3.6, 3.2, 10.0), MAT_TOWER_MID, COL_TOWER)
add_box("BLD_MidLeft_Roof", (-4.4, 14.0, 4.2), (3.9, 3.5, 0.4), MAT_TOWER_DARK, COL_TOWER)
for i in range(4):
    add_window(f"BLD_MidLeft_Win_{i}", (-5.3 + i * 0.62, 12.38, 0.2 + (i % 2) * 1.1), (0.24, 0.06, 0.38), MAT_NEON_WARM if i % 2 else MAT_NEON_AMBER)
add_tube("BLD_MidLeft_Mast", (-5.6, 14.6, 4.4), (-5.6, 14.6, 7.4), 0.05, MAT_METAL_DARK, COL_TOWER, vertices=10)
add_sphere("BLD_MidLeft_RedLight", (-5.6, 14.6, 7.45), 0.09, MAT_NEON_RED, COL_TOWER, segments=12, rings=6)

add_box("BLD_MidRight", (5.6, 17.0, -1.5), (3.0, 3.3, 9.0), MAT_TOWER_WARM, COL_TOWER)
add_box("BLD_MidRight_Roof", (5.6, 17.0, 3.15), (3.3, 3.6, 0.35), MAT_TOWER_DARK, COL_TOWER)
add_box("BLD_MidRight_Lightbar", (5.6, 15.32, 2.2), (2.4, 0.08, 0.14), MAT_NEON_COOL, COL_TOWER)

# Skybridge / rail beam across the distant skyline.
add_box("ENV_SkyBridge", (-2.0, 35.0, 12.8), (27.0, 1.0, 0.55), MAT_TOWER_DARK, COL_TOWER)
for i, bx in enumerate([-10.0, -5.0, 0.0, 5.0, 9.5]):
    add_sphere(f"ENV_SkyBridge_Light_{i}", (bx, 34.45, 13.15), 0.09, MAT_NEON_RED if i % 2 == 0 else MAT_NEON_WARM, COL_TOWER, segments=12, rings=6)

# Far skyline silhouettes.
far_blocks = [
    (-25.0, 62.0, 11.0, 9.0, 25.0), (-17.0, 75.0, 8.0, 8.0, 19.0), (-11.0, 58.0, 7.0, 7.0, 15.0),
    (0.5, 67.0, 9.0, 8.0, 20.0), (7.0, 74.0, 8.0, 8.0, 18.0), (16.0, 64.0, 10.0, 9.0, 24.0),
    (23.0, 82.0, 12.0, 10.0, 28.0), (-1.0, 92.0, 13.0, 9.0, 15.0), (31.0, 95.0, 11.0, 9.0, 26.0),
]
for i, (fx, fy, fw, fd, fh) in enumerate(far_blocks):
    add_box(f"FAR_Block_{i:02d}", (fx, fy, -6.0 + fh * 0.5), (fw, fd, fh), MAT_TOWER_FAR, COL_TOWER)
    # sparse tiny warm window dots on far blocks
    for j in range(3):
        add_window(
            f"FAR_Block_{i:02d}_Dot_{j}",
            (fx + RNG.uniform(-fw * 0.28, fw * 0.28), fy - fd * 0.5 - 0.03, fx * 0.0 + RNG.uniform(-3.0, 3.0) + fh * 0.45),
            (0.28, 0.05, 0.22),
            MAT_NEON_WARM if (i + j) % 2 else MAT_NEON_COOL,
        )

# Scattered small warm lights on the lower ground/far city (depth cues).
for i in range(16):
    lx = RNG.uniform(-22.0, 22.0)
    ly = RNG.uniform(9.0, 30.0)
    add_box(f"FAR_CityLight_{i:02d}", (lx, ly, -5.94), (0.30, 0.22, 0.05), MAT_NEON_WARM if i % 3 else MAT_NEON_COOL, COL_TOWER)


# ----------------------------------------------------------------------------
# Character placeholder (anime proportioned; local coords, facing -Y)
# ----------------------------------------------------------------------------
char_root = bpy.data.objects.new("CHAR_Placeholder_root", None)
COL_CHAR.objects.link(char_root)
char_root.empty_display_type = "PLAIN_AXES"
char_root.empty_display_size = 0.3


def c_sphere(name, loc, radii, mat, segments=28, rings=14, rot=(0.0, 0.0, 0.0)):
    return add_sphere(name, loc, radii, mat, COL_CHAR, parent=char_root, segments=segments, rings=rings, rot=rot)


def c_tube(name, p1, p2, radius, mat, radius2=None, vertices=20, flatten_y=1.0):
    return add_tube(name, p1, p2, radius, mat, COL_CHAR, parent=char_root, vertices=vertices, radius2=radius2, flatten_y=flatten_y)


# --- head: white helmet + glossy black visor + amber slit --------------------
c_sphere("CHAR_Helmet", (0.0, 0.0, 1.575), (0.132, 0.142, 0.155), MAT_CHAR_ARMOR)
c_sphere("CHAR_HelmetJaw", (0.0, -0.045, 1.50), (0.108, 0.118, 0.105), MAT_CHAR_DARK)
c_sphere("CHAR_Visor", (0.0, -0.108, 1.588), (0.104, 0.050, 0.058), MAT_CHAR_VISOR)
add_box("CHAR_VisorGlow", (0.0, -0.156, 1.594), (0.092, 0.008, 0.010), MAT_CHAR_NEON, COL_CHAR, parent=char_root)
add_box("CHAR_VisorGlowSmall", (0.0, -0.158, 1.568), (0.035, 0.008, 0.006), MAT_CHAR_NEON, COL_CHAR, parent=char_root)
# Ear/comm modules on both sides of the helmet.
for side, sx in (("L", -1.0), ("R", 1.0)):
    c_tube(f"CHAR_EarModule_{side}", (sx * 0.125, 0.0, 1.575), (sx * 0.168, 0.0, 1.575), 0.046, MAT_METAL_DARK)
    c_sphere(f"CHAR_EarDot_{side}", (sx * 0.170, -0.012, 1.585), 0.012, MAT_CHAR_NEON, segments=12, rings=6)
# Neck.
c_tube("CHAR_Neck", (0.0, 0.0, 1.38), (0.0, 0.0, 1.48), 0.046, MAT_CHAR_DARK)

# --- torso / jacket ----------------------------------------------------------
c_sphere("CHAR_Pelvis", (0.0, 0.0, 0.90), (0.150, 0.105, 0.120), MAT_CHAR_DARK2)
c_tube("CHAR_Torso", (0.0, 0.0, 0.98), (0.0, 0.0, 1.40), 0.155, MAT_JACKET, radius2=0.205, flatten_y=0.66, vertices=32)
c_tube("CHAR_CoatHem", (0.0, 0.0, 0.70), (0.0, 0.0, 1.02), 0.255, MAT_JACKET, radius2=0.155, flatten_y=0.68, vertices=32)
c_tube("CHAR_Belt", (0.0, 0.0, 0.985), (0.0, 0.0, 1.035), 0.160, MAT_CHAR_DARK, flatten_y=0.69, vertices=32)
# Front zipper / harness and a small glowing chest bar.
add_box("CHAR_FrontHarness", (0.0, -0.104, 1.205), (0.040, 0.020, 0.33), MAT_CHAR_DARK, COL_CHAR, parent=char_root)
add_box("CHAR_ChestGlow", (0.0, -0.118, 1.285), (0.088, 0.010, 0.016), MAT_CHAR_NEON, COL_CHAR, parent=char_root)
# Side pockets / belt pouches.
add_box("CHAR_Pouch_L", (-0.155, -0.015, 0.95), (0.07, 0.11, 0.12), MAT_CHAR_DARK, COL_CHAR, parent=char_root)
add_box("CHAR_Pouch_R", (0.155, -0.015, 0.95), (0.07, 0.11, 0.12), MAT_CHAR_DARK, COL_CHAR, parent=char_root)
add_box("CHAR_PouchAccent", (-0.155, -0.075, 0.965), (0.05, 0.012, 0.032), MAT_CHAR_ACCENT, COL_CHAR, parent=char_root)

# --- shoulders / arms --------------------------------------------------------
c_sphere("CHAR_ShoulderPad_L", (-0.212, 0.0, 1.33), (0.092, 0.096, 0.080), MAT_CHAR_ARMOR)
c_sphere("CHAR_ShoulderPad_R", (0.212, 0.0, 1.33), (0.092, 0.096, 0.080), MAT_CHAR_ARMOR)

# Left arm (viewer's left): hanging relaxed, slightly bent.
L_shoulder, L_elbow, L_wrist, L_hand = (-0.215, 0.0, 1.31), (-0.295, -0.03, 1.08), (-0.265, -0.095, 0.87), (-0.255, -0.120, 0.81)
c_tube("CHAR_ArmL_Upper", L_shoulder, L_elbow, 0.060, MAT_JACKET, radius2=0.052)
c_sphere("CHAR_ArmL_Elbow", L_elbow, 0.056, MAT_JACKET, segments=20, rings=10)
c_tube("CHAR_ArmL_Fore", L_elbow, L_wrist, 0.050, MAT_CHAR_DARK, radius2=0.043)
c_sphere("CHAR_ArmL_Wrist", L_wrist, 0.048, MAT_CHAR_GLOVE, segments=20, rings=10)
c_sphere("CHAR_ArmL_Hand", L_hand, (0.047, 0.056, 0.064), MAT_CHAR_GLOVE, segments=20, rings=10)
# Orange armband on upper arm.
_ab = Vector(L_shoulder).lerp(Vector(L_elbow), 0.58)
_ab_dir = (Vector(L_elbow) - Vector(L_shoulder)).normalized()
c_tube("CHAR_ArmL_Band", _ab - _ab_dir * 0.022, _ab + _ab_dir * 0.022, 0.0615, MAT_CHAR_ACCENT)

# Right arm: bent forward, hand near chest as if checking a wrist device.
R_shoulder, R_elbow, R_wrist, R_hand = (0.215, 0.0, 1.31), (0.305, -0.055, 1.10), (0.268, -0.255, 1.005), (0.258, -0.295, 0.978)
c_tube("CHAR_ArmR_Upper", R_shoulder, R_elbow, 0.060, MAT_JACKET, radius2=0.052)
c_sphere("CHAR_ArmR_Elbow", R_elbow, 0.056, MAT_JACKET, segments=20, rings=10)
c_tube("CHAR_ArmR_Fore", R_elbow, R_wrist, 0.050, MAT_CHAR_DARK, radius2=0.043)
c_sphere("CHAR_ArmR_Wrist", R_wrist, 0.048, MAT_CHAR_GLOVE, segments=20, rings=10)
c_sphere("CHAR_ArmR_Hand", R_hand, (0.048, 0.056, 0.060), MAT_CHAR_GLOVE, segments=20, rings=10)
# Small wrist device with amber screen.
c_tube("CHAR_WristDevice", (0.272, -0.225, 1.018), (0.262, -0.272, 0.995), 0.055, MAT_METAL_DARK, vertices=16)
add_box("CHAR_WristScreen", (0.258, -0.255, 1.022), (0.045, 0.012, 0.020), MAT_CHAR_NEON, COL_CHAR, parent=char_root)

# --- legs / boots ------------------------------------------------------------
def build_leg(side: str, hip, knee, ankle, foot_center):
    hip, knee, ankle = Vector(hip), Vector(knee), Vector(ankle)
    c_tube(f"CHAR_Leg{side}_Thigh", hip, knee, 0.080, MAT_CHAR_DARK2, radius2=0.064)
    c_sphere(f"CHAR_Leg{side}_Knee", knee, 0.065, MAT_CHAR_DARK2, segments=20, rings=10)
    c_sphere(f"CHAR_Leg{side}_KneePad", knee + Vector((0.0, -0.030, 0.008)), (0.060, 0.045, 0.060), MAT_CHAR_ARMOR, segments=20, rings=10)
    c_tube(f"CHAR_Leg{side}_Calf", knee, ankle, 0.061, MAT_CHAR_DARK2, radius2=0.045)
    c_sphere(f"CHAR_Leg{side}_Ankle", ankle, 0.050, MAT_CHAR_BOOT, segments=20, rings=10)
    # Boot cuff + foot shape; ellipsoid's bottom touches z = 0.
    c_tube(f"CHAR_Leg{side}_BootCuff", ankle + Vector((0.0, 0.0, 0.04)), ankle + Vector((0.0, 0.0, 0.15)), 0.060, MAT_CHAR_BOOT, radius2=0.055, vertices=20)
    c_sphere(f"CHAR_Leg{side}_Boot", foot_center, (0.062, 0.135, 0.065), MAT_CHAR_BOOT, segments=24, rings=12)
    add_box(f"CHAR_Leg{side}_BootSole", (foot_center[0], foot_center[1], 0.018), (0.105, 0.25, 0.036), MAT_METAL_DARK, COL_CHAR, parent=char_root)


build_leg("L", (-0.085, 0.0, 0.88), (-0.100, -0.03, 0.48), (-0.105, 0.02, 0.115), (-0.105, -0.045, 0.065))
build_leg("R", (0.090, 0.0, 0.88), (0.120, -0.080, 0.50), (0.130, -0.150, 0.115), (0.130, -0.215, 0.065))

# Small orange accent stripes on the coat hem (two thin panels at the front).
add_box("CHAR_CoatAccent_L", (-0.105, -0.160, 0.84), (0.035, 0.012, 0.17), MAT_CHAR_ACCENT, COL_CHAR, rot=(math.radians(-10), 0.0, 0.0), parent=char_root)
add_box("CHAR_CoatAccent_R", (0.105, -0.160, 0.84), (0.035, 0.012, 0.17), MAT_CHAR_ACCENT, COL_CHAR, rot=(math.radians(-10), 0.0, 0.0), parent=char_root)

# --- backpack / gear / antenna ----------------------------------------------
add_box("CHAR_Backpack", (0.0, 0.145, 1.19), (0.25, 0.13, 0.30), MAT_CHAR_DARK, COL_CHAR, parent=char_root)
add_box("CHAR_BackpackPanel", (0.0, 0.214, 1.20), (0.16, 0.015, 0.19), MAT_METAL_DARK, COL_CHAR, parent=char_root)
add_box("CHAR_BackpackGlow", (0.0, 0.224, 1.27), (0.085, 0.008, 0.016), MAT_CHAR_NEON, COL_CHAR, parent=char_root)
c_tube("CHAR_Antenna", (0.085, 0.19, 1.34), (0.10, 0.21, 1.64), 0.008, MAT_METAL_DARK, vertices=10)
c_sphere("CHAR_AntennaTip", (0.10, 0.21, 1.65), 0.016, MAT_CHAR_NEON, segments=12, rings=6)

# --- scarf: 5 overlapping ellipsoids trailing behind/right ------------------
for i, (center, radii) in enumerate([
    ((0.025, 0.085, 1.425), (0.070, 0.052, 0.075)),
    ((0.060, 0.140, 1.370), (0.062, 0.046, 0.070)),
    ((0.105, 0.205, 1.290), (0.056, 0.040, 0.066)),
    ((0.150, 0.265, 1.195), (0.050, 0.034, 0.060)),
    ((0.195, 0.315, 1.095), (0.043, 0.028, 0.055)),
]):
    c_sphere(f"CHAR_Scarf_{i}", center, radii, MAT_CHAR_SCARF, segments=20, rings=10)

# Position + orient the whole placeholder (built at origin facing -Y).
char_root.location = (1.30, 0.15, 0.0)
char_root.rotation_euler = (0.0, 0.0, math.radians(-25.0))


# ----------------------------------------------------------------------------
# Lights
# ----------------------------------------------------------------------------
def add_area_light(name, loc, target, power_w, color_hex, size, shape="DISK"):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = power_w
    data.color = hex_rgba(color_hex)[:3]
    data.shape = shape
    data.size = size
    obj = bpy.data.objects.new(name, data)
    COL_LIGHT.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return obj


# Warm low sunset rim/key from behind-left.
add_area_light("LIGHT_SunsetRim_Warm", (-3.8, 5.4, 2.5), (1.3, 0.15, 1.15), 1700.0, "#ff7a33", 2.2, "DISK")
# Cool sky fill from camera-right/front.
add_area_light("LIGHT_SkyFill_Cool", (5.4, -4.4, 2.6), (1.3, 0.15, 1.05), 520.0, "#7ea7ff", 4.0, "DISK")
# Soft warm bounce on the front-left, low.
add_area_light("LIGHT_FrontBounce_Warm", (-0.8, -3.3, 0.9), (1.3, 0.15, 1.0), 130.0, "#ff9c66", 3.0, "DISK")
# Optional narrow kicker on the character's visor/chest from front-right.
add_area_light("LIGHT_VisorKick", (4.8, -1.5, 1.5), (1.3, 0.15, 1.3), 80.0, "#ffd1a0", 0.8, "DISK")


# ----------------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("CAM_Shot_test_lookdev")
cam_data.lens = 36.0
cam_data.sensor_width = 36.0
cam_data.sensor_fit = "HORIZONTAL"
cam_obj = bpy.data.objects.new("CAM_Shot_test_lookdev", cam_data)
COL_CAM.objects.link(cam_obj)
cam_obj.location = (4.6, -10.0, 1.05)
cam_target = Vector((0.6, 0.2, 1.78))
cam_obj.rotation_euler = (cam_target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

# Shallow-ish depth of field to separate the character from the megastructures.
focus = bpy.data.objects.new("CAM_Focus_Character", None)
COL_CAM.objects.link(focus)
focus.location = (1.30, 0.15, 1.05)
cam_data.dof.use_dof = True
cam_data.dof.focus_object = focus
cam_data.dof.aperture_fstop = 4.0

scene.camera = cam_obj

# View-layer / metadata stamps baked into the saved .blend (not into the image).
scene["kiva_shot"] = TEST["shot"]
scene["kiva_style"] = CFG["style"]
scene["kiva_status"] = "test_lookdev_placeholder_character"


# ----------------------------------------------------------------------------
# Save + summary
# ----------------------------------------------------------------------------
out_blend = os.path.join(ROOT, TEST["blend"])
os.makedirs(os.path.dirname(out_blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out_blend)

obj_count = len(bpy.data.objects)
mat_count = len(bpy.data.materials)
print(f"[kiva] BUILT scene={scene.name} objects={obj_count} materials={mat_count}")
print(f"[kiva] SAVED {out_blend}")
print(f"[kiva] render={scene.render.resolution_x}x{scene.render.resolution_y} fps={scene.render.fps} frames={scene.frame_start}-{scene.frame_end} engine={scene.render.engine} samples={scene.cycles.samples}")
print(f"[kiva] camera={cam_obj.name} lens={cam_data.lens}mm")
