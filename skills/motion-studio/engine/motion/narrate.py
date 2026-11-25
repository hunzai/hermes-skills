"""One narration for the whole film.

`motion narrate` voices every scene's sentences in one continuous pass (each sentence gets the previous and next
sentences as context, across scene boundaries), places them on the film timeline (lead + speech + tail per
scene, so scene n of the narration lines up exactly with scene n of the video), and writes ONE loudness-normalised
`<film>/narration.mp3` plus `<film>/narration.json` (per-scene durations and per-sentence times).
No per-scene audio is ever produced. Sentence audio is cached privately in <film>/.narration-cache so
re-running only pays for sentences that changed.
"""
import json
import math
import os
import re
import shutil
import subprocess

from . import tts
from .film import GLOBAL_VOICE, global_voice, save_json, sha
from .tts import duration

GAP = tts.GAP            # pause between sentences inside a scene
CACHE = '.narration-cache'


def cmd_voices(film_root, grep=''):
    for v in tts.list_voices(tts.api_key(film_root)):
        l = v.get('labels', {})
        langs = sorted({x.get('language') for x in (v.get('verified_languages') or []) if x.get('language')})
        row = '%s | %s | %s | %s | langs: %s' % (v['voice_id'], v['name'], v.get('category'), ' '.join(str(x) for x in (l.get('gender'), l.get('age'), l.get('accent'), l.get('descriptive'), l.get('use_case')) if x), ','.join(langs) or l.get('language') or '-')
        if grep.lower() in row.lower():
            print(row)


def cmd_use(voice, preset, lang=None, film=None):
    if lang:                                   # per-language voice for this film (film.json), e.g. German or Urdu
        film.cfg.setdefault('languages', {}).setdefault(lang, {}).update({k: v for k, v in (('voice', voice), ('preset', preset)) if v})
        save_json(film.cfg_path, film.cfg)
        print('%s narration voice for this film: %s' % (lang, film.cfg['languages'][lang]))
        return
    cur = global_voice()
    cur['voice'] = voice
    if preset:
        cur['preset'] = preset
    save_json(GLOBAL_VOICE, cur)
    print('default narration saved: voice %s, preset %s  (%s)' % (voice, cur.get('preset', 'tuned-spoken'), GLOBAL_VOICE))
    if film:                                   # run inside a film folder: that film uses it too (a film keeps the voice it was initialised with otherwise)
        film.cfg['voice'], film.cfg['preset'] = cur['voice'], cur.get('preset', film.cfg.get('preset'))
        save_json(film.cfg_path, film.cfg)
        print('this film now narrates with it too (%s)' % film.cfg_path)


def cmd_sample(film, voices, presets, chars):
    """short audition clips of the film's opening, kept apart in <film>/_voice-samples (never part of the film)"""
    key = tts.api_key(film.root)
    names = {v['voice_id']: re.sub(r'\W+', '_', v['name'].split(' - ')[0].split(' – ')[0]) for v in tts.list_voices(key)}
    text = film.spec(film.scenes()[0])['narration'][:chars]
    text = text[:text.rfind('.') + 1] or text
    for vid in voices:
        for pr in presets:
            out = os.path.join(film.root, '_voice-samples', '%s_%s.mp3' % (names.get(vid, vid), pr.replace('-', '_')))
            tts.synthesize(text, out, vid, pr, key)
            print('%-14s %-14s %5.1fs  %s' % (names.get(vid, vid), pr, duration(out), out))


def _plan(film, preset):
    """flatten the film into sentences: [(scene_idx, original char span, text sent to TTS)]"""
    P = tts.PRESETS[preset]
    scenes, flat = [], []
    for si, sc in enumerate(film.scenes()):
        spec = film.spec(sc)
        narr = spec['narration']
        said = tts.spoken(narr) if P['rewrite'] else narr
        orig, sp = tts.spans(narr), tts.spans(said)
        if len(orig) != len(sp):
            raise SystemExit('%s: speech rewrite changed the sentence count (%d vs %d)' % (sc, len(orig), len(sp)))
        scenes.append(dict(slug=sc, spec=spec, orig=orig, n=len(sp)))
        for (a, b), (x, y) in zip(orig, sp):
            flat.append(dict(scene=si, c0=a, c1=b, text=said[x:y]))
    return scenes, flat


def cmd_make(film, voice, preset, force, dry):
    voice = voice or film.cfg.get('voice')
    preset = preset or film.cfg.get('preset') or 'tuned-spoken'
    if not voice:
        raise SystemExit('no narration voice chosen: run `motion voice sample` then `motion voice use <voice-id>` (or pass --voice)')
    fps = film.cfg.get('fps', 24)
    scenes, flat = _plan(film, preset)
    texts = [tts.sentence_text(x['text'], preset) for x in flat]
    if tts.takes_breaks(preset):                      # the default: each scene is voiced as ONE continuous take, pauses inside it as <break> tags
        return _make_takes(film, voice, preset, force, dry, fps, scenes, flat, texts)
    print('note: %s cannot read <break> tags, so each sentence is voiced on its own and joined' % tts.PRESETS[preset]['model'])
    chars = sum(len(t) for t in texts)
    cache = os.path.join(film.root, CACHE)
    os.makedirs(cache, exist_ok=True)
    key, files, billed = None, [], 0
    for i, t in enumerate(texts):
        prev = ' '.join(texts[max(0, i - 2):i]) or None
        nxt = ' '.join(texts[i + 1:i + 3]) or None
        fp = os.path.join(cache, sha(t, voice, preset, tts.REWRITE_VERSION, prev, nxt) + '.mp3')
        files.append(fp)
        if os.path.exists(fp) and os.path.getsize(fp) < 2000:
            os.remove(fp)                            # truncated/empty cache entry from an interrupted run
        if force or not os.path.exists(fp):
            billed += len(t)
            if not dry:
                key = key or tts.api_key(film.root)
                tts.synth_sentence(t, fp, voice, preset, key, prev, nxt)
    if dry:
        print('%d sentences, %d characters in total; %d characters would be billed (the rest is cached)' % (len(texts), chars, billed))
        return
    # timeline per scene: pre-silence, the FIRST sentence (spoken over the chapter card), the card held `hold` s, then sentences 2..n (GAP between), then the closing pause.
    # `lead` stored in narration.json is where the animation starts = the card has gone; durations land on whole frames
    out_scenes, parts, t_film, k, no_marks = {}, [], 0.0, 0, 0
    tm = film.cfg.get('timing') or {}
    gap, hold = tm.get('gap_s', GAP), tm.get('hold_s', 0.5)
    for sc in scenes:
        spec = sc['spec']
        pre, tail = spec.get('lead', 0.4), spec.get('tail', 2.0)
        carded = bool(spec.get('card'))
        sents, t, lead = [], pre, pre
        for j in range(sc['n']):
            d = tts.exact_duration(files[k + j])
            mk = tts.word_marks(spec['narration'][flat[k + j]['c0']:flat[k + j]['c1']], files[k + j])
            if mk is None:
                no_marks += 1
            sents.append(dict(c0=flat[k + j]['c0'], c1=flat[k + j]['c1'], t0=round(t, 3), t1=round(t + d, 3), f=files[k + j], **({'m': mk} if mk else {})))
            if j == 0 and carded:
                lead = t + d + hold                      # the animation starts here; sentence 2 is spoken from here
                t = lead
            else:
                t += d + (gap if j < sc['n'] - 1 else 0)
        speech_end = sents[-1]['t1']
        dur = math.ceil((speech_end + tail) * fps - 1e-6) / fps
        out_scenes[sc['slug']] = dict(n=spec['n'], start=round(t_film, 4), dur=round(dur, 4), lead=round(lead, 3), speech_end=round(speech_end, 3), spoken_card=carded,
                                      text_hash=sha(spec['narration']), sentences=[{kk: v for kk, v in s.items() if kk != 'f'} for s in sents])
        parts.append(('sil', pre))
        for j, s in enumerate(sents):
            parts.append(('mp3', s['f']))
            if j == 0 and carded and len(sents) > 1:
                parts.append(('sil', sents[1]['t0'] - s['t1']))
            elif j < len(sents) - 1:
                parts.append(('sil', gap))
        parts.append(('sil', dur - speech_end))
        t_film += dur
        k += sc['n']
    _mix(parts, os.path.join(film.root, 'narration.mp3'))
    save_json(os.path.join(film.root, 'narration.json'), dict(voice=voice, preset=preset, fps=fps, rewrite_version=tts.REWRITE_VERSION, total=round(t_film, 4), cues='word' if not no_marks else 'sentence', scenes=out_scenes))
    if no_marks:
        print('cues: %d of %d sentences have no word timing (voiced before word timing was recorded) — their cues are placed by character position; `motion narrate --force` re-voices them for word-exact cues' % (no_marks, len(files)))
    else:
        print('cues: word-exact (every sentence has its word timing)')
    print('narration.mp3  %.1fs  %d scenes, %d sentences, %d chars billed (%d cached)  [%s]' % (t_film, len(scenes), len(texts), billed, chars - billed, preset))


TAKE_VERSION = 1   # bump when the take text/placement changes so cached takes are re-voiced
HEAD, FADE_IN, TAIL_KEEP, FADE_OUT = 0.06, 0.03, 0.25, 0.2   # seconds kept before the first word / after the last, and their fades
HUSH_AFTER, HUSH_BEFORE, HUSH_MIN = 0.15, 0.08, 0.4           # inside a pause: fade the take out this long after a sentence, back in before the next; only pauses longer than HUSH_MIN


def _make_takes(film, voice, preset, force, dry, fps, scenes, flat, texts):
    """one ElevenLabs request per scene: the voice reads the whole chapter in one breath, so nothing is stitched mid-chapter.
    The card hold and the gaps between sentences are <break> tags inside the take (the voice's own room tone, never digital
    silence); character timing from /with-timestamps places every sentence and word. The take's own lead-in silence is cut,
    its end is kept for TAIL_KEEP s and faded, so no word is chopped."""
    tm = film.cfg.get('timing') or {}
    gap, hold = tm.get('gap_s', GAP), tm.get('hold_s', 0.5)
    takes, k = [], 0
    for sc in scenes:
        ts = texts[k:k + sc['n']]
        carded = bool(sc['spec'].get('card'))
        body = ts[0]
        for j in range(1, len(ts)):
            body += tts.brk(hold if (j == 1 and carded) else gap) + ts[j]
        takes.append(dict(sc=sc, ts=ts, text=body, carded=carded, k=k))
        k += sc['n']
    cache = os.path.join(film.root, CACHE)
    os.makedirs(cache, exist_ok=True)
    key, billed = None, 0
    for i, tk in enumerate(takes):
        prev = takes[i - 1]['ts'][-1] if i else None             # the neighbouring chapters' sentences keep the tone continuous across chapters
        nxt = takes[i + 1]['ts'][0] if i + 1 < len(takes) else None
        tk['f'] = os.path.join(cache, 'take-' + sha(tk['text'], voice, preset, tts.REWRITE_VERSION, TAKE_VERSION, prev, nxt) + '.mp3')
        if os.path.exists(tk['f']) and os.path.getsize(tk['f']) < 2000:
            os.remove(tk['f'])
        if force or not os.path.exists(tk['f']):
            billed += len(tk['text'])
            if not dry:
                key = key or tts.api_key(film.root)
                tts.synth_sentence(tk['text'], tk['f'], voice, preset, key, prev, nxt)
    chars = sum(len(t['text']) for t in takes)
    if dry:
        print('%d chapters voiced as %d continuous takes (%d sentences), %d characters in total; %d would be billed (the rest is cached)' % (len(takes), len(takes), len(texts), chars, billed))
        return
    out_scenes, parts, t_film = {}, [], 0.0
    for tk in takes:
        sc, spec = tk['sc'], tk['sc']['spec']
        pre, tail = spec.get('lead', 0.4), spec.get('tail', 2.0)
        a = json.load(open(tts.align_path(tk['f'])))
        chars_, st, en = a['characters'], a['start'], a['end']
        said, pos, spans = ''.join(chars_), 0, []
        for t in tk['ts']:
            i = said.find(t.strip(), pos)
            if i < 0:
                raise SystemExit('%s: the voiced take does not contain the sentence %r — re-run `motion narrate --force`' % (sc['slug'], t[:60]))
            j = i + len(t.strip()) - 1
            spans.append((i, j)); pos = j + 1
        cut0 = max(0.0, st[spans[0][0]] - HEAD)                  # the take's own silence before the first word is cut
        take_len = tts.exact_duration(tk['f'])
        cut1 = min(take_len, en[spans[-1][1]] + TAIL_KEEP)
        sents = []
        for q, (i, j) in enumerate(spans):
            fl = flat[tk['k'] + q]
            orig = spec['narration'][fl['c0']:fl['c1']]
            s0, s1 = st[i], en[j]
            sents.append(dict(c0=fl['c0'], c1=fl['c1'], t0=round(pre + s0 - cut0, 3), t1=round(pre + s1 - cut0, 3),
                              m=tts.marks_from_alignment(orig, chars_[i:j + 1], st[i:j + 1], en[i:j + 1], s0)))
        lead = sents[1]['t0'] - 0.05 if (tk['carded'] and len(sents) > 1) else pre
        speech_end = sents[-1]['t1']
        dur = math.ceil((speech_end + tail) * fps - 1e-6) / fps
        placed = cut1 - cut0
        hush = [(sp_[1] + HUSH_AFTER - cut0, st[nx[0]] - HUSH_BEFORE - cut0) for sp_, nx in zip([(st[i], en[j]) for i, j in spans], spans[1:])
                if st[nx[0]] - HUSH_BEFORE - (sp_[1] + HUSH_AFTER) >= HUSH_MIN]     # the <break> pauses: ElevenLabs may leave breaths or noises there
        out_scenes[sc['slug']] = dict(n=spec['n'], start=round(t_film, 4), dur=round(dur, 4), lead=round(lead, 3), speech_end=round(speech_end, 3), spoken_card=tk['carded'],
                                      take=True, text_hash=sha(spec['narration']), sentences=sents)
        parts += [('sil', pre), ('take', tk['f'], cut0, cut1, hush), ('sil', dur - pre - placed)]
        t_film += dur
    _mix(parts, os.path.join(film.root, 'narration.mp3'))
    save_json(os.path.join(film.root, 'narration.json'), dict(voice=voice, preset=preset, fps=fps, rewrite_version=tts.REWRITE_VERSION, take_version=TAKE_VERSION, total=round(t_film, 4), cues='word', scenes=out_scenes))
    print('cues: word-exact (every sentence has its word timing)')
    print('narration.mp3  %.1fs  %d chapters as %d continuous takes, %d sentences, %d chars billed (%d cached)  [%s]' % (t_film, len(takes), len(takes), len(texts), billed, chars - billed, preset))


def _mix(parts, out, total=None):
    """one ffmpeg pass: decode every sentence, insert exact silences, join, loudness-normalise, encode once"""
    ins, graph, labels = [], [], []
    tempo_of = lambda part: part[2]
    for i, (kind, v, *_rest) in enumerate(parts):
        if kind == 'take':                           # a scene's continuous take: cut to its speech, short fades so no edge clicks
            ins += ['-i', v]
            idx = len(ins) // 2 - 1
            c0, c1, hush = parts[i][2], parts[i][3], parts[i][4]
            g = '*'.join("(1-clip(min((t-%.3f)/0.08,(%.3f-t)/0.05),0,1))" % (a, b) for a, b in hush)        # silent inside each pause, 80 ms out / 50 ms in
            gate = (",volume='%s':eval=frame" % g) if hush else ''
            graph.append('[%d:a]atrim=%.4f:%.4f,asetpts=N/SR/TB,aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono%s,afade=t=in:d=%.3f,afade=t=out:st=%.4f:d=%.3f[p%d]'
                         % (idx, c0, c1, gate, FADE_IN, max(0, c1 - c0 - FADE_OUT), FADE_OUT, i))
        elif kind == 'mp3':
            ins += ['-i', v]
            idx = len(ins) // 2 - 1
            tempo = ('atempo=%.4f,' % tempo_of(parts[i])) if len(parts[i]) > 2 and abs(parts[i][2] - 1) > 1e-3 else ''
            graph.append('[%d:a]%saresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono[p%d]' % (idx, tempo, i))
        else:
            graph.append('anullsrc=r=44100:cl=mono,atrim=0:%.4f,asetpts=N/SR/TB[p%d]' % (max(v, 0.001), i))
        labels.append('[p%d]' % i)
    # join once into lossless audio, then ONE fixed gain to -16 LUFS (peaks kept under -1.5 dB): a dynamic loudnorm would lift
    # every breath and pause, which is heard as breathing and pumping between sentences
    fg = ';'.join(graph) + ';' + ''.join(labels) + 'concat=n=%d:v=0:a=1,aresample=44100%s[o]' % (len(parts), (',atrim=0:%.4f' % total) if total else '')
    open(out + '.graph', 'w').write(fg)
    raw = out + '.raw.wav'
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex_script', out + '.graph', '-map', '[o]', '-ar', '44100', '-ac', '1', '-c:a', 'pcm_s16le', raw], capture_output=True, text=True)
    os.remove(out + '.graph')
    if r.returncode:
        raise SystemExit('ffmpeg failed mixing the narration:\n' + r.stderr[-1200:])
    m = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    li = re.findall(r'I:\s+(-?[\d.]+) LUFS', m)
    if not li:
        raise SystemExit('could not measure the narration loudness:\n' + m[-600:])
    gain = -16.0 - float(li[-1])                     # fixed gain; the limiter only catches the few peaks above -1.5 dB, it never lifts quiet parts
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-af', 'volume=%.2fdB,alimiter=limit=0.84:attack=5:release=50:level=disabled' % gain, '-ar', '44100', '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '192k', out], capture_output=True, text=True)
    os.remove(raw)
    if r.returncode:
        raise SystemExit('ffmpeg failed encoding the narration:\n' + r.stderr[-1200:])
