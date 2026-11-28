"""Film project: one folder per script holding film.json, scenes.json and one folder per scene."""
import hashlib
import json
import os
import shutil

from .parse import parse, validate, sources, slugify as parse_slug

DATA = os.path.join(os.getenv('HERMES_HOME') or os.path.expanduser('~/.hermes'), 'motion-studio')   # engine + voice choice live outside the skill folder
GLOBAL_VOICE = os.path.join(DATA, 'voice.json')
# the timing contract (seconds): every chapter = a short silence (`pre_s`), then its FIRST sentence spoken over the chapter card (the card shows exactly that
# sentence: the chapter's question or statement), the card held `hold_s` more, then the animation answers it while sentences 2..n are spoken with `gap_s`
# between, then a closing pause (silent). The narration is built from these numbers and the chapter videos are rendered to the same lengths, so they cannot drift
TIMING = dict(pre_s=0.4, first_pre_s=0.8, hold_s=0.5, gap_s=0.3, tail_s=2.0, last_tail_s=3.0)
DEFAULTS = dict(voice=None, preset='tuned-spoken', fps=24, timing=TIMING)


def load_json(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def save_json(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    json.dump(obj, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    open(p, 'a').write('\n')


def global_voice():
    return load_json(GLOBAL_VOICE, {})


def sha(*parts):
    return hashlib.sha256('\x1f'.join(str(x) for x in parts).encode()).hexdigest()[:16]


def beats_md(s):
    out = ['# Scene %d — %s' % (s['n'], s['title']), '', 'Target slot in the script: %ss. Real length = narration audio (145 wpm until recorded).' % s['md_dur'], '',
           '## Narration (verbatim, drives timing)', '', s['narration'], '', '## Beats (approved storyboard, in order)', '']
    for b in s['beats']:
        out.append('%d. trigger: "%s"\n   %s' % (b['n'], b['trigger'], b['desc']))
    if s['note']:
        out += ['', 'Frame note: ' + s['note']]
    for k, v in s['extras'].items():
        out.append('%s: %s' % (k.capitalize(), v))
    if s['extra_md']:
        out += ['', 'Extra material in the script:', s['extra_md']]
    return '\n'.join(out) + '\n'


class Film:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.cfg_path = os.path.join(self.root, 'film.json')
        self.cfg = load_json(self.cfg_path)
        if self.cfg is None:
            raise SystemExit('not a motion-studio folder (no film.json): %s — run `motion init <script.md>` first' % self.root)

    @staticmethod
    def init(script, slug=None, brand=None, silent=False):
        """A film is always created in a NEW folder films/<name>/motion-studio/ (name, name-v2, name-v3 … — nothing existing is reused or overwritten).
        A script already sitting in a fresh films/<name>/motion-studio/ (made by `motion new`) is used in place; a script anywhere else is copied there as script.md;
        a script inside an already-initialised folder starts the next version and carries that folder's voice/timing/brand settings over."""
        from . import layout
        script = os.path.abspath(script)
        film = parse(open(script, encoding='utf-8').read())
        errs = validate(film)
        if errs:
            raise SystemExit('script problems:\n  - ' + '\n  - '.join(errs))
        froot = layout.films_root(os.path.dirname(script))
        here = layout.in_plugin_folder(script, froot)
        old = load_json(os.path.join(here[1], 'film.json'), {}) if here else {}
        claimed = not (here and not old)
        if here and slug and slug != layout.base(here[0]):             # the film is named after the script's slug, never after another --slug
            raise SystemExit('--slug %r differs from the script\'s own slug %r (its folder films/%s/): the film and every finished file are always named after the script\'s slug — drop --slug (or move the script to a folder with the slug you want)' % (slug, layout.base(here[0]), layout.base(here[0])))
        if not claimed:
            name, root, script_in = here[0], here[1], script
        else:
            name, root = layout.claim(layout.base(here[0]) if here and not slug else (slug or parse_slug(film['title'])), layout.PLUGIN, froot)
            script_in = os.path.join(root, 'script.md')
        try:
            if claimed:
                shutil.copyfile(script, script_in)
            if here and old and claimed:                  # the next version keeps the voiced takes: the cache is keyed by text, voice and preset, so unchanged chapters are never paid for twice
                prev = os.path.join(here[1], '.narration-cache')
                if os.path.isdir(prev) and not os.path.exists(os.path.join(root, '.narration-cache')):
                    shutil.copytree(prev, os.path.join(root, '.narration-cache'))
            return Film._write(root, name, script_in, film, old, brand, silent)
        except BaseException:
            if claimed:                                   # a failed init leaves nothing behind (never a half-made folder that would force the next one to -vN)
                shutil.rmtree(root, ignore_errors=True)
                try:
                    os.rmdir(os.path.dirname(root))
                except OSError:
                    pass
            raise

    @staticmethod
    def _write(root, name, script_in, film, old, brand=None, silent=False):
        gv = {} if silent or old.get('silent') else global_voice()          # a silent film never picks up the saved narrator
        cfg = dict(DEFAULTS)
        cfg.update({k: v for k, v in gv.items() if v})
        cfg.update({k: v for k, v in old.items() if v is not None and k not in ('title', 'script', 'slug')})
        cfg.update(title=film['title'], script=script_in, slug=name)
        if silent:
            cfg.update(silent=True, voice=None)         # decided once: no narration, no voice; `motion verify` then expects none
        cfg['films_root'] = os.path.dirname(os.path.dirname(os.path.abspath(root)))   # where films/<name>/ lives (MOTION_FILMS_DIR at init), kept for every later command
        if brand:
            cfg['brand'] = brand                         # the brand folder (films/brand/<name>/) this film's intro, end card, theme and words come from
        save_json(os.path.join(root, 'film.json'), cfg)
        first = min(s['n'] for s in film['scenes'])
        tm = dict(TIMING, **(cfg.get('timing') or {}))
        for s in film['scenes']:
            d = os.path.join(root, s['slug'])
            os.makedirs(d, exist_ok=True)
            spec = dict(n=s['n'], slug=s['slug'], title='%d · %s' % (s['n'], s['title']), narration=s['narration'], md_dur=s['md_dur'],
                        lead=tm['first_pre_s'] if s['n'] == first else tm['pre_s'], tail=tm['last_tail_s'] if s['n'] == film['scenes'][-1]['n'] else tm['tail_s'], card=s['card'])
            save_json(os.path.join(d, 'spec.json'), spec)
            open(os.path.join(d, 'beats.md'), 'w', encoding='utf-8').write(beats_md(s))
        save_json(os.path.join(root, 'sources.json'), dict(title=film['title'], groups=sources(open(script_in, encoding='utf-8').read())))
        save_json(os.path.join(root, 'scenes.json'), dict(title=film['title'], scenes=[dict(n=s['n'], slug=s['slug'], title=s['title'], md_dur=s['md_dur'], beats=len(s['beats'])) for s in film['scenes']]))
        return Film(root)

    def scenes(self):
        return sorted(d for d in os.listdir(self.root) if os.path.exists(os.path.join(self.root, d, 'spec.json')))

    def pick(self, sel):
        """sel: None/'all' -> every scene; '3' or '03' or a slug -> that scene; '3,5' -> several"""
        allsc = self.scenes()
        if not sel or sel == 'all':
            return allsc
        out = []
        for t in str(sel).split(','):
            t = t.strip()
            pre = '%02d-' % int(t) if t.isdigit() else None
            m = [d for d in allsc if d == t or (pre and d.startswith(pre))]
            if not m:
                raise SystemExit('no such scene: %s (have: %s)' % (t, ', '.join(allsc)))
            out += m
        return out

    def path(self, scene, *p):
        return os.path.join(self.root, scene, *p)

    def spec(self, scene):
        return load_json(self.path(scene, 'spec.json'))

    def status(self):
        nj = load_json(os.path.join(self.root, 'narration.json'), {}) or {}
        rows = []
        for sc in self.scenes():
            t = load_json(self.path(sc, 'timing.json'), {})
            rows.append(dict(scene=sc, scene_py=os.path.exists(self.path(sc, 'scene.tsx')),
                             html=os.path.exists(self.path(sc, '.remotion', 'bundle')), narrated=sc in nj.get('scenes', {}), dur=t.get('dur'), mp4=os.path.exists(self.path(sc, 'scene.mp4'))))
        return rows
