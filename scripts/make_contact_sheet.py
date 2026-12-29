"""Make a labelled contact sheet from rendered stills (requires Pillow).

Usage:
  python scripts/make_contact_sheet.py --glob "renders/raw/previz_30s/samples/sample_*.png" \
      --out renders/raw/previz_30s/samples/contact_sheet.jpg --cols 4 --thumb-width 480
"""
from __future__ import annotations

import argparse
import glob
import os

from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--glob", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--thumb-width", type=int, default=480)
    p.add_argument("--label", action="store_true", default=True)
    args = p.parse_args()

    files = sorted(glob.glob(args.glob))
    if not files:
        raise SystemExit(f"No files matched: {args.glob}")
    images = [Image.open(f).convert("RGB") for f in files]
    tw = args.thumb_width
    th = round(images[0].height * tw / images[0].width)
    label_h = 26 if args.label else 0
    cols = args.cols
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + label_h)), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    for i, (f, im) in enumerate(zip(files, images)):
        r, c = divmod(i, cols)
        x, y = c * tw, r * (th + label_h)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y + label_h))
        if args.label:
            draw.text((x + 8, y + 4), os.path.basename(f), fill=(230, 230, 230), font=font)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    sheet.save(args.out, quality=90)
    print(f"Saved {args.out} ({len(images)} images, {sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
