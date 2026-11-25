"""Brand content for films: a channel's intro, words, images and visual theme live in ONE brand folder (in this project: films/brand/<name>/), not in the plugin.

Every brand folder has exactly the same structure (schema 1), so skills and the CLI can rely on it:

  films/brand/<name>/
    brand.json         the words, the intro's seconds, the theme and the names of the files below   (required)
    style.md           the channel's visual style in words: what scene authors draw and thumbnails copy   (required)
    description.txt    the channel's keywords / description (the social skill reads it)   (required)
    intro.mp4          the finished opening (sting + notice) with an audio track, silence is fine   (required, this exact name)
    images/logo.(png|jpg)  images/banner.(png|jpg)  images/watermark.(png|jpg)   (required)
    fonts/*.woff2      only when theme.fonts names a font that is not bundled with the plugin   (optional)
    sources/           anything the intro or the images were made from (never read by the plugin)   (optional)

brand.json:
  schema 1 · studio, handle, by                 the words on the sting and the end card
  intro "intro.mp4", sting_s, notice_s          the finished intro and how its seconds split
  intro_style "banner"                          the sting `motion intro build` draws for this brand: the brand banner revealed, then the watermark stamped
  end_logo true                                 optional: the end card closes on FOLLOW FOR MORE + the handle + the plain brand logo (no frame, no banner, no people); wins over end_banner
  end_banner true                               optional: the end card shows the brand banner as a framed print (instead of the heart)
  sting_audio                                   optional file under the brand folder laid under the sting when it is rebuilt (default: silence)
  notice {pill, lines, note}                    the words of the 2 s notice card
  images {logo, banner, watermark}              paths relative to the brand folder (fixed: images/<key>.<ext>)
  theme {palette, fonts, texture}               palette: paper ink red green gold muted (+ blue leaf sky) hex colours; fonts: {display:{family,file}, body:{family,file,bold_file}} (files relative to the brand folder);
                                                texture: "" (flat), "parchment" (paper grain + vignette) or "sketch" (hand-wobbled ink + a graphite pencil echo + faint grain); points: false hides the bottom text banner (less text on screen)

The plugin never hard-codes a machine path. For a film it looks for the brand root in this order:
  1. the MOTION_BRAND_DIR environment variable (the folder that holds the brand folders, e.g. .../films/brand)
  2. film.json "brand_dir" (absolute, or relative to the film folder)
  3. `brand/` or `films/brand/` in the film folder's parents (so any film made inside the project finds it)
and inside it the brand folder named by film.json "brand" (set by `motion init --brand NAME`). A film that names no brand has no intro: name one, or set "intro": false in film.json.
A brand folder that breaks the structure is an error naming every problem: it is never silently repaired or replaced.
No brand root found at all -> None (the caller says so and uses the intro bundled in the plugin).
"""
import json
import os

DEFAULT_NAME = None   # a film names its brand folder (`motion init --brand NAME`); there is no built-in brand
SCHEMA = 1
INTRO_FILE = 'intro.mp4'
IMAGE_KEYS = ('logo', 'banner', 'watermark')
REQUIRED_FILES = ('brand.json', 'style.md', 'description.txt', INTRO_FILE)
PALETTE_KEYS = ('paper', 'ink', 'red', 'green', 'gold', 'muted', 'blue', 'leaf', 'sky')
DEFAULTS = dict(studio='', handle='', by='A FILM BY', intro=INTRO_FILE, intro_style='banner', sting_s=5.0, notice_s=2.0, notice={}, images={}, theme={})


def _roots(film_root, cfg):
    if os.getenv('MOTION_BRAND_DIR'):
        yield os.path.abspath(os.path.expanduser(os.getenv('MOTION_BRAND_DIR')))
    if cfg.get('brand_dir'):
        yield os.path.abspath(os.path.join(film_root, os.path.expanduser(cfg['brand_dir'])))
    p = os.path.abspath(film_root)
    while True:
        for rel in ('brand', os.path.join('films', 'brand')):
            yield os.path.join(p, rel)
        if os.path.dirname(p) == p:
            return
        p = os.path.dirname(p)


def root_of(film_root, cfg=None):
    """the folder that holds the brand folders for a film (None if there is none)"""
    cfg = cfg or {}
    if os.path.isfile(film_root):
        film_root = os.path.dirname(os.path.abspath(film_root))
    return next((r for r in _roots(film_root, cfg) if os.path.isdir(r)), None)


def list_brands(film_root, cfg=None):
    """[(name, studio, handle)] of every brand folder (a folder holding a brand.json) in the brand root, so a film can ask which one to use"""
    root = root_of(film_root, cfg)
    rows = []
    for n in sorted(os.listdir(root)) if root else []:
        mj = os.path.join(root, n, 'brand.json')
        if os.path.exists(mj):
            m = json.load(open(mj, encoding='utf-8'))
            rows.append((n, m.get('studio', n), m.get('handle', '')))
    return rows


def _image_path(d, rel):
    return os.path.normpath(os.path.join(d, rel))


def problems(d, meta, need_intro=True):
    """every way a brand folder breaks the schema, as plain sentences (empty list = it fits)"""
    out = []
    for f in REQUIRED_FILES:
        if f == INTRO_FILE and not need_intro:
            continue
        if not os.path.exists(os.path.join(d, f)):
            out.append('missing %s' % f)
    if meta.get('schema') != SCHEMA:
        out.append('brand.json "schema" must be %d' % SCHEMA)
    if meta.get('intro', INTRO_FILE) != INTRO_FILE:
        out.append('brand.json "intro" must be "%s" (the fixed name)' % INTRO_FILE)
    for k in ('studio', 'handle', 'by'):
        if not meta.get(k):
            out.append('brand.json needs "%s"' % k)
    imgs = meta.get('images', {})
    for k in IMAGE_KEYS:
        rel = imgs.get(k)
        if not rel:
            out.append('brand.json "images" needs "%s" (images/%s.png or .jpg)' % (k, k))
        elif not rel.startswith('images/') or not os.path.exists(_image_path(d, rel)):
            out.append('image %s: %s is not an existing file under images/' % (k, rel))
    pal = meta.get('theme', {}).get('palette', {})
    for k, v in pal.items():
        if k not in PALETTE_KEYS or not (isinstance(v, str) and v.startswith('#') and len(v) in (4, 7)):
            out.append('theme.palette.%s must be one of %s as a #hex colour' % (k, ', '.join(PALETTE_KEYS)))
    for role, spec in meta.get('theme', {}).get('fonts', {}).items():
        for key in ('file', 'bold_file'):
            if spec.get(key) and not os.path.exists(os.path.join(d, spec[key])):
                out.append('theme.fonts.%s.%s: %s is missing' % (role, key, spec[key]))
    return out


def find(film_root, cfg=None, name=None, need_intro=True):
    """the brand for a film folder (or any folder/file near a film): dict(dir, name, intro, ...brand.json) or None when there is no brand root"""
    cfg = cfg or {}
    if os.path.isfile(film_root):
        film_root = os.path.dirname(os.path.abspath(film_root))
    name = name or cfg.get('brand', DEFAULT_NAME)
    if not name:
        return None
    for root in _roots(film_root, cfg):
        if not os.path.isdir(root):
            continue
        d = os.path.join(root, name)
        if not os.path.isdir(d):
            if os.getenv('MOTION_BRAND_DIR') or cfg.get('brand_dir'):
                raise SystemExit('brand root %s has no brand folder %r' % (root, name))
            continue
        meta = dict(DEFAULTS)
        mj = os.path.join(d, 'brand.json')
        if os.path.exists(mj):
            meta.update(json.load(open(mj, encoding='utf-8')))
        bad = problems(d, meta, need_intro)
        if bad:
            raise SystemExit('brand %s (%s) does not fit the brand folder structure:\n  - %s\n(see the structure at the top of motion/brand.py or films/brand/README.md)' % (name, d, '\n  - '.join(bad)))
        meta.update(dir=d, name=name, intro=os.path.join(d, INTRO_FILE), json=mj)
        return meta
    return None


def image(brand, key):
    """absolute path of a named brand image (brand.json "images"), or an error naming the available keys"""
    imgs = brand.get('images', {})
    if key not in imgs:
        raise SystemExit('brand %s has no image %r (has: %s)' % (brand['name'], key, ', '.join(imgs) or 'none'))
    p = _image_path(brand['dir'], imgs[key])
    if not os.path.exists(p):
        raise SystemExit('brand image %r is missing: %s' % (key, p))
    return p


def data_uri(brand, key):
    """a brand image as a data: URI, so a scene can draw it without any file path"""
    import base64
    p = image(brand, key)
    mime = 'image/png' if p.lower().endswith('.png') else 'image/jpeg'
    return 'data:%s;base64,%s' % (mime, base64.b64encode(open(p, 'rb').read()).decode())


def theme(brand):
    """what the Remotion stage needs to draw in this brand's look: palette overrides, font families, the texture (font files: rbuild copies them) ({} when the brand has no theme)"""
    t = (brand or {}).get('theme') or {}
    fonts, css = {}, ''
    for role, spec in (t.get('fonts') or {}).items():
        fonts[role] = spec['family']
        for key, weight in (('file', 400), ('bold_file', 700)):
            if spec.get(key):
                css += "@font-face{font-family:'%s';src:url('file://%s') format('woff2');font-weight:%d;font-display:block}\n" % (spec['family'], os.path.join(brand['dir'], spec[key]), weight)
    return dict(palette=t.get('palette') or {}, fonts=fonts, texture=t.get('texture') or '', points=t.get('points', True), css=css)


def describe(brand):
    if not brand:
        return 'no brand folder found (set MOTION_BRAND_DIR, film.json "brand_dir", or keep films/brand/ above the film) — a film then needs "intro": false in film.json'
    rows = ['brand   %s   (structure OK, schema %d)' % (brand['name'], SCHEMA), 'folder  %s' % brand['dir'], 'intro   %s' % brand['intro'], 'words   %s · %s · %s' % (brand['by'], brand['studio'], brand['handle']),
            'style   %s' % os.path.join(brand['dir'], 'style.md'), 'channel %s' % os.path.join(brand['dir'], 'description.txt')]
    for k in brand.get('images', {}):
        rows.append('image   %-9s %s' % (k, image(brand, k)))
    t = theme(brand)
    rows.append('theme   texture=%s  fonts=%s  palette=%s' % (t['texture'] or 'flat', ', '.join('%s:%s' % kv for kv in t['fonts'].items()) or 'bundled (Anton/Archivo)', ' '.join('%s=%s' % kv for kv in t['palette'].items()) or 'house default'))
    return '\n'.join(rows)
