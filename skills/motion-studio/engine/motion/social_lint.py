"""`motion social lint`: a social package may only say what the film says.

Fails on: missing files, platform limits, chapters that do not match the narration timing, images of the wrong size,
and any figure in the copy that is not in the script (facts.json), the film's own stats, or social/data/claims.json.
Also fails on: a youtube.md without the Upload checklist (every Studio field), a finished dub without its '## Upload — <lang>' section, missing or broken .srt captions.
Warns on: claims-style clickbait words, an over-long tag list, missing AI-use note.
"""
import glob
import json
import os
import re
import subprocess

from .film import load_json
from .social_prep import NUM, fmt_ts, numbers

PLATFORMS = ['youtube', 'shorts', 'x-thread', 'linkedin', 'instagram']
RISKY = ['shocking truth', "they don't want you to know", 'exposed', 'banned', 'illegal', 'secret they', 'nobody talks about', 'you won\'t believe', 'conspiracy', 'collapse is coming']


def section(md, name):
    m = re.search(r'^##\s+%s\s*$(.*?)(?=^##\s|\Z)' % re.escape(name), md, re.M | re.S | re.I)
    return m.group(1).strip() if m else None


def fenced(block):
    m = re.search(r'```[a-z]*\n(.*?)```', block or '', re.S)
    return m.group(1).strip() if m else (block or '').strip()


def ts_sec(s):
    p = [int(x) for x in s.split(':')]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


def lint(film):
    social = os.path.join(film.root, 'social')
    errs, warns = [], []
    facts = load_json(os.path.join(social, 'data', 'facts.json'))
    stats = load_json(os.path.join(social, 'data', 'stats.json'))
    if not facts:
        raise SystemExit('run `motion social prep` first')
    chapters = load_json(os.path.join(social, 'data', 'chapters.json'))
    claims = load_json(os.path.join(social, 'data', 'claims.json'), [])
    allowed = set(facts['numbers']) | {str(i) for i in range(0, 11)} | {str(stats['scenes']), str(round(stats['minutes'])), str(stats['minutes'])}
    for c in claims:
        allowed |= numbers(str(c.get('number', '')) + ' ' + str(c.get('text', '')))
        if not c.get('basis'):
            errs.append('claims.json: every claim needs a "basis" (which script facts it is derived from): %r' % c)
    files = {}
    master = os.path.join(social, 'social.md')
    if not os.path.exists(master):
        errs.append('social/social.md missing')
    else:
        files['social.md'] = open(master, encoding='utf-8').read()
    for p in PLATFORMS:
        fp = os.path.join(social, 'platforms', p + '.md')
        if os.path.exists(fp):
            files[p + '.md'] = open(fp, encoding='utf-8').read()
        else:
            errs.append('platforms/%s.md missing' % p)

    # ---- grounding: every figure must come from the film
    for name, text in files.items():
        if name == 'youtube.md':          # the checklist and rules quote YouTube's own limits, not the film's figures
            for h in ('Upload checklist', 'Honest-content rules'):
                text = re.sub(r'^##\s+%s\s*$.*?(?=^##\s|\Z)' % re.escape(h), '', text, flags=re.M | re.S | re.I)
        scrub = re.sub(r'https?://\S+|\d+:\d\d(?::\d\d)?|\b\d{1,2}:\d{1,2}\b|\d+\s*[x×]\s*\d+|^\s*\d+[.)]\s|#\w+|\b\d+/\d+\b|```.*?```', ' ', text, flags=re.S | re.M) if name != 'youtube.md' else \
            re.sub(r'https?://\S+|\d+:\d\d(?::\d\d)?|\b\d{1,2}:\d{1,2}\b|\d+\s*[x×]\s*\d+|^\s*\d+[.)]\s|#\w+|\b\d+/\d+\b', ' ', text, flags=re.M)
        bad = sorted({n for n in numbers(scrub) if n not in allowed and n.lstrip('0') not in allowed})
        if bad:
            errs.append('%s: figures not found in the script: %s  (use only script figures, or add a claims.json entry with its basis)' % (name, ', '.join(bad)))
        low = text.lower()
        for r in RISKY:
            if r in low:
                warns.append('%s: risky wording "%s" — only if the film actually says it' % (name, r))

    # ---- YouTube
    yt = files.get('youtube.md', '')
    for need in ['Titles', 'Description', 'Chapters', 'Tags', 'Pinned comment', 'Thumbnail', 'AI disclosure', 'Upload checklist']:
        if yt and section(yt, need) is None:
            errs.append('youtube.md: missing "## %s"' % need)
    titles = [re.sub(r'^\s*(?:[-*]|\d+[.)])\s*', '', l).strip() for l in (section(yt, 'Titles') or '').splitlines() if re.match(r'^\s*(?:[-*]|\d+[.)])\s', l)]
    if yt and len(titles) < 3:
        errs.append('youtube.md: give at least 3 title options')
    for t in titles:
        if len(t) > 100:
            errs.append('title over 100 characters (%d): %s' % (len(t), t))
        elif len(t) > 70:
            warns.append('title over 70 characters may truncate in search/mobile (%d): %s' % (len(t), t))
    desc = fenced(section(yt, 'Description'))
    if yt and len(desc) > 5000:
        errs.append('description over 5000 characters (%d)' % len(desc))
    ch = fenced(section(yt, 'Chapters'))
    got = [(ts_sec(m.group(1)), m.group(2)) for m in re.finditer(r'^(\d+:\d\d(?::\d\d)?)\s+(.+)$', ch, re.M)]
    if yt:
        if len(got) < 3: errs.append('chapters: need at least 3 timestamps')
        elif got[0][0] != 0: errs.append('chapters: first timestamp must be 0:00')
        for (a, _), (b, _) in zip(got, got[1:]):
            if b - a < 10: errs.append('chapters: each chapter must be at least 10 s (%s)' % fmt_ts(a))
        if len(got) == len(chapters):
            for (a, _), c in zip(got, chapters):
                if abs(a - c['t']) > 1.5: errs.append('chapters: %s does not match the narration (%s)' % (fmt_ts(a), fmt_ts(c['t'])))
        else:
            errs.append('chapters: %d given, data/chapters.txt has %d — copy its timestamps' % (len(got), len(chapters)))
        if ch and ch not in desc:
            warns.append('youtube.md: the Chapters block should also appear inside the Description block (chapters only work from the description)')
    tags = [t.strip() for t in re.split(r'[,\n]', fenced(section(yt, 'Tags'))) if t.strip()]
    if sum(len(t) + 1 for t in tags) > 500:
        warns.append('tags exceed ~500 characters (limit not confirmed in YouTube Help; keep it short)')
    th = section(yt, 'Thumbnail') or ''
    tm = re.search(r'^\W*Text:\s*(.+)$', th, re.M | re.I)
    if yt and (not tm or len(tm.group(1).split()) > 6):
        errs.append('youtube.md: Thumbnail needs a "Text:" line of at most 6 words')
    ai = (section(yt, 'AI disclosure') or '').lower()
    if yt and not re.search(r'ai|synthetic|generated', ai):
        warns.append('youtube.md: say plainly that the narration voice is AI-generated and the visuals are illustrations')

    chk = (section(yt, 'Upload checklist') or '').lower()
    for label, pat in [('audience (made for kids)', r'kids'), ('altered or synthetic content answer', r'altered|synthetic'), ('playlist', r'playlist'), ('category', r'category'),
                       ('language', r'language'), ('captions', r'caption'), ('end screen', r'end screen'), ('visibility', r'visibility|private|unlisted'), ('comments', r'comments')]:
        if yt and not re.search(pat, chk):
            errs.append('youtube.md: "## Upload checklist" must cover %s (every field YouTube Studio asks for)' % label)
    langs = sorted(re.match(r'narration\.(.+)\.mp3$', os.path.basename(p)).group(1) for p in glob.glob(os.path.join(film.root, 'narration.*.mp3')) if not os.path.basename(p).startswith('narration-full'))
    for lg in langs:
        if yt and not re.search(r'^##\s+Upload\s*[—-]\s*%s\b' % re.escape(lg), yt, re.M | re.I):
            errs.append('youtube.md: the %s dub is finished — add "## Upload — %s" (title, description, tags, pinned comment, chapters re-timed to that cut, thumbnail)' % (lg, lg))
    tl = load_json(os.path.join(film.root, 'timeline.json')) or {}
    for lg in ['en'] + langs:
        srts = glob.glob(os.path.join(social, 'captions', '*.%s.srt' % lg))
        if not srts:
            errs.append('captions/*.%s.srt missing (run `motion social captions`)' % lg)
            continue
        cues = re.findall(r'(\d+):(\d\d):(\d\d),(\d{3}) --> (\d+):(\d\d):(\d\d),(\d{3})', open(srts[0], encoding='utf-8').read())
        sec = lambda h, m, x, ms: int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000
        prev = 0
        for c in cues:
            a_, b_ = sec(*c[:4]), sec(*c[4:])
            if b_ <= a_ or a_ < prev - 0.001:
                errs.append('%s: cues overlap or run backwards near %s' % (os.path.basename(srts[0]), fmt_ts(a_)))
                break
            prev = b_
        if cues and tl.get('total') and prev > tl['total'] + 0.5:
            errs.append('%s runs past the end of film-full.mp4' % os.path.basename(srts[0]))

    # ---- other platforms
    xs = section(files.get('x-thread.md', ''), 'Thread') or ''
    for l in xs.splitlines():
        m = re.match(r'^\s*\d+[.)]\s+(.*)$', l)
        if m and len(m.group(1)) > 280:
            errs.append('x-thread.md: a post is over 280 characters (%d)' % len(m.group(1)))
    li = fenced(section(files.get('linkedin.md', ''), 'Post'))
    if len(li) > 3000: errs.append('linkedin.md: post over 3000 characters (%d)' % len(li))
    ig = fenced(section(files.get('instagram.md', ''), 'Caption'))
    if len(ig) > 2200: errs.append('instagram.md: caption over 2200 characters (%d)' % len(ig))
    if len(re.findall(r'#\w+', files.get('instagram.md', ''))) > 30: errs.append('instagram.md: more than 30 hashtags')
    for m in re.finditer(r'^##\s+Clip\s+\d+.*?(\d+:\d\d)\s*[–-]\s*(\d+:\d\d)', files.get('shorts.md', ''), re.M):
        if ts_sec(m.group(2)) - ts_sec(m.group(1)) > 180: errs.append('shorts.md: a clip is longer than 3 minutes')

    # ---- images
    spec = load_json(os.path.join(social, 'images', 'spec.json'))
    if not spec: errs.append('images/spec.json missing')
    else:
        for im in spec['images']:
            ext = '.jpg' if im.get('format') == 'jpg' else '.png'
            p = os.path.join(social, 'images', im['name'] + ext)
            if not os.path.exists(p): errs.append('image missing: %s (run `motion social image`)' % os.path.basename(p)); continue
            r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip()
            if r != '%d,%d' % (im['w'], im['h']): errs.append('%s is %s, spec says %dx%d' % (os.path.basename(p), r, im['w'], im['h']))
            if im['name'].startswith('youtube-thumbnail') and os.path.getsize(p) > 2 * 1024 * 1024: errs.append('thumbnail over 2 MB (mobile upload limit)')
            for txt in re.findall(r'"([^"]*)"', json.dumps(im.get('opts', {}))):          # a runtime printed on an image must be the real one
                for mm, ss in re.findall(r'\b(\d{1,2}):(\d{2})\b', txt):
                    if abs(int(mm) * 60 + int(ss) - stats['seconds']) > 3:
                        errs.append('%s shows a runtime of %s:%s but the film is %d:%02d' % (im['name'], mm, ss, int(stats['seconds']) // 60, round(stats['seconds']) % 60))
    return errs, warns
