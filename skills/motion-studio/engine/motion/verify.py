"""`motion verify`: every check we would otherwise do by hand, as one tool."""
import filecmp
import json
import os
import re
import subprocess

from . import brand as _brand, intro as _intro, layout as _layout
from .film import load_json, sha


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout + r.stderr


def _dur(p):
    out = _run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).strip()
    return float(out) if out else 0.0


def _mean_db(p, ss, t):
    m = re.search(r'mean_volume: (-?[\d.]+|-inf) dB', _run(['ffmpeg', '-hide_banner', '-ss', str(ss), '-t', str(t), '-i', p, '-vn', '-af', 'volumedetect', '-f', 'null', '-']))
    return float(m.group(1)) if m and m.group(1) != '-inf' else -99.0


def _silence_windows(nj, il, ol, total, tails=True):
    """(from, to, what) stretches of film-full time where no narration may be heard"""
    w = [(0.1, il - 0.1, 'intro')]
    for slug, sc in nj['scenes'].items():
        a = il + sc['start']
        if not sc.get('spoken_card') and sc['lead'] > 0.5: w.append((a + 0.15, a + sc['lead'] - 0.15, 'card %d' % sc['n']))      # older films: a silent card; now the first sentence is spoken over it
        if tails and sc['dur'] - sc['speech_end'] > 0.7: w.append((a + sc['speech_end'] + 0.3, a + sc['dur'] - 0.15, 'pause after %d' % sc['n']))
    w.append((total - ol + 0.1, total - 0.1, 'end card'))
    return [x for x in w if x[1] - x[0] >= 0.25]


def verify(film, lang=None, fix=False):
    if fix and _intro.style_of(film.cfg) and os.path.exists(os.path.join(film.root, 'film.mp4')):      # an old or missing intro is repaired from the brand folder, loudly, before checking
        why = _intro.intro_problem(film.root, film.cfg)
        if why:
            print('fix: %s — putting the brand intro in front of the film (what `motion assemble` does)' % why)
            _intro.attach(film.root, _intro.style_of(film.cfg))
    if fix and _layout.deliverables(film) and _layout.problems(film):
        for path, status in _layout.publish(film):
            if status == 'new':
                print('fix: copied into final/ (nothing overwritten): %s' % os.path.relpath(path))
    if lang:
        return verify_lang(film, lang)
    ok, rows = True, []
    nar = os.path.join(film.root, 'narration.mp3')
    nj = load_json(os.path.join(film.root, 'narration.json'))
    def bad(msg):
        nonlocal ok
        ok = False
        rows.append('FAIL  ' + msg)
    def good(msg):
        rows.append('ok    ' + msg)
    silent = bool(film.cfg.get('silent'))               # a silent film is checked as strictly as a voiced one, against its own contract
    if silent:
        nj = {'scenes': {}}
        if os.path.exists(os.path.join(film.root, 'narration.json')) or os.path.exists(nar) or film.cfg.get('voice'):
            bad('silent film (film.json "silent": true) but narration or a voice is present — remove it, or start a voiced film with `motion init` (no --silent)')
        else:
            good('silent film: no narration, no voice (scene lengths come from the script pacing, %s wpm)' % (film.cfg.get('timing') or {}).get('wpm', 145))
    elif not nj:
        bad('narration.json missing — run `motion narrate`')
        nj = {'scenes': {}}
    else:
        spec_voice = film.cfg.get('voice')
        if spec_voice and nj.get('voice') != spec_voice:
            bad('narration was made with voice %s, film.json says %s — run `motion narrate`' % (nj.get('voice'), spec_voice))
    total = 0.0
    for sc in film.scenes():
        spec, n = film.spec(sc), nj['scenes'].get(sc)
        if silent:
            from .clock import scene_clock
            n = dict(dur=scene_clock(film.path(sc))['dur'], text_hash=sha(film.spec(sc)['narration']))
        t = load_json(film.path(sc, 'timing.json'), {})
        mp4 = film.path(sc, 'scene.mp4')
        if not n: bad('%s: not in narration.json' % sc); continue
        if n['text_hash'] != sha(spec['narration']): bad('%s: narration text changed after `motion narrate`' % sc)
        if t.get('dur') != n['dur']: bad('%s: built for %ss but %s says %ss — run `motion build`' % (sc, t.get('dur'), 'the script pacing' if silent else 'narration', n['dur']))
        if not os.path.exists(mp4): bad('%s: scene.mp4 missing' % sc); continue
        d = _dur(mp4)
        if abs(d - n['dur']) > 0.05: bad('%s: scene.mp4 is %.2fs, expected %.2fs' % (sc, d, n['dur']))
        else: good('%s: %.2fs' % (sc, d))
        src = [film.path(sc, x) for x in ('scene.tsx', 'scene.js', 'spec.json', 'timing.json') if os.path.exists(film.path(sc, x))] + [os.path.join(film.root, x) for x in sorted(os.listdir(film.root)) if x.endswith(('.ts', '.tsx'))]
        if any(os.path.getmtime(x) > os.path.getmtime(mp4) + 1 for x in src): bad('%s: scene.mp4 is older than its source — run `motion render`' % sc)
        from . import points as _pts
        perr, _ = _pts.check_scene(film, sc)
        (bad if perr else good)('%s: points %s' % (sc, ('missing or incomplete — ' + perr[0]) if perr else 'cover every sentence'))
        st = (t.get('static_s') or 0)
        thin = t.get('thin') or []
        if thin and len(thin) > 0.25 * max(1, t.get('shots', 0)):
            bad('%s: %d of %d narrated sentences are thin (e.g. sentence %d: %s) — break each into a fuller animation' % (sc, len(thin), t.get('shots', 0), thin[0]['s'], thin[0]['why']))
        elif thin: good('%s: WARN %d thin sentence(s): %s' % (sc, len(thin), ', '.join(str(x['s']) for x in thin[:6])))
        for o in (t.get('offframe') or []):
            bad('%s: text cut off by the frame edge at t=%s–%s s: "%s" (%s px outside) — move it inside the frame' % (sc, o['t0'], o['t1'], o['text'], o['over']))
        if st > 12: bad('%s: nothing moves for %.0f s from t=%.0f s — add a moving demonstration' % (sc, st, t.get('static_at', 0)))
        elif st > 8: good('%s: WARN nothing moves for %.0f s from t=%.0f s' % (sc, st, t.get('static_at', 0)))
        total += n['dur']
    out = os.path.join(film.root, 'film.mp4')
    if not os.path.exists(out):
        bad('film.mp4 missing — run `motion assemble`')
    else:
        d = _dur(out)
        (good if abs(d - total) < 0.1 else bad)('film.mp4 %.2fs (scenes add up to %.2fs)' % (d, total))
        s = _run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', out]).strip()
        (bad if s else good)('film.mp4 has an audio track (%s) — it must have none' % s if s else 'film.mp4 has no audio track (%s)' % ('silent film' if silent else 'narration is the separate narration.mp3'))
    if silent:
        pass
    elif not os.path.exists(nar):
        bad('narration.mp3 missing — run `motion narrate`')
    else:
        if abs(_dur(nar) - total) > 0.1: bad('narration.mp3 is %.2fs, scenes add up to %.2fs' % (_dur(nar), total))
        for n_ in nj['scenes'].values():                      # speech must be audible inside every scene's speech window
            mid = n_['start'] + n_['lead'] + (n_['speech_end'] - n_['lead']) / 2
            if _mean_db(nar, max(0, mid - 1.5), 3) < -45: bad('no audible speech near %.0fs (scene %d)' % (mid, n_['n']))
        if ok: good('narration.mp3 %.2fs, speech audible in every scene' % _dur(nar))
    if _intro.style_of(film.cfg) and os.path.exists(out):
        full, nfull, intro_ = os.path.join(film.root, 'film-full.mp4'), os.path.join(film.root, 'narration-full.mp3'), os.path.join(film.root, 'intro.mp4')
        if not (os.path.exists(full) and os.path.exists(intro_)):
            bad('film-full.mp4 (the film with the brand intro) is missing — run `motion assemble`')
        else:
            outro_ = os.path.join(film.root, 'outro.mp4'); il, ol = _dur(intro_), _dur(outro_) if os.path.exists(outro_) else 0.0
            if not ol: bad('outro.mp4 (the end card) is missing — run `motion assemble`')
            (good if abs(_dur(full) - (il + _dur(out) + ol)) < 0.15 else bad)('film-full.mp4 %.2fs = intro %.2fs + film %.2fs + end card %.2fs' % (_dur(full), il, _dur(out), ol))
            b = _brand.find(film.root, film.cfg)
            sting_s, note_s = (float(b['sting_s']), float(b['notice_s'])) if b else (_intro.STYLES[_intro.style_of(film.cfg)][1], _intro.NOTICE[1])
            if not _intro.wants_notice(film.cfg):          # default: the sting alone
                ok_ = abs(il - sting_s) < 0.15 and not load_json(os.path.join(film.root, 'intro.json'), {}).get('notice', True)
                (good if ok_ else bad)('intro %.2fs = the %.1fs studio sting, no notice (film.json "notice": true adds it)' % (il, sting_s) if ok_ else 'intro.mp4 is %.2fs: it should be the %.1fs sting without the notice — run `motion assemble`' % (il, sting_s))
                why = _intro.intro_problem(film.root, film.cfg) if ok_ else None      # the sting must be cut from the brand intro as it is now
                (bad if why else good)('%s — run `motion assemble`' % why if why else 'intro.mp4 was cut from the current brand intro')
            else:
                if b:
                    same = filecmp.cmp(intro_, b['intro'], shallow=False)
                    (good if same else bad)('intro.mp4 is the brand intro (%s)' % b['intro'] if same else 'intro.mp4 is NOT the brand intro %s — run `motion assemble`' % b['intro'])
                else:
                    good('no brand folder found — intro.mp4 is the plugin\'s bundled intro')
                (good if il >= sting_s + note_s - 0.15 else bad)('intro %.2fs = %.1fs studio sting + %.1fs education & entertainment notice' % (il, sting_s, note_s) if il >= sting_s + note_s - 0.15 else 'intro.mp4 is %.2fs: it has no education & entertainment notice after the sting — run `motion assemble`' % il)
            if ol and _mean_db(full, max(0, _dur(full) - ol + 0.5), ol - 1.0) > -60: bad('film-full.mp4 has sound under the end card — it must be silent (only the sting has ambience)')
            if os.path.exists(nfull):
                quiet = _silence_windows(nj, il, ol, _dur(full), tails=True)
                loud = [w for w in quiet if _mean_db(nfull, w[0], w[1] - w[0]) > -50]
                (bad if loud else good)('narration-full.mp3 is silent under the intro, every chapter card, every closing pause and the end card%s' % ('' if not loud else ' — speech found in: ' + ', '.join(w[2] for w in loud[:4])))
            if os.path.exists(nar) and (not os.path.exists(nfull) or abs(_dur(nfull) - _dur(full)) > 0.2):
                bad('narration-full.mp3 is missing or not the same length as film-full.mp4 — run `motion assemble`')
    if not silent and _intro.style_of(film.cfg) and os.path.exists(os.path.join(film.root, 'film-full.mp4')):
        wa = os.path.join(film.root, 'film-with-audio.mp4')
        (good if os.path.exists(wa) and abs(_dur(wa) - _dur(os.path.join(film.root, 'film-full.mp4'))) < 0.2 else bad)('film-with-audio.mp4 (the video with the narration mixed in) exists and matches film-full.mp4' if os.path.exists(wa) else 'film-with-audio.mp4 is missing — run `motion assemble`')
    if _layout.deliverables(film):
        why = _layout.problems(film)
        (bad if why else good)('final/ holds the current finished files (%s)' % os.path.relpath(_layout.final_dir(film)) if not why else 'final/: ' + '; '.join(why[:3]) + ' — run `motion assemble` (or verify --fix)')
    print('\n'.join(rows))
    print('VERIFIED' if ok else 'NOT VERIFIED')
    return ok


def verify_lang(film, lang):
    """translated narration for the same silent video — checks translation, timing and audibility of narration.<lang>.mp3"""
    from .dub import check
    ok, rows = True, []
    nar, nj = os.path.join(film.root, 'narration.%s.mp3' % lang), load_json(os.path.join(film.root, 'narration.%s.json' % lang))
    en = load_json(os.path.join(film.root, 'narration.json'))
    def res(good, msg):
        nonlocal ok
        ok = ok and good
        rows.append(('ok    ' if good else 'FAIL  ') + msg)
    errs, warns = check(film, lang)
    res(not errs, 'translation check (%d problems)%s' % (len(errs), (': ' + errs[0]) if errs else ''))
    if not nj or not os.path.exists(nar):
        res(False, 'narration.%s.mp3 missing — run `motion narrate --lang %s`' % (lang, lang))
    else:
        res(abs(_dur(nar) - en['total']) < 0.1, 'narration.%s.mp3 %.2fs (film %.2fs)' % (lang, _dur(nar), en['total']))
        res(all(s['t1'] <= en['scenes'][k]['dur'] + 0.01 and s['t0'] >= 0 for k, v in nj['scenes'].items() for s in v['sentences']), 'every translated sentence ends inside its scene')
    full, nfull = os.path.join(film.root, 'film-full.mp4'), os.path.join(film.root, 'narration-full.%s.mp3' % lang)
    if _intro.style_of(film.cfg) and os.path.exists(full):
        res(os.path.exists(nfull) and abs(_dur(nfull) - _dur(full)) < 0.2, 'narration-full.%s.mp3 lines up with film-full.mp4%s' % (lang, '' if os.path.exists(nfull) else ' — missing: run `motion assemble`'))
        intro_, outro_ = os.path.join(film.root, 'intro.mp4'), os.path.join(film.root, 'outro.mp4')
        if os.path.exists(nfull) and os.path.exists(intro_) and os.path.exists(outro_):
            quiet = _silence_windows(en, _dur(intro_), _dur(outro_), _dur(full), tails=False)
            loud = [w for w in quiet if _mean_db(nfull, w[0], w[1] - w[0]) > -50]
            res(not loud, 'narration-full.%s.mp3 is silent under the intro, every chapter card and the end card%s' % (lang, '' if not loud else ' — speech found in: ' + ', '.join(w[2] for w in loud[:4])))
    if nj and os.path.exists(nar):
        for k, v_ in nj['scenes'].items():
            mid = v_['start'] + (v_['sentences'][0]['t0'] + v_['sentences'][-1]['t1']) / 2
            if _mean_db(nar, max(0, mid - 1.5), 3) < -45:
                res(False, 'no audible speech near %.0fs (%s)' % (mid, k))
    why = [w for w in _layout.problems(film) if '.%s.' % lang in w]
    if os.path.exists(os.path.join(film.root, 'narration.%s.mp3' % lang)):
        res(not why, 'final/ holds the current %s narration' % lang if not why else 'final/: ' + '; '.join(why) + ' — run `motion verify --fix --lang %s`' % lang)
    print('\n'.join(rows))
    print('VERIFIED' if ok else 'NOT VERIFIED')
    return ok
