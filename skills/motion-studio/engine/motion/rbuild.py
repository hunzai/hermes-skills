"""The Remotion engine: scene.tsx + spec.json (+ narration) -> props.json + a webpack bundle, then frames, stills or the
scene video. Every image a scene names (k.art('seat.png', …), k.asset(…), a card's `art`) and every font is copied into
the bundle's public folder first: Remotion's browser cannot read files from disk (file:// is refused).

  build(scene_dir)                    props + bundle + a frozen-picture check -> timing.json
  stills(scene_dir, times, out_dir)   PNG frames at those seconds
  render(scene_dir, out, jobs)        the silent scene video (1920 x 1080 h264, no audio track)
  use(name, opts, length, …)          one library component on its own (intro sting, notice, end card, social images, tests)
"""
import hashlib
import json
import os
import re
import shutil
import subprocess

from . import brand as _brand
from .clock import scene_clock
from .points import shots, windows

VENDOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(VENDOR, 'remotion')
DRIVER = os.path.join(ENGINE, 'driver.mjs')
FONTS = os.path.join(VENDOR, 'assets', 'fonts')
DATA = os.path.join(os.getenv('HERMES_HOME') or os.path.expanduser('~/.hermes'), 'motion-studio')   # engine + voice choice live outside the skill folder
APP = os.path.join(DATA, 'remotion')
STATIC_WARN_S, STATIC_FAIL_S = 8, 12
IMG = re.compile(r'\.(png|jpe?g|webp|svg|gif)$', re.I)
NAMED = re.compile(r"""k\.(?:art|asset|src)\(\s*['"]([^'"]+)['"]""")
HOUSE_FONTS = [('Anton', 400, 'anton-latin-400-normal.woff2'), ('Archivo', 400, 'archivo-latin-400-normal.woff2'), ('Archivo', 700, 'archivo-latin-700-normal.woff2')]


def node(args):
    if not os.path.exists(os.path.join(APP, 'node_modules', 'remotion')):
        raise SystemExit('the Remotion engine is not installed: run bash %s' % os.path.join(os.path.dirname(VENDOR), 'scripts', 'setup.sh'))
    args = [os.path.abspath(a) if isinstance(a, str) and os.path.sep in a else a for a in args]
    # run from the engine folder: Remotion keeps its headless Chrome in <cwd>/node_modules/.remotion and downloads a new copy into any other folder
    r = subprocess.run(['node', DRIVER] + [str(a) for a in args], capture_output=True, text=True, cwd=APP)   # driver.mjs takes the engine folder from its cwd
    if r.returncode:
        raise SystemExit('remotion %s failed:\n%s' % (args[0], (r.stderr or r.stdout)[-2500:]))
    lines = [l for l in r.stdout.strip().splitlines() if l.startswith('{')]
    return json.loads(lines[-1]) if lines else {}


def _key(path):
    return 'a/%s%s' % (hashlib.sha1(path.encode()).hexdigest()[:14], os.path.splitext(path)[1].lower())


def _font_faces(b):
    faces = [(fam, w, os.path.join(FONTS, f)) for fam, w, f in HOUSE_FONTS]
    for spec in (((b or {}).get('theme') or {}).get('fonts') or {}).values():
        for key, weight in (('file', 400), ('bold_file', 700)):
            if spec.get(key):
                faces.append((spec['family'], weight, os.path.join(b['dir'], spec[key])))
    return faces


def _resolve(name, dirs):
    """an asset reference -> an existing file: an absolute path or file:// URL as it is, a bare name searched in `dirs`"""
    p = name[7:] if name.startswith('file://') else name
    if os.path.isabs(p):
        if not os.path.exists(p):
            raise SystemExit('asset not found: %s' % name)
        return p
    for d in dirs:
        q = os.path.join(d, p)
        if os.path.exists(q):
            return q
    raise SystemExit('asset %r not found in: %s (film.json "art_dirs" names extra folders)' % (name, ', '.join(dirs) or '(no folders)'))


def _refs(payload, src):
    """every asset a render needs: names in the scene source, the card's picture, and image paths/URLs in component options"""
    out = set(NAMED.findall(src or ''))
    card = payload.get('card') or {}
    if card.get('art') and not str(card['art']).startswith(('data:', 'http')):
        out.add(card['art'])

    def walk(v):
        if isinstance(v, dict):
            [walk(x) for x in v.values()]
        elif isinstance(v, list):
            [walk(x) for x in v]
        elif isinstance(v, str) and (v.startswith('file://') or (os.path.isabs(v) and IMG.search(v))):
            out.add(v)
    walk((payload.get('use') or {}).get('opts'))
    return sorted(out)


def _prepare(work, payload, src, dirs, b, entry_import):
    """write work/public (assets + fonts), work/props.json and work/entry.tsx; bundle into work/bundle unless nothing changed"""
    pub = os.path.join(work, 'public')
    os.makedirs(pub, exist_ok=True)
    assets, faces, sig = {}, [], hashlib.sha1()
    for name in _refs(payload, src):
        path = _resolve(name, dirs)
        assets[name] = _key(path)
        os.makedirs(os.path.dirname(os.path.join(pub, assets[name])), exist_ok=True)
        shutil.copyfile(path, os.path.join(pub, assets[name]))
        sig.update(('%s %d %d' % (assets[name], os.path.getsize(path), os.path.getmtime(path))).encode())
    for fam, w, path in _font_faces(b):
        k = _key(path)
        os.makedirs(os.path.dirname(os.path.join(pub, k)), exist_ok=True)
        shutil.copyfile(path, os.path.join(pub, k))
        faces.append(dict(family=fam, weight=w, src=k))
        sig.update(('%s %d' % (k, os.path.getsize(path))).encode())
    W, H = payload.get('w', 1600), payload.get('h', 900)
    payload = dict(payload, assets=assets, fontFaces=faces, px=payload.get('px') or ([1920, 1080] if (W, H) == (1600, 900) else [W, H]))
    json.dump(payload, open(os.path.join(work, 'props.json'), 'w'), ensure_ascii=False)
    entry = os.path.join(work, 'entry.tsx')
    open(entry, 'w').write("import { registerRoot } from 'remotion';\nimport { makeRoot } from '@motion';\nimport '@motion-components';\nimport Scene from %s;\nregisterRoot(makeRoot(Scene));\n" % json.dumps(entry_import))
    for d in (os.path.join(ENGINE, 'lib'), os.path.join(ENGINE, 'components')):   # library + looks + models, recursively
        for base, dirs, files in sorted(os.walk(d)):
            dirs.sort()
            for f in sorted(files):
                sig.update(os.path.relpath(os.path.join(base, f), d).encode() + open(os.path.join(base, f), 'rb').read())
    sig.update((src or '').encode() + entry_import.encode())
    film_dir = os.path.dirname(os.path.dirname(entry_import))   # the film's shared code (drawings.tsx, models): a change rebuilds every scene
    for f in sorted(os.listdir(film_dir)) if os.path.isdir(film_dir) else []:
        if f.endswith(('.ts', '.tsx')):
            sig.update(f.encode() + open(os.path.join(film_dir, f), 'rb').read())
    stamp, bundle = os.path.join(work, 'bundle.sig'), os.path.join(work, 'bundle')
    if not (os.path.exists(stamp) and open(stamp).read() == sig.hexdigest() and os.path.isdir(bundle)):
        shutil.rmtree(bundle, ignore_errors=True)
        node(['bundle', entry, pub, bundle])
        open(stamp, 'w').write(sig.hexdigest())
    return bundle, os.path.join(work, 'props.json')


def _film_cfg(root):
    p = os.path.join(root, 'film.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def _dirs(scene_dir, root, cfg, b):
    """where bare asset names are looked up: the scene folder, the film folder, film.json "art_dirs" (relative to the film folder), the brand's images"""
    out = [scene_dir, root] + [os.path.normpath(os.path.join(root, d)) for d in cfg.get('art_dirs', [])]
    if b:
        out.append(os.path.join(b['dir'], 'images'))
    return out


def _scene(scene_dir, brand='find'):
    tsx = os.path.join(scene_dir, 'scene.tsx')
    if not os.path.exists(tsx):
        raise SystemExit('%s: scene.tsx missing — author it first (skills/film/references/author-remotion.md)' % os.path.basename(scene_dir))
    clock = scene_clock(scene_dir)
    spec = json.load(open(os.path.join(scene_dir, 'spec.json'), encoding='utf-8'))
    root = os.path.dirname(os.path.abspath(scene_dir))
    cfg = _film_cfg(root)
    b = _brand.find(root, cfg) if brand == 'find' else brand
    th = _brand.theme(b)
    card = spec.get('card')
    if card:
        card = dict(card, n=spec['n'], film=cfg.get('title', ''))
    payload = dict(card=card, points=windows(scene_dir, clock), shots=shots(scene_dir, clock) if os.path.exists(os.path.join(scene_dir, 'points.json')) else [],
                   dur=clock['dur'], lead=clock['lead'], speechEnd=clock['speech_end'], narration=clock['narration'], title=clock['title'], sentences=clock['sentences'],
                   audioOffset=clock['audio_offset'], hasAudio=clock['has_audio'], w=spec.get('w', 1600), h=spec.get('h', 900),
                   theme=dict(palette=th['palette'], fonts=th['fonts'], texture=th['texture'], points=th['points']))
    src = open(tsx, encoding='utf-8').read()
    bundle, props = _prepare(os.path.join(scene_dir, '.remotion'), payload, src, _dirs(scene_dir, root, cfg, b), b, tsx)
    return bundle, props, clock


def build(scene_dir, brand='find'):
    bundle, props, clock = _scene(scene_dir, brand)
    m = node(['motion', bundle, props, clock['lead']])          # renders every 0.5 s (small): any error in the scene fails here
    pts = os.path.exists(os.path.join(scene_dir, 'points.json'))
    narrated = len([s for s in (shots(scene_dir, clock) if pts else []) if not s.get('skip')])
    off = m.get('offframe') or []
    json.dump(dict(dur=clock['dur'], lead=clock['lead'], audio=clock['has_audio'], engine='remotion', static_s=m['static_s'], static_at=m['static_at'], thin=[], shots=narrated, offframe=off),
              open(os.path.join(scene_dir, 'timing.json'), 'w'))
    warn = '' if m['static_s'] <= STATIC_WARN_S else '\n  WARN  nothing moves for %.0f s from t=%.0f s — add a moving demonstration there' % (m['static_s'], m['static_at'])
    for o in off:
        warn += '\n  FAIL  text cut off by the frame edge at t=%s–%s s: "%s" spans x %s–%s, y %s–%s (%s px outside) — move it inside, anchor it to the inner edge' % (
            o['t0'], o['t1'], o['text'], o['x0'], o['x1'], o['y0'], o['y1'], o['over'])
    if not pts:
        warn += '\n  WARN  no points.json — every narrated sentence needs a plain on-screen point (`motion points init`)'
    return 'built %s (remotion) dur %s%s%s' % (os.path.basename(scene_dir), clock['dur'], '' if clock['has_audio'] else ('  (silent film, paced by the script)' if clock.get('silent') else '  (estimated timing — no narration yet)'), warn)


def stills(scene_dir, times, out_dir):
    bundle, props, _ = _scene(scene_dir)
    node(['stills', bundle, props, out_dir] + ['%.3f' % t for t in times])
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith('at_'))


def _video(bundle, props, out, jobs):
    """render, then remux (stream copy) to the mp4 timescale every other part of the film has (12288 at 24 fps):
    the chapters, intro and end card are joined with a stream-copy concat, which breaks on mixed timescales"""
    tmp = out + '.remotion.mp4'
    node(['render', bundle, props, tmp, jobs])
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-map', '0:v', '-c', 'copy', '-video_track_timescale', '12288', '-movflags', '+faststart', out], capture_output=True, text=True)
    os.remove(tmp)
    if r.returncode:
        raise SystemExit('ffmpeg remux failed:\n' + r.stderr[-800:])
    return out


def render(scene_dir, out, jobs=2):
    bundle, props, _ = _scene(scene_dir)
    return _video(bundle, props, out, jobs)


def use(name, opts, length, out=None, still_at=None, stills_at=None, w=1600, h=900, px=None, brand=None, t1=None, t0=0.0, fps=24):
    """one library component rendered on its own: a video (out), one still (still_at -> out .png) or several stills (stills_at -> list)"""
    payload = dict(card=None, points=None, shots=[], dur=float(length), lead=0.0, speechEnd=float(length), narration='', title=name, sentences=[], audioOffset=0, hasAudio=False,
                   w=w, h=h, px=px, fps=fps, use=dict(name=name, t0=t0, t1=t1, opts=opts or {}))
    th = _brand.theme(brand)
    payload['theme'] = dict(palette=th['palette'], fonts=th['fonts'], texture=th['texture'], points=th['points'])
    tag = hashlib.sha1(json.dumps([name, sorted((brand or {}).get('dir', '').split()), w, h]).encode()).hexdigest()[:12]
    work = os.path.join(DATA, 'use-cache', tag)
    bundle, props = _prepare(work, payload, '', [os.path.join(brand['dir'], 'images')] if brand else [], brand, '@motion/use-scene')
    if still_at is not None or stills_at:
        sd = os.path.join(work, 'stills')
        shutil.rmtree(sd, ignore_errors=True)
        times = [still_at] if still_at is not None else stills_at
        node(['stills', bundle, props, sd] + ['%.3f' % t for t in times])
        files = sorted(os.path.join(sd, f) for f in os.listdir(sd) if f.startswith('at_'))
        if still_at is not None:
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            shutil.copy(files[0], out)
            return out
        return files
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    return _video(bundle, props, out, 4)


def preview(scene_dir, port=3000):
    """open the scene in Remotion Studio (scrub, play with the narration timing); blocks until stopped with Ctrl-C"""
    _scene(scene_dir)
    work = os.path.join(scene_dir, '.remotion')
    open(os.path.join(work, 'remotion.config.ts'), 'w').write(
        "import { Config } from '@remotion/cli/config';\nimport path from 'path';\n"
        "const NM = %s, LIB = %s, CMP = %s;\n"
        "Config.setPublicDir('public');\n"
        "Config.overrideWebpackConfig((c) => ({ ...c, resolve: { ...c.resolve, modules: [NM, 'node_modules'], alias: { ...(c.resolve?.alias || {}), '@motion': LIB, '@motion-components': CMP, react: path.join(NM, 'react'), 'react-dom': path.join(NM, 'react-dom'), remotion: path.join(NM, 'remotion') } }, resolveLoader: { ...(c.resolveLoader || {}), modules: [NM, 'node_modules'] } }));\n"
        % (json.dumps(os.path.join(APP, 'node_modules')), json.dumps(os.path.join(ENGINE, 'lib')), json.dumps(os.path.join(ENGINE, 'components'))))
    open(os.path.join(work, 'tsconfig.json'), 'w').write('{ "compilerOptions": { "target": "ES2022", "module": "ESNext", "moduleResolution": "Bundler", "jsx": "react-jsx", "strict": false, "skipLibCheck": true, "noEmit": true } }\n')
    open(os.path.join(work, 'package.json'), 'w').write('{ "name": "motion-scene-preview", "private": true }\n')
    link = os.path.join(work, 'node_modules')                 # the config file resolves @remotion/cli from beside it
    if not os.path.islink(link):
        os.symlink(os.path.join(APP, 'node_modules'), link)
    print('Remotion Studio for %s: http://localhost:%d  (Ctrl-C to stop)' % (os.path.basename(scene_dir), port), flush=True)
    subprocess.run([os.path.join(APP, 'node_modules', '.bin', 'remotion'), 'studio', 'entry.tsx', '--props=props.json', '--port=%d' % port, '--no-open'], cwd=work)
