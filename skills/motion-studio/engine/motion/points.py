"""`motion points`: every narrated sentence is either turned into a plain on-screen POINT or explicitly skipped. (A chapter's first sentence is spoken over the chapter card, which already shows it: it is pre-filled as skipped and needs no point or shot; sentences 2..n are the animation that answers it.)

<scene>/points.json is written by the scene author before scene.tsx:
  {"scene": "07-…", "points": [{"s": 1, "say": "<the sentence>", "point": "US national debt passed $40 trillion", "show": "bond stack labelled US NATIONAL DEBT counts up to $40T", "skip": ""}, …]}
The film draws each point as a one-line banner while its sentence is spoken, so a viewer who is not listening still gets the argument,
and `motion verify` refuses a scene whose sentences are neither covered nor skipped.
"""
import json
import os
import re

from .clock import load_json, scene_clock

MAX_WORDS, MAX_SKIP, MAX_SUB_WORDS = 10, 0.3, 12
CARD_SKIP = 'spoken over the chapter card (the card shows this sentence)'
NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')


def _nums(t):
    return {n.replace(',', '').rstrip('.') for n in NUM.findall(t)}


def sentences(scene_dir):
    c = scene_clock(scene_dir)
    return [c['narration'][s['c0']:s['c1']].strip() for s in c['sentences']]


def init(film, sel=None, force=False):
    made = []
    for sc in film.pick(sel):
        p = film.path(sc, 'points.json')
        if os.path.exists(p) and not force:
            continue
        carded = bool(film.spec(sc).get('card'))
        pts = [dict(s=i + 1, say=t, point='', show='', skip=CARD_SKIP if (i == 0 and carded) else '') for i, t in enumerate(sentences(film.path(sc)))]
        json.dump(dict(scene=sc, points=pts), open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        made.append('%s  (%d sentences to cover)' % (sc, len(pts)))
    return made


def screen_lang(film_root):
    """the film's second on-screen language (film.json "screen_lang", e.g. "de"): every point and every chapter card then carries that text too"""
    return ((load_json(os.path.join(film_root, 'film.json')) or {}).get('screen_lang') or '').strip() or None


def check_scene(film, sc):
    errs, warns = [], []
    lang = screen_lang(film.root)
    card = film.spec(sc).get('card') or {}
    if lang and card and not (card.get('sub') and card.get('sub_lang') == lang):
        errs.append('the chapter card has no %s text: add `| %s: "…"` to its **Card:** line (film.json screen_lang is %r)' % (lang, lang, lang))
    if lang and card.get('heading') and not (card.get('heading_sub') and card.get('heading_lang') == lang):
        errs.append('the concept title has no %s word: add `| %s: "…"` to its **Title:** line' % (lang, lang))
    p = film.path(sc, 'points.json')
    if not os.path.exists(p):
        return ['no points.json — run `motion points init` and write a plain point for every sentence'], []
    sents = sentences(film.path(sc))
    pts = json.load(open(p, encoding='utf-8')).get('points', [])
    if len(pts) != len(sents):
        return ['points.json has %d entries but the narration has %d sentences — re-run `motion points init --force` if the narration changed' % (len(pts), len(sents))], []
    skipped = 0
    for i, (e, say) in enumerate(zip(pts, sents), 1):
        where = 'sentence %d' % i
        if e.get('skip'):
            if e.get('skip') != CARD_SKIP:
                skipped += 1
            continue
        if i == 1 and film.spec(sc).get('card'):
            errs.append('sentence 1 is spoken over the chapter card: set its skip to "%s" (the animation starts at sentence 2)' % CARD_SKIP)
            continue
        pt = (e.get('point') or '').strip()
        if not pt:
            errs.append('%s: no point (write the idea as a plain statement, or give a `skip` reason)' % where)
            continue
        w = len(pt.split())
        if w > MAX_WORDS:
            errs.append('%s: point is %d words (max %d): "%s"' % (where, w, MAX_WORDS, pt))
        if len((e.get('show') or '').split()) < 8:
            errs.append('%s: `show` is missing — write what is drawn and moves (the named actors, the arrow with its verb, the figure with what it measures), at least 8 words' % where)
        missing = _nums(say) - _nums(pt)
        if missing:
            errs.append('%s: the sentence has figure(s) %s that the point leaves out' % (where, ', '.join(sorted(missing))))
        extra = _nums(pt) - _nums(say)
        if extra:
            errs.append('%s: the point has figure(s) %s that the sentence does not say' % (where, ', '.join(sorted(extra))))
        if lang:
            sub = (e.get(lang) or '').strip()
            if not sub:
                errs.append('%s: no "%s" — the point in the second on-screen language (film.json screen_lang)' % (where, lang))
            elif len(sub.split()) > MAX_SUB_WORDS:
                errs.append('%s: "%s" is %d words (max %d): "%s"' % (where, lang, len(sub.split()), MAX_SUB_WORDS, sub))
            elif _nums(sub) != _nums(pt):
                errs.append('%s: the %s point shows figure(s) %s, the English one %s — the same figures in both' % (where, lang, sorted(_nums(sub)) or 'none', sorted(_nums(pt)) or 'none'))
    if skipped > MAX_SKIP * len(pts):
        errs.append('%d of %d sentences skipped (max %d%%) — a skipped sentence is a pure transition' % (skipped, len(pts), MAX_SKIP * 100))
    return errs, warns


def check(film, sel=None):
    ok, rows = True, []
    for sc in film.pick(sel):
        errs, warns = check_scene(film, sc)
        if errs:
            ok = False
        rows.append('%s %s' % ('FAIL' if errs else 'ok  ', sc))
        rows += ['       ' + e for e in errs[:6]]
    return ok, rows


def windows(film_scene_dir, clock):
    """[{t0, t1, text, i, n}] — when each point is on screen: from its sentence until the next point (at most 2.5 s past its own sentence)"""
    p = os.path.join(film_scene_dir, 'points.json')
    if not os.path.exists(p):
        return []
    pts = json.load(open(p, encoding='utf-8')).get('points', [])
    lang = screen_lang(os.path.dirname(os.path.abspath(film_scene_dir)))
    sents = clock['sentences']
    live = [(e, sents[e['s'] - 1]) for e in pts if not e.get('skip') and (e.get('point') or '').strip() and e['s'] - 1 < len(sents)]
    out = []
    for k, (e, s) in enumerate(live):
        nxt = live[k + 1][1]['t0'] if k + 1 < len(live) else clock['dur']
        out.append(dict(t0=s['t0'], t1=round(min(nxt, s['t1'] + 2.5 if k + 1 < len(live) else clock['dur']), 3), text=e['point'].strip(), i=k + 1, n=len(live), **({'sub': e[lang].strip()} if lang and (e.get(lang) or '').strip() else {})))
    return out


def shots(film_scene_dir, clock):
    """one shot per narrated sentence: [{s, t0, t1, skip}] — t1 is where the next sentence starts (the last one runs to the end of the scene)"""
    sents = clock['sentences']
    carded = bool((load_json(os.path.join(film_scene_dir, 'spec.json')) or {}).get('card'))
    p = os.path.join(film_scene_dir, 'points.json')
    skip = {e['s']: bool(e.get('skip')) for e in json.load(open(p, encoding='utf-8')).get('points', [])} if os.path.exists(p) else {}
    return [dict(s=i + 1, t0=s['t0'], t1=(sents[i + 1]['t0'] if i + 1 < len(sents) else clock['dur']), skip=skip.get(i + 1, False), card=bool(carded and i == 0)) for i, s in enumerate(sents)]
