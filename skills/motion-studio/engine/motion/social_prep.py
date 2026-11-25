"""`motion social prep`: turn a finished film into the facts a social package may use.

Everything here is derived from the film's own script and narration timing — no outside text. The copywriter
(the /motion-studio:social skill) reads brief.md; `motion social lint` later rejects any figure not found here.
"""
import json
import os
import re

from . import parse
from .film import load_json, save_json

NUM = re.compile(r'(?<![\w.])\d[\d,]*(?:\.\d+)?')


def numbers(text):
    """canonical numeric tokens in text: '$1,117 billion' -> '1117', '56.7%' -> '56.7'"""
    out = set()
    for m in NUM.findall(text):
        v = m.replace(',', '').rstrip('.')
        out.add(v)
        if '.' in v:
            out.add(v.rstrip('0').rstrip('.'))
    return out


def fmt_ts(sec):
    sec = int(round(sec))
    return '%d:%02d' % (sec // 60, sec % 60) if sec < 3600 else '%d:%02d:%02d' % (sec // 3600, sec % 3600 // 60, sec % 60)


def clean_title(t):
    return re.sub(r'^\s*\d+\s*[·.:-]\s*', '', t).strip()


def prep(film):
    script = open(film.cfg['script'], encoding='utf-8').read()
    parsed = parse.parse(script)
    nj = load_json(os.path.join(film.root, 'narration.json'))
    if not nj or not os.path.exists(os.path.join(film.root, 'film.mp4')):
        raise SystemExit('finish the film first (narration.json + film.mp4 must exist): motion narrate, build, render, assemble, verify')
    social = os.path.join(film.root, 'social')
    data = os.path.join(social, 'data')
    for d in ('data', 'platforms', 'images'):
        os.makedirs(os.path.join(social, d), exist_ok=True)

    # the upload is film-full.mp4 (brand sting + notice + film + end card) when the film was assembled with them:
    # chapter times shift by the intro; chapter 1 stays at 0:00 (it absorbs the 7 s intro, YouTube wants >= 10 s chapters)
    from .intro import _dur, style_of
    intro_, full_ = os.path.join(film.root, 'intro.mp4'), os.path.join(film.root, 'film-full.mp4')
    off = _dur(intro_) if style_of(film.cfg) and os.path.exists(intro_) and os.path.exists(full_) else 0.0
    scenes, chapters, clips = [], [], []
    by_n = {s['n']: s for s in parsed['scenes']}
    for slug, n in nj['scenes'].items():
        s = by_n[n['n']]
        sents = [(sn['t0'], sn['t1'], s['narration'][sn['c0']:sn['c1']]) for sn in n['sentences']]
        qs = [t for _, _, t in sents if t.rstrip().endswith('?')]
        facts = s['extras'].get('key facts', '') or s['extras'].get('key line on screen', '')
        scenes.append(dict(n=s['n'], slug=slug, title=clean_title(s['title']), start=n['start'], end=round(n['start'] + n['dur'], 2), narration=s['narration'], questions=qs, key_facts=facts, beats=[b['desc'] for b in s['beats']]))
        chapters.append(dict(t=0.0 if s['n'] == min(by_n) else round(n['start'] + off, 2), title=clean_title(s['title'])))
        # candidate clip: from the scene's first sentence to the last sentence that still keeps it <= 55 s
        t0 = sents[0][0]
        end = sents[0][1]
        for a, b, _ in sents:
            if b - t0 <= 55:
                end = b
        text = ' '.join(t for a, b, t in sents if b <= end + 1e-6)
        clips.append(dict(scene=s['n'], start=round(n['start'] + t0 - 0.3, 2), end=round(n['start'] + end + 0.5, 2), has_question=bool(qs), has_figure=bool(NUM.search(text)), hook=(qs[0] if qs else sents[0][2]), text=text))
    if off:
        chapters.append(dict(t=round(off + nj['total'], 2), title='Sources & thanks'))
    clips.sort(key=lambda c: (-(c['has_question'] * 2 + c['has_figure']), c['start']))      # clip times are in film.mp4 (no sting)
    for c in clips:
        c['duration'] = round(c['end'] - c['start'], 1)
    sources = [dict(name=m.group(1), url=m.group(2)) for m in re.finditer(r'\[([^\]]+)\]\((https?://[^)]+)\)', script[script.lower().rfind('## sources'):])] if '## sources' in script.lower() else []
    corrections = [parse.plain(x) for x in re.findall(r'^- (.+)$', script.split('## Scene 1')[0], re.M)]
    words = sum(len(s['narration'].split()) for s in scenes)
    stats = dict(title=parsed['title'], video='film-full.mp4' if off else 'film.mp4', seconds=round(_dur(full_), 2) if off else nj['total'], minutes=round((_dur(full_) if off else nj['total']) / 60, 1), clip_times_in='film.mp4', scenes=len(scenes), words=words, voice=nj.get('voice'), preset=nj.get('preset'))
    allnums = set()
    for s in scenes:
        allnums |= numbers(' '.join([s['narration'], s['key_facts'], s['title']] + s['beats']))
    allnums |= numbers(parsed['title'] + ' ' + ' '.join(corrections) + ' ' + ' '.join(x['name'] for x in sources))
    save_json(os.path.join(data, 'facts.json'), dict(title=parsed['title'], scenes=scenes, sources=sources, corrections=corrections, numbers=sorted(allnums)))
    save_json(os.path.join(data, 'chapters.json'), chapters)
    open(os.path.join(data, 'chapters.txt'), 'w').write('\n'.join('%s %s' % (fmt_ts(c['t']), c['title']) for c in chapters) + '\n')
    save_json(os.path.join(data, 'clips.json'), clips)
    save_json(os.path.join(data, 'stats.json'), stats)
    if not os.path.exists(os.path.join(data, 'claims.json')):
        save_json(os.path.join(data, 'claims.json'), [])
    brief = ['# Film brief (generated by `motion social prep`; the ONLY source for social copy)', '',
             '**Title:** %s  ' % parsed['title'], '**Length:** %s (%d scenes, %d spoken words, narration voice AI-generated)' % (fmt_ts(nj['total']), len(scenes), words), '']
    if corrections:
        brief += ['## Misconceptions the film corrects'] + ['- ' + c for c in corrections] + ['']
    brief += ['## Scenes (questions asked → what the film answers)', '']
    for s in scenes:
        brief += ['### %s  [%s]' % (s['title'], fmt_ts(s['start'])), 'Questions: %s' % (' / '.join(s['questions']) or '(none)'), 'Narration: %s' % s['narration'], 'Key facts: %s' % (s['key_facts'] or '(none)'), '']
    brief += ['## Chapters (exact, from the narration)', ''] + ['    ' + l for l in open(os.path.join(data, 'chapters.txt')).read().splitlines()] + ['', '## Clip candidates (best first)', '']
    for c in clips[:6]:
        brief.append('- scene %d  %s–%s (%ss)  hook: "%s"' % (c['scene'], fmt_ts(c['start']), fmt_ts(c['end']), c['duration'], c['hook']))
    brief += ['', '## Sources the film cites', ''] + ['- %s — %s' % (x['name'], x['url']) for x in sources]
    open(os.path.join(data, 'brief.md'), 'w', encoding='utf-8').write('\n'.join(brief) + '\n')
    return social, stats
