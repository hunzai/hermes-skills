#!/usr/bin/env python3
"""Grammar gate for one chapter (G17): every sentence the learner SEES must be correct English and correct German.

usage: check_grammar.py <chapter-dir>                 run the checks (also run by check_chapter.py)
       check_grammar.py <chapter-dir> --write-brief   write german-native.md: the English sentences for the native-German writer
                                                      (+ the sentences the learner writes that are not printed: one per line in answers-extra.txt)
       check_grammar.py <chapter-dir> --write-audit   write grammar-audit.md (every sentence, for the independent reviewer)

It reads read.tex, exercises.tex and theme.tex (the \\W subject, \\V verb, \\R rest of each row, EN cell and DE cell) and FAILS when:
  - SUBJECT-VERB: a subject and its verb disagree, in ANY cell, also in word prompts and scrambled words
    (he have, she have, I is, we likes, er haben, du haben, wir ist ...). A wrong sentence is never shown, not even as input.
  - PAIR: the English and the German of one row are not the same sentence (person, number, verb)
  - ARTICLE: a / an used wrongly (a apple, an book)
  - SENTENCE: a full sentence does not start with a capital letter
  - SCRAMBLE: a word-order task (words separated by \\ ) gives the answer away: a capital letter on the first word, or German word
    order that is already a correct sentence (verb in 2nd place: "Sterne mag sie" is correct German, so there are two right answers)
  - BLANK: a verb gap with more than one correct answer (She ___ songs: likes AND has) and no (lemma) hint under it; a German
    "sie/Sie" subject with a verb gap (hat or haben?)
  - HINT: the English and German verb lists of a hint do not cover the same persons (Nimm: habe/hat has no hast, haben)
  - NEW STRUCTURE: a question word, do/does, not or can is used but neither the previous chapter's read.pdf nor the guide's
    "## New structures" section has it (never use a structure the learner was not taught)
  - NATIVE GERMAN (G18): the German is not a word-by-word translation. Every complete German sentence must be the one a separate
    native-German pass (fresh agent that saw only the English + the picture/context) wrote in german-native.md; German that
    differs, a missing row, a known English-pattern calque (Ich bin kalt, Ich mag spielen, Ich bin 12), a wrong gender (ein Zelt / einen
    Zelt, am S-Bahn, zur Koffer), a noun written small. An idiom that is NOT the same words (Mir ist kalt) is marked in the note column.
  - AUDIT: grammar-audit.md is missing, is out of date (the sentences changed after the review), or still has a verdict that is not "ok"
Sentences you have checked by hand and accept can be listed, one per line, in grammar-ok.txt of the chapter folder.
"""
import hashlib, os, re, subprocess, sys

P = ['1s', '2', '3s', '1p', '3p']            # persons used to compare EN and DE
# ---------- verb tables: lemma -> (EN forms for P, DE forms for 1s 2s 3s 1p 2p 3p) ----------
PAIRS = {  # EN lemma: (DE lemma, EN 1s,2,3s,1p,3p, DE 1s,2s,3s,1p,2p,3p)
    'be':   ('sein',   ['am', 'are', 'is', 'are', 'are'],       ['bin', 'bist', 'ist', 'sind', 'seid', 'sind']),
    'have': ('haben',  ['have', 'have', 'has', 'have', 'have'], ['habe', 'hast', 'hat', 'haben', 'habt', 'haben']),
    'like': ('mögen',  None,                                    ['mag', 'magst', 'mag', 'mögen', 'mögt', 'mögen']),
    'see':  ('sehen',  None,                                    ['sehe', 'siehst', 'sieht', 'sehen', 'seht', 'sehen']),
    'eat':  ('essen',  None,                                    ['esse', 'isst', 'isst', 'essen', 'esst', 'essen']),
    'read': ('lesen',  None,                                    ['lese', 'liest', 'liest', 'lesen', 'lest', 'lesen']),
    'go':   ('gehen',  ['go', 'go', 'goes', 'go', 'go'],        None),
    'want': ('wollen', None,                                    ['will', 'willst', 'will', 'wollen', 'wollt', 'wollen']),
    'can':  ('können', ['can'] * 5,                             ['kann', 'kannst', 'kann', 'können', 'könnt', 'können']),
    'fly':  ('fliegen', ['fly', 'fly', 'flies', 'fly', 'fly'],  None),
    'drive': ('fahren', None,                                   ['fahre', 'fährst', 'fährt', 'fahren', 'fahrt', 'fahren']),
    'sleep': ('schlafen', None,                                 ['schlafe', 'schläfst', 'schläft', 'schlafen', 'schlaft', 'schlafen']),
    'wear': ('tragen', None,                                    ['trage', 'trägst', 'trägt', 'tragen', 'tragt', 'tragen']),
    'run':  ('laufen', None,                                    ['laufe', 'läufst', 'läuft', 'laufen', 'lauft', 'laufen']),
    'play': ('spielen', None, None), 'live': ('wohnen', None, None), 'drink': ('trinken', None, None),
    'write': ('schreiben', None, None), 'love': ('lieben', None, None), 'need': ('brauchen', None, None),
    'build': ('bauen', None, None), 'sing': ('singen', None, None), 'hear': ('hören', None, None),
    'come': ('kommen', None, None), 'make': ('machen', None, None), 'draw': ('zeichnen', None, None),
    'paint': ('malen', None, None), 'work': ('arbeiten', None, None), 'learn': ('lernen', None, None),
}
MODALS = {'can', 'will', 'must', 'should', 'would', 'could', 'may'}
S_NOT_PLURAL = {'bus', 'gas', 'news', 'mars', 'paris', 'lens', 'chess', 'glass', 'class'}


def en_forms(lemma, forms):
    if forms: return forms
    s = lemma + ('es' if re.search(r'(s|sh|ch|x|z)$', lemma) else 's')
    return [lemma, lemma, s, lemma, lemma]


def de_forms(lemma, forms):
    if forms: return forms
    stem = lemma[:-2] if lemma.endswith('en') else lemma[:-1]
    e = 'e' if re.search(r'[dt]$', stem) else ''
    second = stem + 't' if re.search(r'[sßzx]$', stem) else stem + e + 'st'
    return [stem + 'e', second, stem + e + 't', lemma, stem + e + 't', lemma]


EN_FORM, DE_FORM = {}, {}                    # form -> {(lemma, persons)}
for _l, (_dl, _ef, _df) in PAIRS.items():
    ef, df = en_forms(_l, _ef), de_forms(_dl, _df)
    for i, f in enumerate(ef): EN_FORM.setdefault(f, {}).setdefault(_l, set()).add(P[i])
    for i, f in enumerate(df):  # DE persons: 1s 2s 3s 1p 2p 3p -> P
        DE_FORM.setdefault(f, {}).setdefault(_dl, set()).add(('1s', '2s', '3s', '1p', '2p', '3p')[i])
DE2EN = {v[0]: k for k, v in PAIRS.items()}
DE_P2P = {'1s': '1s', '2s': '2', '3s': '3s', '1p': '1p', '2p': '2', '3p': '3p'}
EN_SUBJ = {'i': '1s', 'you': '2', 'he': '3s', 'she': '3s', 'it': '3s', 'we': '1p', 'they': '3p'}
DE_SUBJ = {'ich': {'1s'}, 'du': {'2s'}, 'er': {'3s'}, 'es': {'3s'}, 'sie': {'3s', '3p'}, 'wir': {'1p'}, 'ihr': {'2p'}}
LEAK_EN = {'i', 'you', 'he', 'she', 'it', 'we', 'they', 'the', 'a', 'an', 'my', 'your', 'his', 'her', 'our', 'their'}
LEAK_DE = {'ich', 'du', 'er', 'sie', 'es', 'wir', 'ihr', 'der', 'die', 'das', 'ein', 'eine', 'mein', 'dein', 'sein', 'ihr', 'unser'}
STRUCT_EN = {'do', 'does', "don't", "doesn't", 'not', 'can', 'will', 'what', 'where', 'who', 'when', 'why', 'how', 'which'}
PREP = {'at', 'in', 'on', 'under', 'with', 'near', 'behind', 'in front of', 'from', 'to', 'am', 'im', 'auf', 'an', 'bei', 'unter', 'mit',
        'vor', 'hinter', 'neben', 'von', 'zu', 'aus', 'nach'}


CALQUES = [   # (regex on a German sentence, what is wrong, the native German way)
    (r'\b(ich|du|wir|ihr|er|sie) (bin|bist|sind|seid|ist) (kalt|warm|heiß)\b', 'feelings of temperature are not "sein + adjective"', 'Mir ist kalt / Mir ist warm / Ihm ist heiß'),
    (r'\b(ich|du|wir|ihr|er|sie) (bin|bist|sind|seid|ist) (\d+|elf|zwölf|dreizehn|vierzehn)\b(?! Jahre)', 'age', 'Ich bin zwölf Jahre alt'),
    (r'\b(ich|du|wir|ihr|er|sie) (habe|hast|haben|habt|hat) (\d+|elf|zwölf|dreizehn|vierzehn) Jahre', 'age with "haben" is French/Spanish', 'Ich bin zwölf Jahre alt'),
    (r'\b(mag|magst|mögen|mögt) (zu )?[a-zäöüß]+en\b(?! und)', '"mögen + verb" is not German for "I like playing"', 'Ich spiele gern Fußball'),
    (r'\b(gehe|gehst|geht|gehen) zu [a-zäöüß]+en\b', '"go to + verb"', 'Ich gehe schlafen'),
    (r'\bzu (die|das) (Schule|Park|Strand|Bett)\b|\bin die Schule\b', 'wrong preposition + article', 'zur Schule / in die Schule gehen (Bewegung) / in der Schule (Ort)'),
    (r'\bin (Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag)\b', 'days take "am"', 'am Montag'),
    (r'\b(was ist dein Name|wie ist dein Name|wie bist du)\b', 'translated word by word', 'Wie heißt du? / Wie geht es dir?'),
    (r'\bich bin (gut|schlecht|fein|okay)\b', 'how one is: "I am fine"', 'Mir geht es gut / Es geht mir gut'),
    (r'\bich (habe|bin) (ein|eine|einen) (Hunger|Durst|Angst)\b', 'no article', 'Ich habe Hunger / Durst / Angst'),
    (r'\bhaben (eine gute Zeit|ein Frühstück|ein Bad|einen Spaziergang)\b|\bhabe (eine gute Zeit|ein Frühstück|ein Bad)\b', '"have a good time / breakfast / a bath"', 'Spaß haben / frühstücken / baden / spazieren gehen'),
    (r'\bes macht Sinn\b', 'calque', 'Das ergibt Sinn'),
]
SEPARABLE = {'auf', 'an', 'aus', 'ab', 'ein', 'mit', 'zu', 'fern', 'los', 'vor'}
ACC_VERBS = {'haben', 'mögen', 'sehen', 'brauchen', 'lieben', 'essen', 'trinken', 'lesen', 'tragen', 'schreiben', 'bauen', 'malen', 'zeichnen', 'hören', 'machen'}
ART_OK = {'m': {'der', 'den', 'dem', 'ein', 'einen', 'einem', 'kein', 'keinen'}, 'f': {'die', 'der', 'eine', 'einer', 'keine'},
          'n': {'das', 'dem', 'ein', 'einem', 'kein', 'keinem'}, 'p': {'die', 'den', 'keine', 'keinen'}}


def complete(t): return bool(t) and '___' not in t and t.rstrip()[-1:] in '.?!'


def key_of(t): return re.sub(r'\s*\([^)]*\)\s*$', '', t).strip()


def norm(t): return re.sub(r'\s+', ' ', t.replace('\u00a0', ' ')).strip()


def load_bank(ch):
    """german-native.md rows: | # | English | context | Deutsch | back-translation | nouns | note |  ->  {english: dict}"""
    f = os.path.join(ch, 'german-native.md')
    if not os.path.exists(f): return None
    txt = read_text(f)
    bank = {'_writer': (re.search(r'^Writer:\s*(\S.*)$', txt, re.M) or [None, ''])[1].strip(), '_rows': {}}
    for l in txt.splitlines():
        if re.match(r'\|\s*\d+\s*\|', l):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            if len(c) >= 7: bank['_rows'][norm(c[1])] = {'de': norm(c[3]), 'back': c[4], 'nouns': c[5], 'note': c[6]}
    return bank


def noun_genders(bank):
    g = {}
    for r in bank['_rows'].values():
        for m in re.finditer(r'\b(der|die|das)\s+([A-ZÄÖÜ][\wäöüß-]*)(\s*\(Pl\.?\))?', r['nouns']):
            g[m.group(2)] = 'p' if m.group(3) else {'der': 'm', 'die': 'f', 'das': 'n'}[m.group(1)]
    return g


# ---------- reading the tex ----------
def read_text(path):
    with open(path, encoding='utf-8') as f: return f.read()


def group(s, i):
    """s[i] == '{': return (content, index after the closing brace)."""
    d, j = 0, i
    while j < len(s):
        c = s[j]
        if c == '\\': j += 2; continue
        if c == '{': d += 1
        elif c == '}':
            d -= 1
            if d == 0: return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def calls(src, need):
    """All calls of the macros in need ({name: number of groups}); returns [(name, [groups])]."""
    code = '\n'.join(re.sub(r'(?<!\\)%.*', '', l) for l in src.splitlines())
    out = []
    for m in re.finditer(r'\\([A-Za-z]+)(?![A-Za-z])', code):
        n = m.group(1)
        if n not in need: continue
        i, g = m.end(), []
        while len(g) < need[n]:
            while i < len(code) and code[i] in ' \t': i += 1
            if i >= len(code) or code[i] != '{': break
            t, i = group(code, i); g.append(t)
        if len(g) == need[n]: out.append((n, g))
    return out


def cell(t):
    """Parse one table cell into items [(kind, text)], kind in W V R B(lank) H(int) T(ext) S(eparator) D(ot)."""
    items, i = [], 0
    while i < len(t):
        c = t[i]
        if c == '\\':
            m = re.match(r'\\([A-Za-z]+)', t[i:])
            if m:
                n, i = m.group(1), i + m.end()
                if n == 'Tm' and i < len(t) and t[i] == '{':
                    g, i = group(t, i); items.append(('R', g.strip())); continue
                if n in ('W', 'Wb', 'V', 'Vb', 'R', 'Rb', 'hintt') and i < len(t) and t[i] == '{':
                    g, i = group(t, i); items.append(({'W': 'W', 'Wb': 'W', 'V': 'V', 'Vb': 'V', 'R': 'R', 'Rb': 'R', 'hintt': 'H'}[n], g.strip())); continue
                if n == 'wla' and i < len(t) and t[i] == '{':
                    _, i = group(t, i); g, i = group(t, i); items.extend(cell(g) or []); continue
                if n == 'wl' and i < len(t) and t[i] == '{':
                    _, i = group(t, i); items.append(('B', '')); continue
                if n in ('guide', 'guidea'): return None
                continue
            if i + 1 < len(t) and t[i + 1] == ' ': items.append(('S', '')); i += 2; continue
            i += 2; continue
        if c in '{}': i += 1; continue
        if c == '·': items.append(('D', '')); i += 1; continue
        j = i
        while j < len(t) and t[j] not in '\\{}·': j += 1
        s = t[i:j]
        if s.strip(): items.append(('T', s.strip()))
        i = j
    return items


def text_of(items):
    out = []
    for k, v in items or []:
        out.append('___' if k == 'B' else '' if k in ('S', 'D') else v)
    return re.sub(r'\s+([.,?!])', r'\1', ' '.join(x for x in out if x)).strip()


def parts(items):
    w = ' '.join(v for k, v in items if k == 'W'); v = ' '.join(v for k, v in items if k == 'V'); r = ' '.join(v for k, v in items if k == 'R')
    return w, v, r


# ---------- person logic ----------
def en_subject(w, verbform):
    """persons the English subject may have (a set)."""
    k = w.lower().strip()
    if k in EN_SUBJ: return {EN_SUBJ[k]}
    last = re.sub(r'[^a-z]', '', k.split()[-1]) if k.split() else ''
    plural = bool(last) and last.endswith('s') and not re.search(r'(ss|us|is)$', last) and last not in S_NOT_PLURAL
    if re.match(r'(the )?(two|three|four|many|all)\b', k): plural = True
    return {'3p'} if plural else {'3s'}


def de_subject(w):
    k = w.lower().strip()
    if k in DE_SUBJ: return set(DE_SUBJ[k])
    return {'3s', '3p'}


def check_cell(items, lang, ctx, fails):
    """subject-verb agreement of one cell; returns (persons set, lemma) or None."""
    w, v, r = parts(items)
    if lang == 'de':                    # separable verb (stehe ... auf): the first verb part agrees with the subject
        vs = [x for k, x in items if k == 'V']
        if len(vs) == 2 and vs[1].lower() in SEPARABLE: v = vs[0]
    if not v or not w: return None
    vl = v.lower()
    if lang == 'en':
        if vl in MODALS: return None
        subj = en_subject(w, vl)
        table = EN_FORM.get(vl)
        if table is None:                      # a verb not in the table: regular rule on its form
            third = vl.endswith('s') and not vl.endswith('ss')
            persons = {'3s'} if third else {'1s', '2', '1p', '3p'}
            table = {None: persons}
        ok = any(subj & ps for ps in table.values())
        if not ok:
            fails.append('SUBJECT-VERB: "%s %s" in %s: English subject "%s" does not take "%s"' % (w, v, ctx, w, v))
            return None
        lemma = next((l for l, ps in table.items() if subj & ps), None)
        return {p for p in subj if any(p in ps for ps in table.values())}, lemma
    subj = de_subject(w)
    table = DE_FORM.get(v) or DE_FORM.get(vl)
    if table is None:
        t = vl
        persons = {'1s'} if t.endswith('e') else {'2s'} if t.endswith('st') else {'3s', '2p'} if t.endswith('t') else {'1p', '3p'} if t.endswith('en') else set()
        table = {None: persons}
    ok = any(subj & ps for ps in table.values())
    if not ok:
        fails.append('SUBJECT-VERB: "%s %s" in %s: German subject "%s" does not take "%s"' % (w, v, ctx, w, v))
        return None
    lemma = next((l for l, ps in table.items() if subj & ps), None)
    return {p for p in subj if any(p in ps for ps in table.values())}, lemma


def article_check(items, ctx, fails):
    for k, v in items or []:
        for m in re.finditer(r'\b(a|an)\s+([A-Za-z]+)', v if k in 'WR' else ''):
            art, nxt = m.group(1).lower(), m.group(2).lower()
            vowel = nxt[0] in 'aeiou' and not re.match(r'(uni|use|one|eu)', nxt)
            vowel = vowel or re.match(r'(hour|honest|heir)', nxt) is not None
            if art == 'a' and vowel: fails.append('ARTICLE: "%s %s" in %s: write "an %s"' % (m.group(1), m.group(2), ctx, m.group(2)))
            if art == 'an' and not vowel: fails.append('ARTICLE: "%s %s" in %s: write "a %s"' % (m.group(1), m.group(2), ctx, m.group(2)))


# ---------- the whole chapter ----------
NEED = {'srow': 4, 'row': 4, 'rowt': 4, 'rowline': 2, 'themesent': 2, 'concept': 9, 'hint': 2}


def load(ch):
    src = {n: read_text(os.path.join(ch, n + '.tex')) for n in ('read', 'exercises', 'theme') if os.path.exists(os.path.join(ch, n + '.tex'))}
    rows = []   # (file, macro, en_items, de_items)
    hints = []
    for n in ('read', 'exercises'):
        for name, g in calls(src.get(n, ''), NEED):
            if name == 'hint': hints.append((n, g[0], g[1])); continue
            if name == 'concept':
                en = cell(' '.join(g[3:6])); de = cell(' '.join(g[6:9]))
                rows.append((n, 'concept', en, de)); continue
            rows.append((n, name, cell(g[-2]), cell(g[-1])))
    mr = re.search(r'\\useroles\{([^}]*)\}', src.get('theme', ''))
    roles = [x.strip() for x in mr.group(1).split(',')] if mr else []
    md = re.search(r'\\themeorderde\{([^}]*)\}', src.get('theme', ''))
    roles_de = [x.strip() for x in md.group(1).split(',')] if md else roles
    for en, de in re.findall(r'\\themesent\{([^}]*)\}\{([^}]*)\}', src.get('theme', '')):
        e, d = [x.strip() for x in en.split(',')], [x.strip() for x in de.split(',')]
        if 'who' in roles and 'verb' in roles and len(e) == len(roles) and len(d) == len(roles):
            def build(parts, order):     # items in the order the sentence is printed
                return [({'who': 'W', 'verb': 'V'}.get(role, 'R'), part) for role, part in zip(order, parts)]
            rows.append(('theme', 'themesent', build(e, roles), build(d, roles_de)))
    return src, rows, hints


def sentences(rows):
    seen, out = set(), []
    for n, m, en, de in rows:
        if en is None or de is None: continue
        a, b = text_of(en), text_of(de)
        if not (a.replace('___', '').strip(' .') or b.replace('___', '').strip(' .')) or (a, b) in seen: continue
        seen.add((a, b)); out.append((a, b))
    return out


def sentence_hash(sents): return hashlib.sha1('\n'.join('%s|%s' % s for s in sents).encode('utf-8')).hexdigest()[:12]


def pdf_words(path):
    if not os.path.exists(path): return set()
    t = subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True).stdout
    return set(w.lower() for w in re.findall(r"[A-Za-z']+", t))


def hint_persons(tokens, lang):
    cov = {}
    for t in tokens:
        tb = EN_FORM.get(t.lower()) if lang == 'en' else DE_FORM.get(t.lower())
        if tb is None: return None
        for lemma, ps in tb.items():
            key = lemma if lang == 'en' else DE2EN.get(lemma, lemma)
            for p in ps: cov.setdefault(key, set()).add(p if lang == 'en' else DE_P2P[p])
    return cov


def run(ch):
    fails, warns = [], []
    src, rows, hints = load(ch)
    okf = os.path.join(ch, 'grammar-ok.txt')
    accepted = set(l.strip() for l in read_text(okf).splitlines()) if os.path.exists(okf) else set()
    name = os.path.basename(ch)
    en_words = set()
    bank = load_bank(ch)
    genders = noun_genders(bank) if bank else {}
    bank_de = {r['de'] for r in bank['_rows'].values()} if bank else set()
    missing_native, changed = [], set()
    file_lemmas = {}
    for n, he, hd in hints:
        toks = [t.strip() for t in re.split(r'\s*(?:·|/|,|\\ )\s*', re.sub(r'^[^:]*:\s*', '', he.replace('\\ ', ' · '))) if t.strip()]
        cov = hint_persons(toks, 'en') if len(toks) >= 2 else None
        if cov: file_lemmas.setdefault(n, set()).update(cov)
    for n, macro, en, de in rows:
        ctx = '%s.tex %s' % (n, macro)
        if en is None or de is None: continue
        article_check(en, ctx, fails)
        a, b = text_of(en), text_of(de)
        if a in accepted or b in accepted: continue
        # native German: the printed German is the one the native pass wrote
        note = ''
        if bank is not None:
            ka, kb = norm(key_of(a)), norm(key_of(b))
            row = bank['_rows'].get(ka) if complete(ka) else None
            if row is not None and row['de'] == '?': row = None
            if complete(ka) and row is None: missing_native.append(ka)
            elif row is not None:
                note = row['note'].strip('- ').strip()
                if row['note'].lower().startswith('change') and ka not in changed: changed.add(ka); fails.append('NATIVE: the native-German pass says the English "%s" should change (%s): change the English, ask the pass again' % (ka, row['note'][:140]))
                if complete(kb) and norm(b) != row['de'] and kb != row['de']:
                    fails.append('NATIVE: %s: the English "%s" is printed with the German "%s", but the native-German pass wrote "%s"; use the native sentence (a different structure is fine and wanted: German is not translated word by word)' % (ctx, ka, kb, row['de']))
            elif complete(kb) and not complete(ka) and kb not in bank_de:
                missing_native.append(kb)
        b_ = b[:1].lower() + b[1:]
        for pat, why, fix in CALQUES:
            if re.search(pat, b_): fails.append('NATIVE: %s "%s": %s (word-by-word from English). Native: %s' % (ctx, b, why, fix))
        for nn_, gg in genders.items():
            if re.search(r'(?<![A-Za-zÄÖÜäöüß])%s(?![A-Za-zÄÖÜäöüß])' % re.escape(nn_.lower()), b) and nn_.lower() != nn_:
                fails.append('NATIVE: %s "%s": the noun "%s" is a German noun and is written with a capital letter, also in a scramble' % (ctx, b, nn_))
            for m in re.finditer(r'\b(am|im|zum|vom|beim|zur|ein|eine|einen|einem|einer|der|die|das|den|dem)\s+%s\b' % re.escape(nn_), b):
                w = m.group(1)
                if w in ('am', 'im', 'zum', 'vom', 'beim') and gg in ('f', 'p'): fails.append('NATIVE: %s "%s": "%s %s" - %s is %s (am/im/zum are for der/das nouns)' % (ctx, b, w, nn_, nn_, 'feminine' if gg == 'f' else 'plural'))
                elif w == 'zur' and gg in ('m', 'n'): fails.append('NATIVE: %s "%s": "zur %s" - %s is %s: zum' % (ctx, b, nn_, nn_, 'masculine' if gg == 'm' else 'neuter'))
                elif w not in ('am', 'im', 'zum', 'vom', 'beim', 'zur') and w not in ART_OK[gg]: fails.append('NATIVE: %s "%s": "%s %s" has the wrong article for the gender of %s (%s)' % (ctx, b, w, nn_, nn_, {'m': 'der', 'f': 'die', 'n': 'das', 'p': 'die (plural)'}[gg]))
        ce = check_cell(en, 'en', '%s "%s"' % (ctx, a), fails)
        cd = check_cell(de, 'de', '%s "%s"' % (ctx, b), fails)
        # pair: same person and the same verb
        if ce and cd:
            pe, le = ce; pd, ld = cd
            want = set()
            for p in pe: want |= {'1s': {'1s'}, '2': {'2s', '2p', '3p'}, '3s': {'3s'}, '1p': {'1p'}, '3p': {'3p'}}[p]
            if not (want & pd) and not note: fails.append('PAIR: %s "%s" / "%s": the English and the German are not the same person or number' % (ctx, a, b))
            if le and ld and le in PAIRS and ld != PAIRS[le][0] and not note:
                fails.append('PAIR: %s "%s" / "%s": the verb of the English (%s) is not the verb of the German (%s)' % (ctx, a, b, le, ld))
        # sentence starts with a capital
        for items, txt in ((en, a), (de, b)):
            if txt.endswith('.') and not any(k in ('S', 'D') for k, _ in items) and txt[:1].isalpha() and txt[:1].islower():
                fails.append('SENTENCE: %s "%s" is a sentence and must start with a capital letter' % (ctx, txt))
        # scramble: words separated by \
        for lang, items, txt in (('en', en, a), ('de', de, b)):
            if sum(1 for k, _ in items if k == 'S') >= 2:
                toks = [(k, v) for k, v in items if k in 'WVR']
                for _, tv in toks:
                    lead = tv.split()[0] if tv.split() else ''
                    if lead[:1].isupper() and lead.lower() in (LEAK_EN if lang == 'en' else LEAK_DE) and lead != 'I':
                        fails.append('SCRAMBLE: %s "%s": the scrambled word "%s" has a capital letter, which shows where the sentence starts; write it small (only I and names keep a capital)' % (ctx, txt, lead))
                        break
                seq = [(k, v) for k, v in items if k in 'WVRT']
                if len(seq) >= 3 and seq[0][0] == 'T' and seq[0][1].lower() in ('where', 'wo', 'what', 'was') and seq[-1][0] == 'V':
                    fails.append('SCRAMBLE: %s "%s": question word + subject + verb last is already a correct clause (where my towel is); change the order' % (ctx, txt))
                if lang == 'de' and len(toks) >= 3:
                    pos = [i for i, (k, _) in enumerate(toks) if k == 'V']
                    if pos and pos[0] == 1:
                        fails.append('SCRAMBLE: %s "%s": German with the verb in 2nd place is already a correct sentence, so there are two right answers; move the verb to the end' % (ctx, txt))
        # verb gap: one correct answer
        if n != 'theme' and macro in ('row', 'rowt'):
            for lang, items, txt in (('en', en, a), ('de', de, b)):
                w, v, r = parts(items)
                if w and not v and any(k == 'B' for k, _ in items):
                    if lang == 'de' and w.lower() == 'sie':
                        fails.append('BLANK: %s "%s": "Sie ___" can be hat or haben, two right answers; use er/es/wir/du/ich, or a name, or give the verb' % (ctx, txt))
                    if lang == 'en' and len(file_lemmas.get(n, ())) != 1 and not any(k == 'H' for k, _ in items) and not re.search(r'\([a-z]+\)', txt):
                        first = r.lower().split()[0] if r.split() else ''
                        if first not in PREP:
                            fails.append('BLANK: %s "%s": the gap fits more than one verb (She ___ songs: likes or has); put the verb in brackets under it, e.g. (like), or choose a rest that only one verb takes (at the gate)' % (ctx, txt))
        if genders and cd is not None:
            wd, vd, rd = parts(de)
            m = re.match(r'(ein|eine|einen|der|die|das|den)\s+([A-ZÄÖÜ][\wäöüß-]*)', rd)
            lemma_d = cd[1] if cd else None
            if m and lemma_d in ACC_VERBS and genders.get(m.group(2)) == 'm' and m.group(1) in ('ein', 'der'):
                fails.append('NATIVE: %s "%s": after "%s" the masculine object takes the accusative: %s %s' % (ctx, b, vd, 'einen' if m.group(1) == 'ein' else 'den', m.group(2)))
        en_words |= set(re.findall(r"[a-z']+", a.lower()))
    if bank is None:
        fails.append('NATIVE: no german-native.md: German is written by a separate native-German pass, never translated by the builder word by word: run  check_grammar.py %s --write-brief  and give german-native.md to a fresh agent (see references/german-native.md)' % name)
    else:
        if not re.match(r'\S{3,}', bank['_writer']) or bank['_writer'].startswith('?'):
            fails.append('NATIVE: german-native.md has no "Writer:" line (who wrote the German: a fresh native-German pass, not the builder)')
        if missing_native:
            fails.append('NATIVE: %d printed sentence(s) have no row in german-native.md, so nobody wrote them natively, for example: "%s"; add them (--write-brief again) and let the native pass write the German' % (len(missing_native), missing_native[0]))
    # hints: the EN and DE verb lists cover the same persons
    for n, he, hd in hints:
        te = [t for t in re.split(r'\s*(?:·|/|,|\\ )\s*', re.sub(r'^[^:]*:\s*', '', he.replace('\\ ', ' · '))) if t.strip()]
        td = [t for t in re.split(r'\s*(?:·|/|,|\\ )\s*', re.sub(r'^[^:]*:\s*', '', hd.replace('\\ ', ' · '))) if t.strip()]
        te, td = [t.strip() for t in te], [t.strip() for t in td]
        if len(te) < 2 or len(td) < 2: continue
        ce, cd = hint_persons(te, 'en'), hint_persons(td, 'de')
        if ce is None or cd is None: continue
        for lemma in sorted(set(ce) | set(cd)):
            if ce.get(lemma, set()) != cd.get(lemma, set()):
                miss = sorted((ce.get(lemma, set()) ^ cd.get(lemma, set())))
                fails.append('HINT: %s.tex hint "%s" / "%s": the English and the German lists do not cover the same persons for "%s" (differ at %s); list every form the exercise needs, in both languages' % (n, he, hd, lemma, ', '.join(miss)))
    # structures that must have been taught
    m = re.match(r'ch(\d+)-', name)
    course = os.path.dirname(ch)
    taught = set()
    if m and int(m.group(1)) > 1:
        prev = sorted(d for d in os.listdir(course) if d.startswith('ch%02d-' % (int(m.group(1)) - 1)))
        if prev: taught = pdf_words(os.path.join(course, prev[0], 'read.pdf'))
    gf = os.path.join(ch, name + '.md')
    if os.path.exists(gf):
        g = read_text(gf)
        g = re.sub(r'<!--.*?-->', '', g, flags=re.S)
        mb = re.search(r'^##\s+New structures\s*$(.*?)(?=^##\s|\Z)', g, re.S | re.M)
        if mb: taught |= set(re.findall(r"[a-z']+", mb.group(1).lower()))
    used = sorted((STRUCT_EN & en_words) - taught)
    if used:
        fails.append('NEW STRUCTURE: %s used in the sentences but not taught: the previous chapter\'s read.pdf does not have it and %s.md has no "## New structures" section naming it (teach it first in read.pdf, then name it in the guide)' % (', '.join('"%s"' % x for x in used), name))
    # independent review
    sents = sentences(rows)
    af = os.path.join(ch, 'grammar-audit.md')
    if not os.path.exists(af):
        fails.append('AUDIT: no grammar-audit.md: run  check_grammar.py %s --write-audit , then let an independent reviewer (a fresh agent that sees only that file) fill every verdict with "ok" or the problem' % name)
    else:
        a = read_text(af)
        mh = re.search(r'sentences-hash:\s*([0-9a-f]+)', a)
        if not mh or mh.group(1) != sentence_hash(sents): fails.append('AUDIT: grammar-audit.md is out of date (the sentences changed after the review): write it again and have it reviewed again')
        bad = [l for l in a.splitlines() if re.match(r'\|\s*\d+\s*\|', l) and any(c.strip().lower() not in ('ok',) for c in l.split('|')[4:8])]
        if bad: fails.append('AUDIT: grammar-audit.md has %d sentence(s) whose verdict is not "ok", for example: %s' % (len(bad), bad[0].strip()[:110]))
        if not re.search(r'^Reviewer:\s*\S{3,}', a, re.M): fails.append('AUDIT: grammar-audit.md has no "Reviewer:" line naming who reviewed it (an independent reviewer, not the builder)')
    return fails, warns, sents


def write_brief(ch):
    src, rows, hints = load(ch)
    seen, out_rows = set(), []
    for name, g in calls(src.get('read', '') + '\n' + src.get('exercises', ''), NEED):
        if name in ('hint', 'themesent', 'concept'): continue
        pic = g[1] if name != 'rowline' else ''
        c = cell(g[-2]) or []
        t = norm(key_of(text_of(c)))
        if complete(t) and t not in seen: seen.add(t); out_rows.append((t, pic))
    for n, m, en, de in rows:
        if m == 'themesent':
            t = norm(' '.join(v for k, v in en))
            t = t[:1].upper() + t[1:] + '.'
            if t not in seen: seen.add(t); out_rows.append((t, 'theme table'))
    for n, m, en, de in rows:
        if m in ('concept',):
            t = norm(text_of(en))
            t = t[:1].upper() + t[1:] + ('' if t[-1:] in '.?' else '.')
            if t and t not in seen: seen.add(t); out_rows.append((t, 'concept picture'))
    ex = os.path.join(ch, 'answers-extra.txt')   # sentences the learner WRITES (answers of gaps and lines) that are not printed
    if os.path.exists(ex):
        for l in read_text(ex).splitlines():
            t = norm(l)
            if t and t not in seen: seen.add(t); out_rows.append((t, 'answer the learner writes'))
    out = ['# German written natively — %s' % os.path.basename(ch), '',
           'For the native-German writer (a fresh agent that sees ONLY this file; never the tex, never a draft German). The learner is a school pupil',
           'in Germany; this is for printed worksheets. For every English sentence write the German a native parent would',
           'SAY in that situation: start from the meaning and the picture, not from the English words. Do NOT translate word by word.',
           'The German may have a different structure, other words or another preposition than the English: that is wanted (`I am cold` →',
           '`Mir ist kalt`; `I am 12` → `Ich bin zwölf Jahre alt`; `I like playing football` → `Ich spiele gern Fußball`; `on the S-Bahn` →',
           '`in der S-Bahn`). Keep it simple (present tense, short), correct (verb 2nd place, gender and case, noun capitals, du), natural.',
           'Columns: Deutsch · back-translation (your literal English of YOUR German, so the reviewer sees the meaning is kept) · nouns',
           'with article and gender (`der Koffer`, `das Zelt`, `die S-Bahn`, `die Lieder (Pl.)`) · note (write `idiom: …` when the German is',
           'not the same structure as the English; otherwise `-`). If the English cannot be said naturally in German, write `CHANGE: …` and',
           'a better English sentence in the note. Fill the Writer line at the end with `independent native-German pass, fresh context, <date>`.', '',
           '| # | English | picture / context | Deutsch | back-translation | nouns (article, gender) | note |', '|---|---|---|---|---|---|---|']
    old = load_bank(ch) or {'_rows': {}, '_writer': ''}
    new = 0
    for i, (t, pic) in enumerate(out_rows, 1):
        r = old['_rows'].get(t)
        if r and r['de'] != '?': out.append('| %d | %s | %s | %s | %s | %s | %s |' % (i, t, pic or '-', r['de'], r['back'], r['nouns'], r['note']))
        else: out.append('| %d | %s | %s | ? | ? | ? | ? |' % (i, t, pic or '-')); new += 1
    out += ['', 'Writer: %s' % (old['_writer'] if old['_writer'] and not new else '?'), '']
    open(os.path.join(ch, 'german-native.md'), 'w', encoding='utf-8').write('\n'.join(out))
    print('wrote german-native.md: %d English sentences, %d still to be written by the native-German pass (rows already written are kept)' % (len(out_rows), new))


def write_audit(ch):
    src, rows, hints = load(ch)
    sents = sentences(rows)
    ctx = {}
    for name, g in calls(src.get('read', '') + '\n' + src.get('exercises', ''), NEED):
        if name in ('srow', 'row', 'rowt'):
            a, b = text_of(cell(g[-2]) or []), text_of(cell(g[-1]) or [])
            ctx.setdefault((a, b), 'picture: ' + g[1] if g[1] else 'item')
        elif name in ('rowline',): ctx.setdefault((text_of(cell(g[-2]) or []), text_of(cell(g[-1]) or [])), 'writing line')
        elif name == 'concept':
            a, b = text_of(cell(' '.join(g[3:6])) or []), text_of(cell(' '.join(g[6:9])) or [])
            ctx.setdefault((a, b), 'caption under pictures (words, not a sentence)')
    for n, m, en, de in rows:
        if m == 'themesent': ctx.setdefault((text_of(en), text_of(de)), 'theme table row (columns, not a sentence)')
    out = ['# Grammar audit — %s' % os.path.basename(ch), '',
           'sentences-hash: %s' % sentence_hash(sents), '',
           'Independent review. For EVERY row write `ok` in the four verdict columns, or the problem in words.',
           '1 English correct (spelling, verb form, article, word order, capital) · 2 German correct (incl. gender and case of the nouns, capital letters)',
           '3 same sentence in both languages (person, number, verb, meaning) · 4 true and natural, every structure in it was taught, and a gap or',
           'a prompt has the right answer(s): a blank is shown as ___ and the picture / context column says what is printed next to it (the picture',
           'decides a gap); translation rows and the learner\'s own writing have many right answers by design, judge only the printed side.', '',
           '| # | English | Deutsch | EN | DE | same | natural | context |', '|---|---|---|---|---|---|---|---|']
    kept = {}                      # verdicts already given for a sentence that did not change are kept
    af = os.path.join(ch, 'grammar-audit.md')
    if os.path.exists(af):
        for l in read_text(af).splitlines():
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            if re.match(r'\|\s*\d+\s*\|', l) and len(c) >= 7 and all(v.lower() == 'ok' for v in c[3:7]): kept[(c[1], c[2])] = c[3:7]
    new = 0
    for i, (a, b) in enumerate(sents, 1):
        v = kept.get((a, b), ['?'] * 4); new += v[0] == '?'
        out.append('| %d | %s | %s | %s | %s |' % (i, a, b, ' | '.join(v), ctx.get((a, b), '')))
    out += ['', 'Reviewer: %s' % ('?' if new else (re.search(r'^Reviewer:\s*(\S.*)$', read_text(af), re.M) or [0, '?'])[1] if os.path.exists(af) else '?'), '']
    open(os.path.join(ch, 'grammar-audit.md'), 'w', encoding='utf-8').write('\n'.join(out))
    print('wrote grammar-audit.md with %d sentences, %d still to be reviewed (hash %s); verdicts of unchanged sentences are kept' % (len(sents), new, sentence_hash(sents)))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if len(a) != 1: sys.exit(__doc__)
    ch = os.path.abspath(a[0])
    if '--write-audit' in sys.argv: write_audit(ch); sys.exit(0)
    if '--write-brief' in sys.argv: write_brief(ch); sys.exit(0)
    f, w, s = run(ch)
    for x in w: print('WARN ', x)
    for x in f: print('FAIL ', x)
    if not f: print('PASS  grammar: %d sentences checked' % len(s))
    sys.exit(1 if f else 0)
