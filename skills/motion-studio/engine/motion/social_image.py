"""`motion social frame|image`: stills for social posts, drawn with the same engine, house style and shared objects as the film."""
import json
import os
import shutil

from . import rbuild, render
from .film import load_json


def extract_frame(film, scene, at, name):
    """a still from the finished film: `at` is seconds inside scene `scene` (number or slug prefix), or film time if scene is None"""
    nj = load_json(os.path.join(film.root, 'narration.json'))
    t = float(at)
    if scene is not None:
        sc = film.pick(str(scene))[0]
        t += nj['scenes'][sc]['start']
    out_dir = os.path.join(film.root, 'social', 'images', '_frames')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, name + '.png')
    render.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '%.3f' % t, '-i', os.path.join(film.root, 'film.mp4'), '-frames:v', '1', out])
    return out, t


def render_images(film):
    social = os.path.join(film.root, 'social', 'images')
    spec = load_json(os.path.join(social, 'spec.json'))
    if not spec:
        raise SystemExit('social/images/spec.json missing — see skills/social/references/image-layouts.md')
    done = []
    for im in spec['images']:
        name, w, h = im['name'], im['w'], im['h']
        opts = json.loads(json.dumps(im.get('opts', {})))
        ill = opts.get('illus') or {}
        if ill.get('frame') and not os.path.isabs(ill['frame']):
            ill['frame'] = os.path.abspath(os.path.join(social, ill['frame']))
        if ill.get('frame') and not os.path.exists(ill['frame']):
            raise SystemExit('%s: frame not found: %s' % (name, ill['frame']))
        opts['exit'] = False
        png = rbuild.use(im['layout'], opts, 2.0, out=os.path.join(social, '_' + name + '.png'), still_at=1.0, w=w, h=h, px=[w, h], t0=0, t1=0.5)
        out = os.path.join(social, name + ('.jpg' if im.get('format') == 'jpg' else '.png'))
        if im.get('format') == 'jpg':
            render.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', png, '-q:v', '2', out])
            os.remove(png)
        else:
            shutil.move(png, out)
        done.append((out, w, h, os.path.getsize(out)))
    return done
