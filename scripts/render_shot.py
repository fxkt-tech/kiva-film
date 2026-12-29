"""Generic Blender 5.3 headless render helper for kiva-film.

Examples:
  scripts/blender.cmd -b scenes/shots/test_lookdev.blend --python scripts/render_shot.py -- \
      --frame 1 --engine cycles --samples 64 --out renders/raw/test_lookdev/test_frame_0001.png

  scripts/blender.cmd -b scenes/shots/test_lookdev.blend --python scripts/render_shot.py -- \
      --frame 1 --engine eevee --res-pct 50 --out renders/raw/test_lookdev/preview_0001.png

  scripts/blender.cmd -b scenes/shots/shot010.blend --python scripts/render_shot.py -- \
      --animation --start 1 --end 144 --engine cycles --out renders/raw/shot010/shot010_

Arguments:
  --frame N           render a single still frame
  --camera NAME       use a different camera for this still without saving the scene
  --animation         render the animation range
  --engine cycles|eevee|keep
  --samples N         Cycles samples (or EEVEE TAA samples when >0)
  --res-pct N         resolution percentage (e.g. 50 for half-size preview)
  --out PATH          still: output .png path (or directory); animation: output prefix
  --denoiser NAME     optional Cycles denoiser override, e.g. OPENIMAGEDENOISE / OPTIX
  --exposure F        optional exposure override
"""

from __future__ import annotations

import argparse
import os
import sys
import time

import addon_utils
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser(description="kiva-film headless render helper")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--frame", type=int, default=None)
    mode.add_argument("--animation", action="store_true")
    p.add_argument("--camera", help="Camera object name for a still render")
    p.add_argument("--engine", choices=["keep", "cycles", "eevee"], default="keep")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--res-pct", type=int, default=None)
    p.add_argument("--out", required=True)
    p.add_argument("--denoiser", default=None)
    p.add_argument("--exposure", type=float, default=None)
    p.add_argument("--start", type=int, default=None)
    p.add_argument("--end", type=int, default=None)
    args = p.parse_args(argv)
    if args.camera and args.animation:
        p.error("--camera is only supported with --frame")
    return args


def resolve_path(path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def configure_cycles(scene, args):
    addon_utils.enable("cycles", default_set=True, persistent=True)
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles").preferences
    preferred = "OPTIX"
    gpu_ok = False
    try:
        prefs.compute_device_type = preferred
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = dev.type == preferred
            if dev.use:
                gpu_ok = True
    except Exception as exc:
        print(f"[kiva] WARN could not configure {preferred}: {exc!r}")
    scene.cycles.device = "GPU" if gpu_ok else "CPU"
    if args.samples is not None:
        scene.cycles.samples = max(1, int(args.samples))
    try:
        scene.cycles.use_denoising = True
        if args.denoiser:
            scene.cycles.denoiser = args.denoiser
    except Exception as exc:
        print(f"[kiva] WARN denoiser config: {exc!r}")
    print(f"[kiva] CYCLES device={scene.cycles.device} compute={getattr(prefs, 'compute_device_type', '?')} samples={scene.cycles.samples} denoiser={getattr(scene.cycles, 'denoiser', '?')}")
    for dev in getattr(prefs, "devices", []):
        print(f"[kiva]   device {dev.name!r} type={dev.type} use={dev.use}")


def configure_eevee(scene, args):
    scene.render.engine = "BLENDER_EEVEE"
    if args.samples is not None and hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = max(1, int(args.samples))
    print(f"[kiva] EEVEE engine={scene.render.engine} taa={getattr(getattr(scene, 'eevee', None), 'taa_render_samples', '?')}")


def main():
    args = parse_args()
    scene = bpy.context.scene
    if args.engine == "cycles":
        configure_cycles(scene, args)
    elif args.engine == "eevee":
        configure_eevee(scene, args)
    else:
        print(f"[kiva] keeping engine={scene.render.engine}")

    if args.res_pct is not None:
        scene.render.resolution_percentage = max(1, min(100, int(args.res_pct)))
    if args.exposure is not None:
        scene.view_settings.exposure = float(args.exposure)

    out = resolve_path(args.out)
    os.makedirs(os.path.dirname(out) or ROOT, exist_ok=True)
    started = time.time()

    if args.frame is not None:
        output_path = out
        if os.path.isdir(output_path) or output_path.endswith(("/", "\\")):
            output_path = os.path.join(output_path, f"frame_{args.frame:04d}.png")
        elif not os.path.splitext(output_path)[1]:
            output_path = output_path + ".png"
        os.makedirs(os.path.dirname(output_path) or ROOT, exist_ok=True)
        scene.frame_set(int(args.frame))
        if args.camera:
            camera = scene.objects.get(args.camera)
            if camera is None or camera.type != "CAMERA":
                raise ValueError(f"Camera not found in {scene.name}: {args.camera!r}")
            scene.camera = camera
            print(f"[kiva] camera={camera.name} lens={camera.data.lens}mm")
        scene.render.filepath = output_path
        bpy.ops.render.render(write_still=True)
        elapsed = time.time() - started
        print(f"[kiva] RENDER_OK still frame={args.frame} engine={scene.render.engine} res={scene.render.resolution_x * scene.render.resolution_percentage // 100}x{scene.render.resolution_y * scene.render.resolution_percentage // 100} elapsed={elapsed:.1f}s -> {output_path}")
    else:
        if args.start is not None:
            scene.frame_start = int(args.start)
        if args.end is not None:
            scene.frame_end = int(args.end)
        # Blender appends frame numbers + extension to this path/prefix.
        scene.render.filepath = out
        bpy.ops.render.render(animation=True)
        elapsed = time.time() - started
        print(f"[kiva] RENDER_OK animation frames={scene.frame_start}-{scene.frame_end} engine={scene.render.engine} elapsed={elapsed:.1f}s -> {out}")


if __name__ == "__main__":
    main()
