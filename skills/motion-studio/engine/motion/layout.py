"""Where a film's files live. The root is always the project's `films/` folder:

  films/<name>/<plugin>/                  everything one plugin makes for the film (motion-studio: script, scenes, narration, lang/, social/ …)
  films/<name>/final/<name>.mp4           the finished video (intro + film + end card)
  films/<name>/final/<name>.mp3           its narration, delayed to match   (+ <name>.<lang>.mp3 for every dubbed language)
  films/<name>/final/<name>-with-audio.mp4   the same video with the narration mixed in — always made, one per language (<name>-with-audio.<lang>.mp4)

Nothing is ever overwritten:
  - a new film whose <plugin> folder already exists gets the next free name: <name>-v2, <name>-v3 … (its own folder tree, its own finals)
  - a final file is copied in only when it differs from the newest one there; it then gets the next free version
    (<name>.mp4 -> <name>-v2.mp4 -> <name>-v3.mp4); an identical file adds nothing.
The films root is found from the script/film folder upwards (a `films/` folder), or named by MOTION_FILMS_DIR; if there is none it is an
error — films are never put anywhere else.
"""
import filecmp
import glob
import os
import re
import shutil

PLUGIN = 'motion-studio'
_VER = re.compile(r'^(.*?)-v(\d+)$')


def films_root(*starts):
    env = os.getenv('MOTION_FILMS_DIR')
    if env:
        p = os.path.abspath(os.path.expanduser(env))
        if not os.path.isdir(p):
            raise SystemExit('MOTION_FILMS_DIR is not a folder: ' + p)
        return p
    for s in [x for x in starts if x] + [os.getcwd()]:
        p = os.path.abspath(s)
        if os.path.isfile(p):
            p = os.path.dirname(p)
        while True:
            if os.path.basename(p) == 'films' and os.path.isdir(p):
                return p
            if os.path.isdir(os.path.join(p, 'films')):
                return os.path.join(p, 'films')
            if os.path.dirname(p) == p:
                break
            p = os.path.dirname(p)
    raise SystemExit('no films/ folder found above %s — films always live under films/<name>/<plugin>/. Run inside the project, or set MOTION_FILMS_DIR to the films folder.' % ', '.join(os.path.abspath(s) for s in [x for x in starts if x] + [os.getcwd()]))


def clean(slug):
    s = re.sub(r'[^a-z0-9]+', '-', str(slug).lower()).strip('-')
    if not s:
        raise SystemExit('empty film name')
    return s


def base(name):
    """foo-v3 -> foo"""
    m = _VER.match(name)
    return m.group(1) if m else name


def claim(slug, plugin=PLUGIN, root=None):
    """create films/<name>/<plugin>/ for the first name (slug, slug-v2, slug-v3 …) whose <plugin> folder does not exist yet; returns (name, folder)"""
    root = root or films_root()
    slug, n = clean(slug), 1
    while True:
        name = slug if n == 1 else '%s-v%d' % (slug, n)
        d = os.path.join(root, name, plugin)
        try:
            os.makedirs(d)
            return name, d
        except FileExistsError:
            n += 1


def _saved_root(d):
    """the films root a film was made under (film.json "films_root", written by `motion init`), so later commands need no MOTION_FILMS_DIR"""
    try:
        import json
        r = json.load(open(os.path.join(d, 'film.json'), encoding='utf-8')).get('films_root')
    except (OSError, ValueError):
        return None
    return r if r and os.path.isdir(r) else None


def in_plugin_folder(path, root=None):
    """(name, folder) when `path` (a file or folder) lies directly in films/<name>/motion-studio/, else None"""
    p = os.path.abspath(path)
    d = p if os.path.isdir(p) else os.path.dirname(p)
    if os.path.basename(d) != PLUGIN:
        return None
    try:
        r = root or _saved_root(d) or films_root(d)
    except SystemExit:
        return None
    return (os.path.basename(os.path.dirname(d)), d) if os.path.dirname(os.path.dirname(d)) == r else None


def name_of(film):
    """the film's name: films/<name>/motion-studio -> <name>; an older folder -> film.json "slug", else a slug of its title"""
    here = in_plugin_folder(film.root)
    if here:
        return here[0]
    from .parse import slugify
    return film.cfg.get('slug') or slugify(film.cfg.get('title') or os.path.basename(film.root))


WITH_AUDIO = 'film-with-audio%s.mp4'            # working name of the combined video (+ '.<lang>' for a dub) in the film folder


def final_dir(film):
    here = in_plugin_folder(film.root)
    return os.path.join(os.path.dirname(film.root), 'final') if here else os.path.join(film.root, 'final')


def _fname(name, lang, ext, v):
    return '%s%s%s%s' % (name, '' if v == 1 else '-v%d' % v, '.' + lang if lang else '', ext)


def _latest(d, name, lang, ext):
    v, last = 1, None
    while os.path.exists(os.path.join(d, _fname(name, lang, ext, v))):
        last = os.path.join(d, _fname(name, lang, ext, v))
        v += 1
    return last, v


def deliverables(film):
    """(working file, language or None, extension) of every finished file the film has"""
    out, R = [], film.root
    for full, plain, ext in [('film-full.mp4', 'film.mp4', '.mp4'), ('narration-full.mp3', 'narration.mp3', '.mp3')]:
        src = next((os.path.join(R, f) for f in (full, plain) if os.path.exists(os.path.join(R, f))), None)       # the version with the intro; the plain cut only when the film has none
        if src:
            out.append((src, None, ext))
    if os.path.exists(os.path.join(R, WITH_AUDIO % '')):                                      # the one watchable file: video + narration mixed (made by `motion assemble`)
        out.append((os.path.join(R, WITH_AUDIO % ''), None, '.mp4', '-with-audio'))
    langs = sorted({os.path.basename(p).split('.')[1] for p in glob.glob(os.path.join(R, 'narration-full.*.mp3')) + glob.glob(os.path.join(R, 'narration.*.mp3')) if os.path.basename(p).count('.') == 2 and not os.path.basename(p).endswith('.json')})
    for lang in langs:
        src = next((os.path.join(R, f) for f in ('narration-full.%s.mp3' % lang, 'narration.%s.mp3' % lang) if os.path.exists(os.path.join(R, f))), None)
        if src:
            out.append((src, lang, '.mp3'))
        if os.path.exists(os.path.join(R, WITH_AUDIO % ('.' + lang))):
            out.append((os.path.join(R, WITH_AUDIO % ('.' + lang)), lang, '.mp4', '-with-audio'))
    return out


def problems(film):
    """what is not yet in final/: a missing file, or a working file that differs from the newest final"""
    d, name, why = final_dir(film), name_of(film), []
    for src, lang, ext, *tag in deliverables(film):
        base = name + (tag[0] if tag else '')
        last, _ = _latest(d, base, lang, ext)
        if not last:
            why.append('%s is not in final/ yet' % _fname(base, lang, ext, 1))
        elif not filecmp.cmp(src, last, shallow=False):
            why.append('final/%s differs from %s' % (os.path.basename(last), os.path.basename(src)))
    return why


def publish(film):
    """copy the finished files into final/ without ever overwriting: [(path, 'new'|'unchanged')]"""
    d, name, done = final_dir(film), name_of(film), []
    os.makedirs(d, exist_ok=True)
    for src, lang, ext, *tag in deliverables(film):
        base = name + (tag[0] if tag else '')
        last, v = _latest(d, base, lang, ext)
        if last and filecmp.cmp(src, last, shallow=False):
            done.append((last, 'unchanged'))
            continue
        dst = os.path.join(d, _fname(base, lang, ext, v))
        shutil.copyfile(src, dst)
        done.append((dst, 'new'))
    return done
