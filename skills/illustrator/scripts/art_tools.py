#!/usr/bin/env python3
"""Small, tested image steps between rendering and typesetting.

  art_tools.py trim SRC DST [--pad 0.06] [--threshold 28]
      cut the plain background around a picture (background = the colour at pixel (5, 5)), keep a margin
  art_tools.py crop SRC DST --box X0,Y0,X1,Y1
      cut a fixed box (pixels) out of a picture
  art_tools.py style-ref IMAGE PROMPT.json [PROMPT.json ...] [--max-side 512]
      embed IMAGE as a data: URI in each prompt's "image_input" (a style reference every render shares)

Pictures that must show an exact number of objects are never trusted to the model: render the scene empty,
then place the objects with code (see the learning-material skill, "Pictures from Replicate, counts by code").
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:
    sys.exit("missing dependency: Pillow. Run the illustrator skill's scripts/setup.sh")


def trim(src: Path, dst: Path, pad: float = 0.06, threshold: int = 28) -> tuple[int, int, int, int]:
    im = Image.open(src).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((5, 5)))
    box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > threshold else 0).getbbox()
    if box is None:
        raise SystemExit(f"{src}: the picture is all background (threshold {threshold}); nothing to trim to")
    p = int(max(box[2] - box[0], box[3] - box[1]) * pad)
    out = (max(0, box[0] - p), max(0, box[1] - p), min(im.width, box[2] + p), min(im.height, box[3] + p))
    im.crop(out).save(dst, quality=92)
    return out


def crop(src: Path, dst: Path, box: tuple[int, int, int, int]) -> None:
    im = Image.open(src)
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
        raise SystemExit(f"{src}: box {box} is outside the {im.width}x{im.height} picture")
    im.convert("RGB").crop(box).save(dst, quality=92)


def data_uri(image: Path, max_side: int) -> str:
    im = Image.open(image).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def style_ref(image: Path, prompts: list[Path], max_side: int) -> int:
    uri = data_uri(image, max_side)
    for p in prompts:
        payload = json.loads(p.read_text(encoding="utf-8"))
        payload["image_input"] = [uri]
        p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return len(prompts)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("trim")
    t.add_argument("src", type=Path)
    t.add_argument("dst", type=Path)
    t.add_argument("--pad", type=float, default=0.06)
    t.add_argument("--threshold", type=int, default=28)
    c = sub.add_parser("crop")
    c.add_argument("src", type=Path)
    c.add_argument("dst", type=Path)
    c.add_argument("--box", required=True, help="X0,Y0,X1,Y1 in pixels")
    s = sub.add_parser("style-ref")
    s.add_argument("image", type=Path)
    s.add_argument("prompts", type=Path, nargs="+")
    s.add_argument("--max-side", type=int, default=512)
    a = ap.parse_args(argv)
    if a.cmd == "trim":
        print(f"{a.dst}: box {trim(a.src, a.dst, a.pad, a.threshold)}")
    elif a.cmd == "crop":
        box = tuple(int(v) for v in a.box.split(","))
        if len(box) != 4:
            raise SystemExit("--box needs four numbers: X0,Y0,X1,Y1")
        crop(a.src, a.dst, box)
        print(f"{a.dst}: box {box}")
    else:
        print(f"style reference embedded in {style_ref(a.image, a.prompts, a.max_side)} prompt(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
