"""Script markdown -> scenes.

Expected shape (see skills/film/references/script-format.md):

  # Film title
  ## Scene 1 — Title
  **Narration:** text (paragraphs and bullet lists allowed)
  **On screen (0:00–0:35) — note:**
  1. **"trigger phrase"** — what appears and how it moves
  **Key facts:** ...
  ## Sources           (optional, ignored for scenes)
"""
import re

SCENE = re.compile(r'^##\s+Scene\s+(\d+)\s*[—–:\-]\s*(.+?)\s*$')
ONSCREEN = re.compile(r'^\*\*On screen\s*(?:\((\d+):(\d+)\s*[–-]\s*(\d+):(\d+)\))?\s*(?:[—–-]\s*(.*?))?:?\*\*:?\s*$', re.I)
BEAT = re.compile(r'^\s*(\d+)\.\s+(.*)$')
EXTRA = re.compile(r'^\*\*([^*]+?):\*\*\s*(.*)$')
CARD = re.compile(r'^\*\*Card:\*\*\s*(.*)$', re.I)
TITLE = re.compile(r'^\*\*Title:\*\*\s*(.*)$', re.I)
CARD_OBJECTS = ('bill', 'gold', 'barrel', 'institution', 'airliner', 'chip', 'ship', 'bond', 'coin', 'press', 'vault', 'factory', 'car', 'house', 'person')
CARD_MAX_WORDS = 14        # the chapter card is the chapter's first sentence, spoken over the card, so it must be short


def plain(t):
    t = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'[*_`]+', '', t)
    return re.sub(r'\s+', ' ', t).strip()


_STOP = {'the', 'a', 'an', 'of', 'to', 'and', 'how', 'in', 'is', 'on', 'for', 'with', 'uses', 'about'}


def slugify(t, n=4):
    w = [x for x in re.findall(r'[a-z0-9]+', t.lower()) if x not in _STOP]
    return '-'.join(w[:n]) or 'scene'


def _secs(m, i):
    return int(m.group(i)) * 60 + int(m.group(i + 1))


def parse(md):
    lines = md.splitlines()
    title = next((plain(l[2:]) for l in lines if l.startswith('# ')), 'Untitled film')
    scenes, cur = [], None
    for ln in lines:
        m = SCENE.match(ln)
        if m:
            cur = dict(n=int(m.group(1)), title=plain(m.group(2)), raw=[])
            scenes.append(cur)
            continue
        if ln.startswith('## ') and cur is not None:     # Sources etc. ends the scene run
            cur = None
        if cur is not None:
            cur['raw'].append(ln)
    out = []
    for s in scenes:
        out.append(_scene(s))
    return dict(title=title, scenes=out)


SOURCE = re.compile(r'^\s*[-*]\s+\[([^\]]+)\]\(([^)]+)\)\s*$')


def sources(md):
    """the `## Sources` section as [{group, items: [{name, note, url, domain}]}] — shown in the end card"""
    out, cur, on = [], None, False
    for ln in md.splitlines():
        if ln.startswith('## '):
            on = bool(re.match(r'^##\s+Sources\b', ln, re.I))
            continue
        if not on:
            continue
        g = re.match(r'^\*\*(.+?)\*\*\s*$', ln.strip())
        if g:
            cur = dict(group=plain(g.group(1)), items=[])
            out.append(cur)
            continue
        m = SOURCE.match(ln)
        if m:
            if cur is None:
                cur = dict(group='', items=[])
                out.append(cur)
            text, url = plain(m.group(1)), m.group(2).strip()
            parts = re.split(r'\s+[—–]\s+', text, maxsplit=1)
            name, note = parts[0], (parts[1] if len(parts) > 1 else '')
            dom = re.sub(r'^https?://(www\.)?', '', url).split('/')[0]
            cur['items'].append(dict(name=name.strip(), note=note.strip(), url=url, domain=dom))
    return [g for g in out if g['items']]


def _scene(s):
    narr, beats, extras, note, md_dur, mode, tail, card, title_card = [], [], {}, '', 0, None, [], None, None
    for ln in s['raw']:
        st = ln.strip()
        o = ONSCREEN.match(st)
        if o:
            mode = 'beats'
            if o.group(1) is not None:
                md_dur = max(0, _secs(o, 3) - _secs(o, 1))
            note = plain(o.group(5) or '')
            continue
        t_ = TITLE.match(st)
        if t_:                                           # optional concept title: the card shows it (heading + sum + picture) instead of the question
            title_card = _title(t_.group(1))
            continue
        c = CARD.match(st)
        if c:                                            # the chapter card line may sit anywhere inside the scene
            card = _card(c.group(1))
            continue
        if st.startswith('**Narration:**'):
            mode = 'narr'
            rest = st[len('**Narration:**'):]
            if rest.strip():
                narr.append(rest)
            continue
        if mode == 'narr':
            narr.append(re.sub(r'^(\d+\.|[-*])\s+', '', st))
        elif mode in ('beats', 'extra'):
            b = BEAT.match(ln) if mode == 'beats' else None
            e = EXTRA.match(st)
            if b:
                beats.append(_beat(int(b.group(1)), b.group(2)))
            elif e:
                mode = 'extra'
                extras[plain(e.group(1)).lower()] = plain(e.group(2))
            elif st and beats and mode == 'beats':
                beats[-1]['desc'] += ' ' + plain(st)        # wrapped beat text
            elif st:
                tail.append(st)
    narration = plain(' '.join(x for x in narr if x.strip()))
    if card and title_card:
        card.update(title_card)
    return dict(n=s['n'], slug='%02d-%s' % (s['n'], slugify(s['title'])), title=s['title'], narration=narration,
                md_dur=md_dur, note=note, card=card, beats=beats, extras=extras, extra_md='\n'.join(tail), raw='\n'.join(s['raw']).strip())


def _card(rest):
    """`"the question" | tags: 1944, GOLD | object: gold | de: "die Frage"` -> dict(text, tags, obj[, sub, sub_lang])
    A two-letter key (de, fr, ur …) is the same question in the film's second on-screen language (film.json "screen_lang"), drawn under it."""
    parts = [p.strip() for p in rest.split('|')]
    text = plain(parts[0]).strip('"“”\'')
    tags, obj, sub = [], '', None
    for p in parts[1:]:
        k, _, v = p.partition(':')
        if re.fullmatch(r'[a-z]{2}', k.strip()):
            sub = (k.strip(), plain(v).strip().strip('"“”\''))
        elif k.strip().lower() in ('tags', 'tag'):
            tags = [plain(t).strip() for t in v.split(',') if t.strip()]
        elif k.strip().lower() in ('object', 'obj', 'drawing'):
            obj = plain(v).strip().lower()
    out = dict(text=text, tags=tags, obj=obj)
    if sub and sub[1]:
        out.update(sub=sub[1], sub_lang=sub[0])
    return out


def _title(rest):
    """`"Factors" | de: "Teiler" | sum: "18 : 6 = 3"` -> dict(heading[, heading_sub, heading_lang][, sum])
    The chapter card then shows this concept heading, its second-language word and one worked sum (with the card's
    picture) instead of the question; the question is still spoken over it."""
    parts = [p.strip() for p in rest.split('|')]
    out = dict(heading=plain(parts[0]).strip('"“”\''))
    for p in parts[1:]:
        k, _, v = p.partition(':')
        k, v = k.strip().lower(), plain(v).strip().strip('"“”\'')
        if re.fullmatch(r'[a-z]{2}', k) and v:
            out.update(heading_sub=v, heading_lang=k)
        elif k == 'sum' and v:
            out['sum'] = v
    return out


def _beat(n, text):
    m = re.match(r'^\*\*(.+?)\*\*\s*[—–-]\s*(.*)$', text)
    if m:
        return dict(n=n, trigger=plain(m.group(1)).strip('"“”\''), desc=plain(m.group(2)))
    return dict(n=n, trigger='', desc=plain(text))


def validate(film):
    errs = []
    if not film['scenes']:
        errs.append('no "## Scene N — Title" sections found')
    seen = set()
    for s in film['scenes']:
        if s['n'] in seen:
            errs.append('scene %d: duplicate number' % s['n'])
        seen.add(s['n'])
        if len(s['narration'].split()) < 5:
            errs.append('scene %d (%s): no **Narration:** text' % (s['n'], s['title']))
        if not s['beats']:
            errs.append('scene %d (%s): no numbered beats under **On screen**' % (s['n'], s['title']))
        errs += ['scene %d (%s): %s' % (s['n'], s['title'], e) for e in card_errors(s)]
        for b in s['beats']:
            if b['trigger'] and not _in(b['trigger'], s['narration']):
                pass     # triggers are hints; authors fall back to a nearby phrase
    return errs


def _words(t):
    return [x.strip('.') for x in re.findall(r"[a-z0-9$%.']+", plain(t).lower().replace('\u2019', "'")) if x.strip('.')]


def card_errors(s):
    """the chapter card is required and is the chapter's FIRST sentence, word for word: the clear opening question or statement, spoken while the card is shown;
    the animation that follows answers it. Nothing else is on the card (tags are optional and not drawn)."""
    c = s.get('card')
    if not c:
        return ['no **Card:** line — every chapter opens with its question: **Card:** "the exact first sentence of the narration" | object: gold']
    errs = []
    w = _words(c['text'])
    if not w:
        return ['**Card:** has no question or statement text']
    from .tts import spans
    sp = spans(s['narration'])
    first = s['narration'][sp[0][0]:sp[0][1]] if sp else ''
    if ' '.join(w) != ' '.join(_words(first)):
        errs.append('the card must be the narration\'s FIRST sentence, word for word (it is spoken over the card): "%s"' % first.strip())
    if len(_words(first)) > CARD_MAX_WORDS:
        errs.append('the first sentence is %d words (max %d): the chapter opens with one short, clear question or statement' % (len(_words(first)), CARD_MAX_WORDS))
    if c['tags'] and (len(c['tags']) > 3 or any(len(t.split()) > 3 for t in c['tags'])):
        errs.append('card tags (optional, not drawn) are at most 3 of at most 3 words')
    if c['obj'] not in CARD_OBJECTS:
        errs.append('card object %r is not one of: %s' % (c['obj'], ', '.join(CARD_OBJECTS)))
    return errs


def _in(trig, narr):
    return plain(trig).lower().replace('…', '').strip(' .') in narr.lower()
