#!/usr/bin/env python3
"""Cut the picture grid still (motion probe, 1920x1080) into one transparent PNG per picture.

usage: cut_pictures.py <still.png> <drawings.tsx> <out-dir> [--page N] [--only name,name]

The grid is 5 columns x 3 rows of 384x360 cells, in the order of PICTURES in drawings.tsx
(--page N: the still shows pictures 15*N .. 15*N+14, i.e. the scene with PAGE = N).
The paper colour (cream #FFF4E0) is keyed out by colour distance, with a soft edge.
"""
import re, sys, os
from PIL import Image

def main():
    argv = sys.argv[1:]
    only, page = None, 0
    if '--only' in argv:
        k = argv.index('--only'); only = set(argv[k + 1].split(',')); del argv[k:k + 2]
    if '--page' in argv:
        k = argv.index('--page'); page = int(argv[k + 1]); del argv[k:k + 2]
    args = argv
    if len(args) != 3:
        sys.exit(__doc__)
    still, tsx, out = args
    names = re.findall(r"name:\s*'([a-z0-9_]+)'", open(tsx).read())[page * 15:page * 15 + 15]
    im = Image.open(still).convert('RGB')
    if im.size != (1920, 1080):
        sys.exit('still must be 1920x1080, got %s' % (im.size,))
    os.makedirs(out, exist_ok=True)
    bg = (255, 244, 224)
    for i, name in enumerate(names):
        if only and name not in only:
            continue
        c, r = i % 5, i // 5
        cell = im.crop((c * 384, r * 360, c * 384 + 384, r * 360 + 360))
        sq = Image.new('RGB', (384, 384), bg)
        sq.paste(cell, (0, 12))
        px = sq.load()
        rgba = Image.new('RGBA', sq.size)
        po = rgba.load()
        for y in range(384):
            for x in range(384):
                p = px[x, y]
                d = sum(abs(p[k] - bg[k]) for k in range(3))
                a = 0 if d < 12 else 255 if d > 60 else int((d - 12) * 255 / 48)
                po[x, y] = (p[0], p[1], p[2], a)
        rgba.save(os.path.join(out, name + '.png'))
        print('cut', name)

main()
