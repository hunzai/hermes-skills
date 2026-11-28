"""motion — question -> script -> narrated motion-graphic film (+ social package, other languages). Commands in pipeline order:

  motion check <script.md>                  lint a script: format errors; story, coverage and sources warnings
  motion init <script.md> [--brand NAME] [--silent]   (--silent: a film with no narration at all — paced by the script's words at timing.wpm; narrate/voice/translate then refuse) parse it (the brand folder under films/brand it uses is saved in film.json): film.json, sources.json, one folder per chapter (spec.json + beats.md)
  motion status [DIR]                       per-chapter progress table
  motion voice list [--grep X] | sample [--dir DIR] --voices A,B [--presets P] | use <voice-id> [--preset P] [--lang L]
  motion points init|check [DIR] [--scene N] [--force]   for every narrated sentence: the on-screen point + what is shown (before scene.tsx)
  motion narrate [DIR] [--dry] [--force] [--voice ID] [--preset P]   ONE narration for the whole film -> narration.mp3 + narration.json
  motion narrate [DIR] --lang L [--dry] [--preset P] [--max-tempo X] [--numbers words|digits]   a translated narration on the same timeline -> narration.L.mp3
  motion build   [DIR] [--scene N|all]      scene.tsx -> Remotion bundle (.remotion/) + timing.json; renders every 0.5 s: errors and frozen stretches
  motion probe   [DIR] --scene N [--at 3,9.5,20 | --range a,b,n]   contact sheet of frame-exact stills
  motion preview [DIR] --scene N [--port 3000]   open the scene in Remotion Studio to scrub and play it (Ctrl-C stops)
  motion render  [DIR] [--scene N|all] [--fps 24] [--jobs 3]   silent, frame-exact chapter videos
  motion assemble [DIR]                     film.mp4 (silent chapters) + film-full.mp4 (the brand's sting + education/entertainment notice + film + end card) + narration-full*.mp3
  motion verify  [DIR] [--lang L] [--fix]   (--fix: first put the brand intro in front of a film with an old/missing one) timing, points, density, silent film, audible narration, the full versions; or a translation
  motion translate init|review|check|preview|approve LANG [DIR]   translation workflow: what must not change, the independent-review packet, the check, the text shown to the user, the user's approval (no voice before it)
  motion social prep|frame|image|captions|lint [DIR]   social package: facts/chapters/clips; film frames; images from spec.json; .srt captions per language; grounding + YouTube-text lint
  motion brand [DIR] [--list] [--name N] [--image KEY]   the brand folder films use (films/brand/<name>/, one fixed structure): intro, words, images, theme; --list shows every brand; --image prints one image's path
  motion intro show [--sheet S.png] | build [--brand NAME] | use FILE | stitch MOVIE --out FILE   the ready-made intro: look at it, rebuild it (a brand's own with --brand), put it in front of any movie
  motion intro still|video|sting|notice --out FILE [--audio MP3|--no-audio] [--no-notice]   the sting (sting = sting + the 2 s notice), or the notice card on its own
  motion intro outro --dir FILM [--out FILE] [--sheet S.png]   the end card on its own (sources, then thank you)
  motion components [list] | test [NAME] [--out DIR]   the animation library; test renders each demo with Remotion and writes a frame sheet
"""
import argparse
import os
import sys

from . import narrate, render as R, tts
from .film import Film


def _refuse_silent(d):
    """a silent film (film.json "silent": true, set by `motion init --silent`) has no voice: say so instead of voicing it"""
    from .film import load_json
    cfg = load_json(os.path.join(d or os.getcwd(), 'film.json'), {}) or {}
    if cfg.get('silent'):
        sys.exit('this film is silent (film.json "silent": true): it has no narration, voice or translation. '
                 'To voice it, start a new film from the script with `motion init <script.md>` (without --silent).')


def film_of(a):
    return Film(a.dir or os.getcwd())


def main(argv=None):
    ap = argparse.ArgumentParser(prog='motion', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = lambda p: p.add_argument('dir', nargs='?', help='film folder (default: cwd)')
    s = lambda p: p.add_argument('--scene', default='all')
    p = sub.add_parser('check'); p.add_argument('script')
    p = sub.add_parser('init'); p.add_argument('script'); p.add_argument('--slug', help='film name (default: from the script title, or the folder the script is in)'); p.add_argument('--out', help=argparse.SUPPRESS); p.add_argument('--brand', help='brand folder name under films/brand (every film names its brand; `motion brand --list` shows them)'); p.add_argument('--silent', action='store_true', help='a film with no narration: no voice, no ElevenLabs; the script sets the pace')
    p = sub.add_parser('new'); p.add_argument('slug'); p.add_argument('--plugin', default='motion-studio', help='plugin whose output folder to create (default motion-studio)')
    p = sub.add_parser('status'); d(p)
    p = sub.add_parser('voice'); p.add_argument('action', choices=['list', 'sample', 'use']); p.add_argument('arg', nargs='?')
    p.add_argument('--dir'); p.add_argument('--scene', default='1'); p.add_argument('--voices'); p.add_argument('--presets', default='tuned-spoken')
    p.add_argument('--preset', choices=list(tts.PRESETS)); p.add_argument('--lang'); p.add_argument('--grep', default=''); p.add_argument('--chars', type=int, default=420); p.add_argument('--text', help='with --lang: voice this translated sentence as `narrate --lang` would')
    p = sub.add_parser('narrate'); d(p); p.add_argument('--voice'); p.add_argument('--preset', choices=list(tts.PRESETS)); p.add_argument('--force', action='store_true'); p.add_argument('--dry', action='store_true'); p.add_argument('--lang'); p.add_argument('--numbers', choices=['words', 'digits']); p.add_argument('--max-tempo', type=float, default=None)
    p = sub.add_parser('build'); d(p); s(p)
    p = sub.add_parser('preview'); d(p); p.add_argument('--scene', required=True); p.add_argument('--port', type=int, default=3000)
    p = sub.add_parser('probe'); d(p); p.add_argument('--scene', required=True); p.add_argument('--at', default=''); p.add_argument('--range', default='', help='a,b,n — n frames evenly from a to b seconds (to check a motion)')
    p = sub.add_parser('render'); d(p); s(p); p.add_argument('--fps', type=int); p.add_argument('--jobs', type=int, default=3)
    p = sub.add_parser('translate'); p.add_argument('action', choices=['init', 'review', 'check', 'preview', 'approve']); p.add_argument('lang'); d(p)
    p = sub.add_parser('assemble'); d(p)
    p = sub.add_parser('brand'); d(p); p.add_argument('--image', help='print only the path of this brand image (logo, banner, watermark)'); p.add_argument('--list', action='store_true', help='list the brand folders films can use'); p.add_argument('--name', help='check/show this brand folder instead of the film\'s')
    p = sub.add_parser('intro'); p.add_argument('action', choices=['still', 'video', 'sting', 'notice', 'show', 'build', 'use', 'stitch', 'outro']); p.add_argument('movie', nargs='?'); p.add_argument('--style', default='seal'); p.add_argument('--out'); p.add_argument('--at', type=float); p.add_argument('--sheet'); p.add_argument('--audio'); p.add_argument('--no-audio', action='store_true'); p.add_argument('--no-notice', action='store_true'); p.add_argument('--dir'); p.add_argument('--brand', help='with build: draw this brand folder\'s own intro.mp4')
    p = sub.add_parser('points'); p.add_argument('action', choices=['init', 'check']); d(p); s(p); p.add_argument('--force', action='store_true')
    p = sub.add_parser('verify'); d(p); p.add_argument('--lang'); p.add_argument('--fix', action='store_true', help='first repair an old/missing intro from the brand folder (motion assemble), then verify')
    p = sub.add_parser('social'); p.add_argument('action', choices=['prep', 'frame', 'image', 'captions', 'lint']); d(p); p.add_argument('--scene'); p.add_argument('--at'); p.add_argument('--name', default='frame')
    p = sub.add_parser('components'); p.add_argument('action', nargs='?', default='list', choices=['list', 'test']); p.add_argument('name', nargs='?'); p.add_argument('--out', default='component-tests')
    a = ap.parse_args(argv)
    if a.cmd in ('voice', 'narrate', 'translate') or (a.cmd == 'social' and a.action == 'captions'):
        _refuse_silent(getattr(a, 'dir', None))

    if a.cmd == 'check':
        from .lint import check
        r = check(open(a.script, encoding='utf-8').read())
        print('%s — %d scenes, about %s min read aloud' % (r['title'], len(r['scenes']), r['minutes']))
        for n, t, w, b, sec in r['scenes']:
            print('  %2d  %-44s %3d words  %d beats  ~%ds' % (n, t[:44], w, b, sec))
        for e in r['errors']:
            print('ERROR  ', e)
        for w in r['warnings']:
            print('warning', w)
        print('format OK' if not r['errors'] else 'format FAILED')
        sys.exit(1 if r['errors'] else 0)
    if a.cmd == 'new':
        from . import layout
        name, d = layout.claim(a.slug, a.plugin)
        print(d)
        print('film %s: %s output goes in this folder (films/%s/%s/); the finished files go to films/%s/final/%s.mp4 and .mp3' % (name, a.plugin, name, a.plugin, name, name), file=sys.stderr)
        return
    if a.cmd == 'init':
        if a.out:
            sys.exit('--out is gone: a film is always created in films/<name>/motion-studio/ (never overwritten; name-v2, name-v3 if it exists). Use --slug NAME to choose the name.')
        if a.brand:
            from . import brand as _b
            if not _b.find(os.path.dirname(os.path.abspath(a.script)), name=a.brand):
                sys.exit('no brand root found (films/brand/) — cannot use brand %r' % a.brand)
        f = Film.init(a.script, a.slug, a.brand, a.silent)
        print('film folder:', f.root)
        print('film name:  ', f.cfg['slug'], '  (finished files will be films/%s/final/%s.mp4 and .mp3)' % (f.cfg['slug'], f.cfg['slug']))
        for sc in f.scenes():
            print('  ', sc, '  (beats.md + spec.json)')
        print('brand:      ', f.cfg.get('brand') or 'none named — ask the user which brand folder (`motion brand --list`) and re-run with --brand NAME')
        if f.cfg.get('silent'):
            print('mode:        silent film — no narration, no voice, no ElevenLabs key needed; the script text only sets the pace (film.json timing.wpm, default 145)')
        elif not f.cfg.get('voice'):
            print('note: no narration voice yet — `motion voice sample` then `motion voice use <id>`')
        return
    if a.cmd == 'voice':
        if a.action == 'use':
            d_ = a.dir or os.getcwd()
            return narrate.cmd_use(a.arg, a.preset, a.lang, Film(d_) if (a.lang or os.path.exists(os.path.join(d_, 'film.json'))) else None)
        if a.action == 'list':
            return narrate.cmd_voices(a.dir or os.getcwd(), a.grep)
        f = Film(a.dir or os.getcwd())
        if a.text:
            if not a.lang:
                raise SystemExit('--text needs --lang (the translated sentence is voiced with that language\'s voice and number words)')
            from . import narrate_lang
            return narrate_lang.sample(f, a.lang, a.text, a.voices, a.preset)
        return narrate.cmd_sample(f, (a.voices or '').split(','), a.presets.split(','), a.chars)
    if a.cmd == 'components':
        from . import components
        if a.action == 'list':
            return components.show()
        sys.exit(0 if components.test([a.name] if a.name else None, a.out) else 1)
    if a.cmd == 'brand':
        from . import brand as _b
        from .film import load_json
        root = os.path.abspath(a.dir or os.getcwd())
        cfg_ = load_json(os.path.join(root, 'film.json'), {})
        if a.list:
            rows = _b.list_brands(root, cfg_)
            print('\n'.join('%-14s %s  %s' % r for r in rows) if rows else 'no brand folders found (films/brand/<name>/brand.json)')
            return
        bd = _b.find(root, cfg_, name=a.name)
        if a.image:
            if not bd:
                sys.exit('no brand folder found — ' + _b.describe(None))
            print(_b.image(bd, a.image))
        else:
            print(_b.describe(bd))
        return
    if a.cmd == 'intro':
        from . import intro
        if a.action == 'outro':
            print(intro.make_outro(os.path.abspath(a.dir or os.getcwd()), a.out or os.path.join(a.dir or os.getcwd(), 'outro.mp4'), a.sheet))
            return
        if a.action == 'show':
            print(intro.show(a.sheet))
            return
        if a.action == 'build':
            from . import brand as _b
            if a.brand:
                bd = _b.find(os.getcwd(), name=a.brand, need_intro=False)
                print('wrote', intro.build_brand_intro(bd))
                return
            bd = _b.find(os.getcwd())
            print('wrote', intro.make_intro(a.style, a.out, brand=bd) if a.out else intro.build_bundle(a.style, bd))
            return
        if a.action == 'use':
            if not a.movie:
                sys.exit('usage: motion intro use FILE.mp4')
            path, d, w, h = intro.use_file(a.movie, a.style)
            print('default %s intro is now %s (%.1f s, %dx%d) -> %s' % (a.style, os.path.basename(a.movie), d, w, h, path))
            return
        if a.action == 'stitch':
            if not (a.movie and a.out):
                sys.exit('usage: motion intro stitch MOVIE --out FILE')
            print('wrote', intro.stitch(a.movie, a.out, a.style))
            return
        if not a.out:
            sys.exit('--out FILE is required')
        print(intro.notice_video(a.out) if a.action == 'notice' else intro.make_intro(a.style, a.out, a.audio, not a.no_audio, not a.no_notice) if a.action == 'sting' else intro.video(a.style, a.out, sheet=a.sheet) if a.action == 'video' else intro.still(a.style, a.out, a.at))
        return
    f = film_of(a)
    if a.cmd == 'status':
        print('%-34s %-8s %-6s %-9s %-7s %s' % ('scene', 'authored', 'built', 'narrated', 'secs', 'mp4'))
        for r in f.status():
            print('%-34s %-8s %-6s %-9s %-7s %s' % (r['scene'], 'yes' if r['scene_py'] else '-', 'yes' if r['html'] else '-', 'yes' if r['narrated'] else '-', r['dur'] or '-', 'yes' if r['mp4'] else '-'))
    elif a.cmd == 'translate':
        from . import dub
        if a.action == 'init':
            d_, g = dub.init(f, a.lang)
            print('%s ready: write %s/translation.json (one translated sentence per English sentence, see source.json)\n  names kept verbatim: %d  (edit %s)' % (a.lang, d_, len(g['keep']), os.path.join(f.root, 'lang', 'glossary.json')))
        elif a.action == 'preview':
            p_, n_, c_ = dub.preview(f, a.lang)
            print('preview written: %s\n%d sentences, %d characters. NOTHING IS VOICED. Show this text to the user; the voice is made only after they approve (`motion translate approve %s`).' % (p_, n_, c_, a.lang))
        elif a.action == 'approve':
            r_ = dub.approve(f, a.lang)
            print('approved %s translation %s at %s — `motion narrate --lang %s` may now voice it' % (a.lang, r_['translation_id'], r_['approved_at'], a.lang))
        elif a.action == 'review':
            out = dub.review_packet(f, a.lang)
            ok, msg = dub.review_state(f, a.lang)
            print('review packet written to %s (target-only.md, side-by-side.md)\nstatus: %s' % (out, msg))
        else:
            errs, warns = dub.check(f, a.lang)
            for e in errs: print('FAIL ', e)
            for w in warns: print('warn ', w)
            print('TRANSLATION OK' if not errs else 'TRANSLATION NOT OK')
            sys.exit(1 if errs else 0)
    elif a.cmd == 'narrate' and a.lang:
        from . import narrate_lang
        narrate_lang.make(f, a.lang, a.voice, a.preset, a.numbers, a.force, a.dry, a.max_tempo)
    elif a.cmd == 'narrate':
        narrate.cmd_make(f, a.voice, a.preset, a.force, a.dry)
    elif a.cmd == 'build':
        for sc in f.pick(a.scene):
            print(sc, '->', R.build(f.path(sc)))
    elif a.cmd == 'preview':
        from . import rbuild
        rbuild.preview(f.path(f.pick(a.scene)[0]), a.port)
    elif a.cmd == 'probe':
        sc = f.pick(a.scene)[0]
        times = [float(x) for x in a.at.split(',')] if a.at else None
        if a.range:
            lo, hi, n = a.range.split(','); lo, hi, n = float(lo), float(hi), int(n); times = [round(lo + (hi - lo) * i / max(n - 1, 1), 2) for i in range(n)]
        sheet, times = R.probe(f.path(sc), times)
        print('sheet:', sheet, 'times:', ','.join(str(t) for t in times))
    elif a.cmd == 'render':
        dirs = [f.path(sc) for sc in f.pick(a.scene)]
        R.render_many(dirs, a.fps or f.cfg.get('fps', 24), a.jobs)
    elif a.cmd == 'points':
        from . import points
        if a.action == 'init':
            made = points.init(f, a.scene, a.force)
            print('\n'.join('points.json written: ' + m for m in made) or 'points.json already exists for every scene (use --force to rewrite)')
        else:
            ok, rows = points.check(f, a.scene)
            print('\n'.join(rows))
            print('POINTS OK' if ok else 'POINTS NOT COMPLETE')
            sys.exit(0 if ok else 1)
    elif a.cmd == 'social':
        from . import social_prep, social_image, social_lint
        if a.action == 'prep':
            social, stats = social_prep.prep(f)
            print('social data ready: %s  (%.1f min, %d scenes)\n  read social/data/brief.md; copy may use only what is in it' % (social, stats['minutes'], stats['scenes']))
        elif a.action == 'frame':
            out, t = social_image.extract_frame(f, a.scene, a.at, a.name)
            print('frame at film time %.2fs -> %s' % (t, out))
        elif a.action == 'image':
            for out, w, h, size in social_image.render_images(f):
                print('%s  %dx%d  %d KB' % (out, w, h, size // 1024))
        elif a.action == 'captions':
            from . import social_captions
            for lang, path, n, end, total in social_captions.make(f):
                print('%s  %d cues, last ends %.1fs of %.1fs  [%s]' % (path, n, end, total, lang))
        else:
            errs, warns = social_lint.lint(f)
            for e in errs: print('FAIL ', e)
            for w in warns: print('warn ', w)
            print('SOCIAL PACKAGE OK' if not errs else 'SOCIAL PACKAGE NOT OK')
            sys.exit(1 if errs else 0)
    elif a.cmd == 'verify':
        from .verify import verify
        sys.exit(0 if verify(f, a.lang, a.fix) else 1)
    elif a.cmd == 'assemble':
        print('film:', R.assemble(f.root, [f.path(sc) for sc in f.scenes()]))
        from . import intro as _intro
        st = _intro.style_of(f.cfg)
        if st:                                           # the studio sting opens the film ("intro": false in film.json switches it off; "notice": true adds the 2 s notice after it)
            from . import intro
            outs, il, ol = intro.attach(f.root, st)
            print('with the brand intro (%s, %.1f s) and end card (%.1f s): %s\n  (film.mp4 and narration.mp3 are unchanged; use film-full.mp4 + narration-full.mp3 together)' % ('sting + education & entertainment notice' if intro.wants_notice(f.cfg) else 'sting only', il, ol, ', '.join(outs)))
        from . import layout
        for path, status in layout.publish(f):
            print('  final: %s  (%s)' % (os.path.relpath(path), 'copied in' if status == 'new' else 'unchanged — already there'))


if __name__ == '__main__':
    main()
