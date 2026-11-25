"""Translation workflow: `motion translate init|check LANG`.

The translation itself is written by Claude (the dub skill); this module makes it safe: it lists what must not change
(figures and names), and refuses a translation that changes a number, drops a name, merges/splits sentences or leaves
a scene untranslated. Sentence i of the translation is spoken where sentence i of the English is, so beats stay in sync.
"""
import json
import os
import re

from . import english, tts
import datetime

from .film import load_json, save_json, sha
from .social_prep import NUM

LOCALIZE = ['US', 'UK', 'America', 'American', 'Americans', 'Japan', 'Japanese', 'India', 'Pakistan', 'Pakistani', 'France', 'French', 'Russia', 'Russian',
            'Iran', 'Iranian', 'Ukraine', 'China', 'Chinese', 'Europe', 'European', 'Saudi Arabia', 'Gulf', 'Egypt', 'Germany', 'World War II', 'Treasury', 'Secretary of State', 'Secretary']
NOTES = ('keep = names/acronyms that must appear exactly as written in every translation (cities, people, organisations). '
         'english = English words that stay in English, in Latin letters, inside an Urdu translation (bitcoin, dollar, bank: the voice mispronounces them respelled in Urdu script). '
         'localize = may use the target language\'s usual name. Edit freely.')
NOT_NAMES = {'IOU', 'IOUs', 'I', 'OIL', 'ISSUE', 'CUT', 'FREEZE', 'FINE', 'AI'}
SCRIPTS = {'ur': re.compile(r'[؀-ۿ]'), 'de': re.compile(r'[A-Za-zÄÖÜäöüß]')}


CALQUES = load_json(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'calques.json')) or {}


def lang_dir(film, lang):
    return os.path.join(film.root, 'lang', lang)


def candidates(narrations):
    """capitalised names and acronyms inside sentences (first words are skipped unless acronyms)"""
    found = {}
    for narr in narrations:
        for a, b in tts.spans(narr):
            words = list(re.finditer(r"[A-Za-z][\w'’.-]*", narr[a:b]))
            i = 0
            while i < len(words):
                w = words[i].group(0).rstrip('.')
                caps = w[:1].isupper() and (i > 0 or (len(w) > 1 and w.isupper()))
                if caps:
                    j, name = i, [w]
                    while j + 1 < len(words):
                        nx = words[j + 1].group(0).rstrip('.')
                        if nx[:1].isupper() or (nx in ('of', 'de', "d'") and j + 2 < len(words) and words[j + 2].group(0)[:1].isupper()):
                            name.append(nx)
                            j += 1
                        else:
                            break
                    found[' '.join(name)] = found.get(' '.join(name), 0) + 1
                    i = j + 1
                else:
                    i += 1
    return found


def init(film, lang):
    d = lang_dir(film, lang)
    os.makedirs(d, exist_ok=True)
    scenes = film.scenes()
    narrs = [film.spec(s)['narration'] for s in scenes]
    gp = os.path.join(film.root, 'lang', 'glossary.json')
    if not os.path.exists(gp):
        cand = candidates(narrs)
        keep = sorted(n for n in cand if n not in LOCALIZE and n not in NOT_NAMES)
        save_json(gp, dict(keep=keep, localize=LOCALIZE, notes=NOTES))
    glossary = load_json(gp)
    if 'english' not in glossary:                                            # glossaries from before 1.10.0 gain the list
        glossary['english'] = english.seed(narrs)
        low = {w.lower() for w in glossary['english']}
        glossary['localize'] = [w for w in glossary.get('localize', []) if w.lower() not in low]
        glossary['notes'] = NOTES
        save_json(gp, glossary)
    src = {}
    for sc, narr in zip(scenes, narrs):
        sents = []
        for i, (a, b) in enumerate(tts.spans(narr)):
            t = narr[a:b]
            sents.append(dict(i=i + 1, text=t, numbers=[x.rstrip(',') for x in NUM.findall(t)], names=[n for n in glossary['keep'] if re.search(r'(?<![\w])' + re.escape(n) + r'(?![\w])', t)]))
        src[sc] = dict(title=film.spec(sc)['title'], sentences=sents)
    save_json(os.path.join(d, 'source.json'), dict(lang=lang, language=tts.LANG_DEFAULTS.get(lang, {}).get('name', lang), scenes=src))
    tp = os.path.join(d, 'translation.json')
    if not os.path.exists(tp):
        save_json(tp, dict(lang=lang, scenes={sc: [] for sc in scenes}))
    return d, glossary


def _count(tok, text):
    return len(re.findall(r'(?<![\d.,])' + re.escape(tok) + r'(?![\d]|[.,]\d)', text))


def check(film, lang):
    d = lang_dir(film, lang)
    src, tr = load_json(os.path.join(d, 'source.json')), load_json(os.path.join(d, 'translation.json'))
    if not src or not tr:
        raise SystemExit('run `motion translate init %s` first' % lang)
    errs, warns = [], []
    gl = load_json(os.path.join(film.root, 'lang', 'glossary.json')) or {}
    kept = gl.get('english', []) + gl.get('keep', [])
    for sc, s in src['scenes'].items():
        t = tr['scenes'].get(sc)
        if not t:
            errs.append('%s: not translated' % sc)
            continue
        if len(t) != len(s['sentences']):
            errs.append('%s: %d translated sentences, source has %d (keep a 1:1 sentence match so beats stay in sync)' % (sc, len(t), len(s['sentences'])))
            continue
        for sent, x in zip(s['sentences'], t):
            where = '%s #%d' % (sc, sent['i'])
            if not x.strip():
                errs.append(where + ': empty')
                continue
            if x.strip() == sent['text'].strip() and len(sent['text'].split()) > 2:      # a bare name ("Japan.") may legitimately be unchanged
                errs.append(where + ': identical to the English')
            for tok in sorted(set(sent['numbers'])):
                want, got = sent['numbers'].count(tok), _count(tok, x)
                if got < want:
                    errs.append('%s: figure "%s" must appear unchanged %d× (found %d)' % (where, tok, want, got))
            extra = sorted({n.rstrip(',') for n in NUM.findall(x) if n.rstrip(',') not in sent['numbers']})
            if extra:
                errs.append('%s: figures not in the English sentence: %s' % (where, ', '.join(extra)))
            for name in sent['names']:
                if name not in x:
                    errs.append('%s: name "%s" must stay exactly as written' % (where, name))
            errs.extend('%s: %s' % (where, e) for e in english.problems(lang, sent['text'], x, gl.get('english', [])))
            ratio = len(x) / max(1, len(sent['text']))
            if ratio > 1.7:
                warns.append('%s: %.1f× longer than the English — may not fit its slot' % (where, ratio))
            for cq in CALQUES.get(lang, []):
                if cq['pattern'] in x:
                    warns.append('%s: "%s" — %s%s' % (where, cq['pattern'], cq['why'], (' · say: ' + cq['say']) if cq.get('say') else ''))
            if len(x.split()) > 28 and len(x.split()) > 1.25 * len(sent['text'].split()):
                warns.append(where + ': %d words, longer than the English — a narrator breathes at ~25; tighten or split it' % len(x.split()))
            letters = re.findall(r'[^\W\d_]', english.strip(x, kept))                # kept English words and names are meant to be Latin
            if lang == 'ur' and letters and len(SCRIPTS['ur'].findall(x)) / len(letters) < 0.35:
                warns.append(where + ': mostly Latin letters for Urdu text')
            if lang == 'de' and len(re.findall(r'\b(?:the|and|of|is|was|they|with)\b', x)) > 2:
                warns.append(where + ': looks partly English')
    ok_, msg_ = review_state(film, lang)
    if not ok_:
        errs.append('review: ' + msg_)
    return errs, warns


def review_packet(film, lang):
    """two files for an INDEPENDENT reviewer: urdu-only (to back-translate without seeing the English) and side-by-side (to compare afterwards)"""
    d = lang_dir(film, lang)
    src, tr = load_json(os.path.join(d, 'source.json')), load_json(os.path.join(d, 'translation.json'))
    if not src or not tr:
        raise SystemExit('run `motion translate init %s` and write the translation first' % lang)
    out = os.path.join(d, 'review')
    os.makedirs(out, exist_ok=True)
    only, both = ['# %s translation — read this file ONLY (no English yet)\n' % src.get('language', lang)], ['# English | %s, side by side\n' % src.get('language', lang)]
    for sc, s in src['scenes'].items():
        only.append('\n## %s\n' % sc)
        both.append('\n## %s\n' % sc)
        for sent, x in zip(s['sentences'], tr['scenes'][sc]):
            only.append('%d. %s\n' % (sent['i'], x))
            both.append('%d. EN: %s\n   %s: %s\n' % (sent['i'], sent['text'], lang.upper(), x))
    open(os.path.join(out, 'target-only.md'), 'w', encoding='utf-8').write(''.join(only))
    open(os.path.join(out, 'side-by-side.md'), 'w', encoding='utf-8').write(''.join(both))
    return out


def review_state(film, lang):
    """(ok, message): the translation must have been reviewed and have no open major finding"""
    p = os.path.join(lang_dir(film, lang), 'review', 'findings.json')
    r = load_json(p)
    if not r:
        return False, 'not reviewed — run `motion translate review %s`, have an independent reviewer (not the translator) fill review/findings.json, then fix what it finds' % lang
    openmajor = [f for f in r.get('findings', []) if f.get('severity') == 'major' and f.get('status', 'open') == 'open']
    if openmajor:
        return False, '%d major review finding(s) still open (e.g. %s #%s: %s)' % (len(openmajor), openmajor[0].get('scene'), openmajor[0].get('i'), openmajor[0].get('issue', '')[:80])
    return True, 'reviewed by %s, %d finding(s) handled' % (r.get('reviewed_by', 'a reviewer'), len(r.get('findings', [])))


def translation_id(film, lang):
    """a short fingerprint of the translated sentences: the approval is for exactly this text"""
    tr = load_json(os.path.join(lang_dir(film, lang), 'translation.json')) or {}
    return sha(json.dumps(tr.get('scenes', {}), ensure_ascii=False, sort_keys=True))[:12]


def preview(film, lang):
    """lang/<lang>/preview.md: the target-language narration as it will be voiced, chapter by chapter, with the English under each sentence — for the USER to read and approve before any voice is made"""
    d = lang_dir(film, lang)
    src, tr = load_json(os.path.join(d, 'source.json')), load_json(os.path.join(d, 'translation.json'))
    if not src or not tr:
        raise SystemExit('run `motion translate init %s` and write the translation first' % lang)
    errs, warns = check(film, lang)
    if errs:
        raise SystemExit('the translation must pass `motion translate check %s` before it is shown for approval:\n  - %s' % (lang, '\n  - '.join(errs[:8])))
    language = src.get('language', lang)
    n = sum(len(v) for v in tr['scenes'].values())
    chars = sum(len(x) for v in tr['scenes'].values() for x in v)
    out = ['# %s narration — for your approval' % language, '',
           'Film: %s' % (film.cfg.get('title') or film.cfg.get('slug', '')), 'Translation id: `%s`  ·  %d sentences, %d characters (this is what the voice would be billed for)' % (translation_id(film, lang), n, chars), '',
           'Nothing has been voiced. Read it, tell me what to change, or approve it; only then is the voice made.', '']
    ctx = os.path.join(d, 'context.md')
    if os.path.exists(ctx):
        out += ['## How it was adapted for the %s audience' % language, '', open(ctx, encoding='utf-8').read().strip(), '']
    for sc, s_ in src['scenes'].items():
        out += ['## %s' % sc, '']
        for sent, x in zip(s_['sentences'], tr['scenes'][sc]):
            out += ['%d. %s' % (sent['i'], x), '   _EN: %s_' % sent['text'], '']
    p = os.path.join(d, 'preview.md')
    open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    return p, n, chars


def approval_state(film, lang):
    """(ok, message): the voice may only be made for a translation the user approved, unchanged since"""
    a = load_json(os.path.join(lang_dir(film, lang), 'approval.json'))
    if not a:
        return False, 'not approved yet — `motion translate preview %s`, show the text to the user, and only after they say yes: `motion translate approve %s`' % (lang, lang)
    if a.get('translation_id') != translation_id(film, lang):
        return False, 'the translation changed after it was approved (approved %s, now %s) — show it again: `motion translate preview %s`' % (a.get('translation_id'), translation_id(film, lang), lang)
    return True, 'approved %s' % a.get('approved_at', '')


def approve(film, lang):
    """record the user's approval of exactly the current translation (run ONLY after the user has said yes to the preview)"""
    errs, _ = check(film, lang)
    if errs:
        raise SystemExit('cannot approve: the translation does not pass `motion translate check %s`' % lang)
    if not os.path.exists(os.path.join(lang_dir(film, lang), 'preview.md')):
        raise SystemExit('nothing was shown yet: run `motion translate preview %s` and show it to the user first' % lang)
    a = dict(translation_id=translation_id(film, lang), approved_at=datetime.datetime.now().isoformat(timespec='seconds'), approved_by='user (confirmed in the conversation)')
    save_json(os.path.join(lang_dir(film, lang), 'approval.json'), a)
    return a
