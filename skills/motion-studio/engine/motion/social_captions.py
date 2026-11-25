"""`motion social captions`: .srt caption files for YouTube, timed to film-full.mp4.

English comes from timeline.json (the script's sentences with their film-full times); every dubbed language comes from
narration.<lang>.json (its sentences on the same timeline), placed with the same chapter offsets. Nothing is invented:
every cue is a sentence (or an even share of one) of the script or of the approved translation.
Writes social/captions/<name>.en.srt and <name>.<lang>.srt for each dub that has been narrated.
"""
import glob
import os
import re

from .film import load_json
from .layout import name_of

MAX_LINE = 42      # characters per caption line
MAX_CUE = 84       # characters per two-line cue


def _ts(x):
    ms = round(x * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return '%02d:%02d:%02d,%03d' % (h, m, s, ms)


def _cues(text, t0, t1):
    """one sentence -> balanced one- or two-line cues sharing its time by characters"""
    words = text.split()
    k = max(1, -(-len(text) // MAX_CUE))
    chunks, cur, acc, target = [], [], 0, len(text) / k
    for w in words:
        cur.append(w)
        acc += len(w) + 1
        if acc >= target * (len(chunks) + 1) and len(chunks) < k - 1:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    total = sum(len(' '.join(c)) for c in chunks) or 1
    out, a = [], t0
    for c in chunks:
        line = ' '.join(c)
        if len(line) > MAX_LINE and len(c) > 1:
            i = min(range(1, len(c)), key=lambda j: abs(len(' '.join(c[:j])) - len(' '.join(c[j:]))))
            line = ' '.join(c[:i]) + '\n' + ' '.join(c[i:])
        d = (t1 - t0) * len(' '.join(c)) / total
        out.append((a, a + d, line))
        a += d
    return out


def _write(path, cues):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for i, (a, b, x) in enumerate(cues, 1):
            f.write('%d\n%s --> %s\n%s\n\n' % (i, _ts(a), _ts(b), x))


def make(film):
    tl = load_json(os.path.join(film.root, 'timeline.json'))
    if not tl:
        raise SystemExit('no timeline.json — run `motion assemble` first (captions are timed to film-full.mp4)')
    name = name_of(film)
    out = os.path.join(film.root, 'social', 'captions')
    chapters = {c['slug']: c for c in tl['chapters']}
    en = []
    for c in tl['chapters']:
        for s in c['sentences']:
            en += _cues(s['text'], s['t0'], s['t1'])
    results = [('en', os.path.join(out, '%s.en.srt' % name), en)]
    for p in sorted(glob.glob(os.path.join(film.root, 'narration.*.json'))):
        lang = re.match(r'narration\.(.+)\.json$', os.path.basename(p)).group(1)
        nj = load_json(p)
        cues = []
        for slug, sc in nj['scenes'].items():
            base = chapters[slug]['start']
            for q in sc['sentences']:
                cues += _cues(q['text'], base + q['t0'], base + q['t1'])
        results.append((lang, os.path.join(out, '%s.%s.srt' % (name, lang)), cues))
    for lang, path, cues in results:
        _write(path, cues)
        yield lang, path, len(cues), cues[-1][1], tl['total']
