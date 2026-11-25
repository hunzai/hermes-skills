"""Script lint: structure errors fail, storytelling/fact-hygiene issues warn. Used by `motion check`."""
import re

from . import tts
from .film import TIMING
from .parse import parse, plain, validate

WPM = 145


def _norm(t):
    return ' '.join(re.findall(r'[a-z0-9]+', plain(t).lower()))


def trigger_ok(trig, narr):
    if not trig or re.match(r'^(step|node|switch|last|final|beat)\b', trig.strip(), re.I):
        return True
    n = _norm(narr)
    return all(_norm(p) in n for p in re.split(r'…|\.\.\.', trig) if len(_norm(p)) >= 3)


_STOP = set('a an the and or but so if of to in on at for with by from as is are was were be been it its this that these those you your we our they their he she his her i me my not no do does did can could will would should have has had than then there here what which who whom when where why how all any some more most just only very yet now one two'.split())


def _content(t):
    return {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall(r"[a-z]{3,}", t.lower()) if w not in _STOP}      # crude plural stem: coins ~ coin


def check(md, minutes=(2.5, 7.0)):
    film = parse(md)
    errors = validate(film)
    warns, rows, total = [], [], 0
    for s in film['scenes']:
        words = len(s['narration'].split())
        total += words
        rows.append((s['n'], s['title'], words, len(s['beats']), round(words / WPM * 60 + TIMING['pre_s'] + TIMING['hold_s'] + TIMING['tail_s'])))   # opening silence + speech (the first sentence is spoken over the card) + card hold + closing pause
        w = lambda m: warns.append('scene %d: %s' % (s['n'], m))
        if words < 40: w('narration is thin (%d words) — one idea needs a question and its answer' % words)
        if words > 130: w('narration is long (%d words) — split into two scenes' % words)
        if '?' not in s['narration']: w('no question in the narration — each section should ask, then answer')
        sp = [_norm(s['narration'][a:b]) for a, b in tts.spans(s['narration'])]
        trig = [_norm(b['trigger']) for b in s['beats'] if b['trigger'] and len(_norm(b['trigger'])) >= 3]
        gaps = [i + 1 for i, x in enumerate(sp) if i > 0 and x and not any(t.split('…')[0].strip() in x for t in trig)]      # sentence 1 is the chapter card (spoken over it), the beats animate the answer
        if sp and len(gaps) > 0.4 * len(sp): w('%d of %d narration sentences have no beat (sentences %s) — the animation will not show them; every sentence needs a visual' % (len(gaps), len(sp), ', '.join(map(str, gaps[:8]))))
        if not 3 <= len(s['beats']) <= 9: w('%d beats (aim for 3–9)' % len(s['beats']))
        bad = [b['n'] for b in s['beats'] if not trigger_ok(b['trigger'], s['narration'])]
        if bad: w('beat trigger(s) %s are not phrases from the narration' % bad)
        if re.search(r'\d', s['narration']) and not any(k in s['extras'] for k in ('key facts', 'key line on screen')) and 'key facts' not in s['raw'].lower():
            w('figures in the narration but no **Key facts:** line with sources')
        if not s['md_dur']: w('no (m:ss–m:ss) slot on the **On screen** line')
    for prev, s in zip(film['scenes'], film['scenes'][1:]):          # each chapter opens on what the previous one ended with
        pa, pb = tts.spans(prev['narration'])[-1], tts.spans(s['narration'])[0]
        last, first = prev['narration'][pa[0]:pa[1]], s['narration'][pb[0]:pb[1]]
        if not (_content(last) & _content(first)):
            warns.append('scene %d: the opening sentence "%s" shares no key word with scene %d\'s closing sentence "%s" — open on what the last chapter ended with (a bridge), as the answer or the next question it planted' % (s['n'], first.strip(), prev['n'], last.strip()))
    n = len(film['scenes'])
    if n < 4 or n > 10: warns.append('%d scenes — short story-telling usually wants 4–10' % n)
    mins = total / WPM
    if not minutes[0] <= mins <= minutes[1]: warns.append('about %.1f minutes read aloud — target %.1f–%.1f' % (mins, *minutes))
    if not re.search(r'^##\s+Sources', md, re.M | re.I): warns.append('no ## Sources section')
    if not re.search(r'https?://', md): warns.append('no source links anywhere')
    from .parse import sources as _sources
    src = _sources(md)
    if src and any(not it['note'] for g in src for it in g['items']):
        warns.append('some ## Sources items have no "— what it supports" note; the end card shows name, domain and note')
    return dict(title=film['title'], scenes=rows, minutes=round(mins, 1), errors=errors, warnings=warns)
