"""One clock for a scene: how long it is and when each sentence is spoken.

Real timing comes from the film's single narration (<film>/narration.json, written by `motion narrate`);
before narration exists, timing is estimated at 145 wpm. A SILENT film (film.json "silent": true) never has
narration: the estimate is its clock, paced at film.json timing.wpm (default 145). The Remotion engine (rbuild) reads this.
"""
import json
import math
import os

from . import tts

WPM = 145


def load_json(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def scene_clock(scene_dir):
    spec = load_json(os.path.join(scene_dir, 'spec.json'))
    root = os.path.dirname(os.path.abspath(scene_dir))
    nj = load_json(os.path.join(root, 'narration.json'))
    narr, lead, tail = spec['narration'], spec.get('lead', 0.4), spec.get('tail', 2.0)      # lead = the short silence before the chapter's first sentence
    cfg = load_json(os.path.join(root, 'film.json')) or {}
    sc = nj and not cfg.get('silent') and nj.get('scenes', {}).get(spec['slug'])
    if sc:
        from .film import sha
        if sc['text_hash'] != sha(narr):
            raise SystemExit('%s: narration text changed since `motion narrate` — run it again (one narration for the whole film)' % spec['slug'])
        return dict(slug=spec['slug'], dur=sc['dur'], lead=sc['lead'], speech_end=sc['speech_end'], sentences=sc['sentences'], audio_offset=sc['start'], has_audio=True, narration=narr, title=spec['title'])
    # no narration yet: estimate at WPM. The chapter's first sentence is spoken over the card (starting after the short silence `lead`), the card is held `hold` s more,
    # then sentences 2..n follow; `lead` below is where the animation starts (the card has gone)
    sp = tts.spans(narr)
    hold = (cfg.get('timing') or {}).get('hold_s', 0.5)
    wpm = float((cfg.get('timing') or {}).get('wpm', WPM))
    words = [len(narr[a:b].split()) for a, b in sp]
    d1 = words[0] / wpm * 60 if words else 0.0
    anim_start = lead + d1 + hold if spec.get('card') else lead
    rest = sum(words[1:] if spec.get('card') else words) / wpm * 60
    dur = float(max(spec.get('md_dur', 0), math.ceil((anim_start + rest + tail) / 5) * 5))
    speech_end = dur - tail
    sents = []
    if spec.get('card') and sp:
        sents.append(dict(c0=sp[0][0], c1=sp[0][1], t0=round(lead, 3), t1=round(lead + d1, 3)))
        body, t = sp[1:], anim_start
    else:
        body, t = sp, anim_start
    total = sum(b - a for a, b in body) or 1
    for a, b in body:
        d = (speech_end - anim_start) * (b - a) / total
        sents.append(dict(c0=a, c1=b, t0=round(t, 3), t1=round(t + d, 3)))
        t += d
    return dict(slug=spec['slug'], dur=dur, lead=anim_start, speech_end=speech_end, sentences=sents, audio_offset=0, has_audio=False, silent=bool(cfg.get('silent')), narration=narr, title=spec['title'])


def within(s, x):
    """seconds after the sentence starts at which its character x is spoken: word-exact from the recorded marks, else by character position"""
    m = s.get('m')
    if m:
        for (c0, t0), (c1, t1) in zip(m, m[1:]):
            if c0 <= x <= c1:
                return t0 + (t1 - t0) * ((x - c0) / max(1, c1 - c0))
        return m[-1][1]
    return (s['t1'] - s['t0']) * max(0.0, x / max(1, s['c1'] - s['c0']))


def at(clock, phrase, off=0.0):
    i = clock['narration'].lower().find(phrase.lower())
    if i < 0:
        raise ValueError('phrase not in narration: %r' % phrase)
    for s in clock['sentences']:
        if i < s['c1']:
            return round(s['t0'] + within(s, i - s['c0']) + off, 2)
    return round(clock['sentences'][-1]['t1'] + off, 2)


def silent_narration(film_root):
    """narration.json-shaped timing of a silent film (every chapter from the estimated clock, chapters back to back), for the timeline"""
    scenes, t = {}, 0.0
    for name in sorted(d for d in os.listdir(film_root) if os.path.exists(os.path.join(film_root, d, 'spec.json'))):
        c = scene_clock(os.path.join(film_root, name))
        spec = load_json(os.path.join(film_root, name, 'spec.json'))
        scenes[c['slug']] = dict(n=spec['n'], start=round(t, 3), lead=c['lead'], speech_end=c['speech_end'], dur=c['dur'], sentences=c['sentences'], spoken_card=False)
        t += c['dur']
    return dict(scenes=scenes, total=round(t, 3), cues='sentence')
