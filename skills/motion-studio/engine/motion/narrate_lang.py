"""`motion narrate --lang L`: the translated narration as ONE audio track on the existing film timeline.

Translated sentence i starts where English sentence i started (so beats stay in sync); if the translation runs long it
pushes the following sentences, and if a whole scene would overflow its slot it is sped up (atempo, max 1.2x) rather than
lengthening the scene. Scenes never change length, so the same silent video fits every language.
"""
import math
import os
import re

from . import numwords, tts
from .film import load_json, save_json, sha
from .narrate import CACHE, _mix
from .dub import lang_dir

MAX_TEMPO = 1.2
END_PAD = 0.35


def lang_cfg(film, lang):
    d = dict(tts.LANG_DEFAULTS.get(lang, {}))
    d.update((film.cfg.get('languages') or {}).get(lang, {}))
    if not d.get('voice'):
        raise SystemExit('no voice for language %r — run `motion voice use <voice-id> --lang %s`' % (lang, lang))
    d.setdefault('preset', 'multilingual-narration')
    d.setdefault('numbers', 'words')
    return d


def speakable(text, lang, mode):
    """the string sent to the voice; the written text (subtitles) keeps its digits"""
    if mode == 'words':
        return numwords.speak_numbers(text, lang)
    if lang == 'de':
        return re.sub(r'(?<=\d)\.(?=\d)', ',', text).replace('%', ' Prozent')
    if lang == 'ur':
        return text.replace('%', ' فیصد')
    return text


def sample(film, lang, text, voice=None, preset=None, numbers=None):
    """one translated sentence voiced exactly as `narrate --lang` would (voice, model, number words) — to listen before paying for the track"""
    cfg = lang_cfg(film, lang)
    voice, preset, numbers = voice or cfg['voice'], preset or cfg['preset'], numbers or cfg['numbers']
    said = speakable(text, lang, numbers)
    out = os.path.join(film.root, '_voice-samples', '%s_%s.mp3' % (lang, sha(lang, said, voice, preset)[:10]))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tts.synth_sentence(said, out, voice, preset, tts.api_key(film.root))
    print('%s  %.1fs  [voice %s, %s, %d chars billed]\n  sent to the voice: %s' % (out, tts.exact_duration(out), voice, preset, len(said), said))
    return out


def schedule(durs, starts, lead, limit, card_first=None):
    """start time for every sentence, as close to its English start as the scene allows.

    card_first: the second of the scene's first sentence when it is spoken over the chapter card (starts[0] stays where the English starts it; the answering sentences begin at `lead`).
    Returns (starts, durations, tempo). A sentence never starts before the previous one ends,
    and the last one ends by `limit`; if the speech cannot fit at normal speed the tempo is
    raised just enough (None starts when even that is impossible)."""
    n, gap = len(durs), tts.GAP
    t0 = card_first if card_first is not None else lead
    need = sum(durs) / max(0.1, limit - t0 - gap * (n - 1))
    tempo = 1.0 if need <= 1.0 else need * 1.002
    d = [x / tempo for x in durs]
    lat = [0.0] * n
    nxt = limit
    for j in range(n - 1, -1, -1):
        lat[j] = nxt - d[j]
        nxt = lat[j] - gap
    placed, t = [], t0
    for j in range(n):
        s = max(t, min(starts[j], lat[j]))
        if card_first is not None and j == 1:
            s = max(s, lead)                               # the answering animation has started: sentence 2 is not spoken over the card
        placed.append(s)
        t = s + d[j] + gap
    if placed[-1] + d[-1] > limit + 1e-6:
        return None, None, tempo
    return placed, d, tempo


def make(film, lang, voice, preset, numbers, force, dry, max_tempo=None):
    max_tempo = max_tempo or lang_cfg(film, lang).get('max_tempo') or MAX_TEMPO
    cfg = lang_cfg(film, lang)
    voice, preset, numbers = voice or cfg['voice'], preset or cfg['preset'], numbers or cfg['numbers']
    tr = load_json(os.path.join(lang_dir(film, lang), 'translation.json'))
    nj = load_json(os.path.join(film.root, 'narration.json'))
    if not nj:
        raise SystemExit('narrate the English film first (`motion narrate`): the translated audio is placed on its timeline')
    from .dub import check, approval_state
    errs, _ = check(film, lang)
    if errs:
        raise SystemExit('translation problems (run `motion translate check %s`):\n  - %s' % (lang, '\n  - '.join(errs[:8])))
    ok_, msg_ = approval_state(film, lang)
    if not ok_ and not dry:
        raise SystemExit('the %s text has not been approved: %s\n(nothing was voiced or billed)' % (lang, msg_))
    if not ok_:
        print('note: %s — `motion narrate --lang %s` will refuse until then' % (msg_, lang))
    scenes = list(nj['scenes'].items())
    flat = [(slug, j, t) for slug, _ in scenes for j, t in enumerate(tr['scenes'][slug])]
    texts = [speakable(t, lang, numbers) for _, _, t in flat]
    cache = os.path.join(film.root, CACHE)
    os.makedirs(cache, exist_ok=True)
    key, files, billed = None, [], 0
    for i, t in enumerate(texts):
        prev, nxt = ' '.join(texts[max(0, i - 2):i]) or None, ' '.join(texts[i + 1:i + 3]) or None
        fp = os.path.join(cache, sha(lang, t, voice, preset, tts.REWRITE_VERSION, prev, nxt) + '.mp3')
        files.append(fp)
        if os.path.exists(fp) and os.path.getsize(fp) < 2000:
            os.remove(fp)
        if force or not os.path.exists(fp):
            billed += len(t)
            if not dry:
                key = key or tts.api_key(film.root)
                tts.synth_sentence(t, fp, voice, preset, key, prev, nxt)
    if dry:
        print('%s: %d sentences, %d characters would be billed (the rest is cached)  [voice %s, %s, numbers %s]' % (lang, len(texts), billed, voice, preset, numbers))
        return
    parts, out_scenes, k, problems, cursor = [], {}, 0, [], 0.0
    for slug, sc in scenes:
        n = len(tr['scenes'][slug])
        durs = [tts.exact_duration(files[k + j]) for j in range(n)]
        starts = [s['t0'] for s in sc['sentences']]
        limit = sc['dur'] - END_PAD
        placed, d, tempo = schedule(durs, starts, sc['lead'], limit, starts[0] if sc.get('spoken_card') else None)
        if placed is None or tempo > max_tempo:
            problems.append('%s: needs %.2f× speed to fit (max %.2f×) — shorten the translation or lengthen the scene' % (slug, tempo, max_tempo))
            k += n
            continue
        if tempo > 1.0:
            print('  %s sped up %.2f× to fit' % (slug, tempo))
        sents = []
        for j in range(n):
            t0 = sc['start'] + placed[j]
            if t0 > cursor + 0.0005:
                parts.append(('sil', t0 - cursor))
            parts.append(('mp3', files[k + j], tempo))
            cursor = t0 + d[j]
            sents.append(dict(text=tr['scenes'][slug][j], t0=round(placed[j], 3), t1=round(placed[j] + d[j], 3)))
        out_scenes[slug] = dict(start=sc['start'], dur=sc['dur'], tempo=round(tempo, 3), sentences=sents)
        k += n
    if problems:
        raise SystemExit('cannot fit:\n  - ' + '\n  - '.join(problems))
    if nj['total'] > cursor:
        parts.append(('sil', nj['total'] - cursor))
    _mix(parts, os.path.join(film.root, 'narration.%s.mp3' % lang), nj['total'])
    save_json(os.path.join(film.root, 'narration.%s.json' % lang), dict(lang=lang, voice=voice, preset=preset, numbers=numbers, total=nj['total'], scenes=out_scenes))
    print('narration.%s.mp3  %.1fs  %d sentences, %d chars billed (%d cached)  [%s, numbers as %s]' % (lang, nj['total'], len(texts), billed, sum(map(len, texts)) - billed, preset, numbers))
    from . import intro
    if intro.style_of(film.cfg):
        f_ = intro.refresh_full(film.root, 'narration.%s.mp3' % lang)
        if f_:
            print('  + %s (delayed by the intro, matches film-full.mp4; the combined video is film-with-audio.<lang>.mp4)' % os.path.basename(f_))
    from . import layout
    for path, status in layout.publish(film):
        if status == 'new':
            print('  final: %s  (copied in)' % os.path.relpath(path))


def write_srt(film, lang):
    nj = load_json(os.path.join(film.root, 'narration.%s.json' % lang))
    def ts(t):
        t = max(0.0, t)
        return '%02d:%02d:%02d,%03d' % (t // 3600, t % 3600 // 60, t % 60, round((t % 1) * 1000) % 1000)
    out, n = [], 0
    for sc in nj['scenes'].values():
        for s in sc['sentences']:
            words, lines, cur = s['text'].split(), [], ''
            for w in words:
                if cur and len(cur) + 1 + len(w) > 42:
                    lines.append(cur)
                    cur = w
                else:
                    cur = (cur + ' ' + w).strip()
            lines.append(cur)
            n += 1
            out.append('%d\n%s --> %s\n%s\n' % (n, ts(sc['start'] + s['t0']), ts(sc['start'] + s['t1']), '\n'.join(lines[:3])))
    p = os.path.join(film.root, 'film.%s.srt' % lang)
    open(p, 'w', encoding='utf-8').write('\n'.join(out))
    return p
