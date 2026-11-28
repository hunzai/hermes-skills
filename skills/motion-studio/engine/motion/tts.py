"""ElevenLabs text-to-speech with named presets.

Presets exist because narration quality depends on voice_settings, the model and the text itself, none of
which a plain 'text in, mp3 out' call controls. Docs: elevenlabs.io/docs/api-reference/text-to-speech/convert
(voice_settings.stability/style/speed, previous_text/next_text) and the TTS best-practices page.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

API = 'https://api.elevenlabs.io/v1'
_V2 = dict(stability=0.3, similarity_boost=0.75, style=0.35, use_speaker_boost=True, speed=1.05)
PRESETS = {
    # docs: lower stability = broader emotional range; speed 0.7-1.2; style amplifies the speaker
    'tuned': dict(model='eleven_multilingual_v2', settings=_V2, rewrite=False, chunk=False, tags=False),
    # + speech-friendly text, one request per sentence (previous_text/next_text keep continuity), 0.3 s gaps
    'tuned-spoken': dict(model='eleven_multilingual_v2', settings=_V2, rewrite=True, chunk=True, tags=False),
    # v3 audio tags; Professional Voice Clones are "not fully optimized for v3" per the docs
    'v3-expressive': dict(model='eleven_v3', settings=dict(stability=0.0, similarity_boost=0.75, style=0.0, use_speaker_boost=True, speed=1.0), rewrite=True, chunk=False, tags=True),
}
# clear, unhurried delivery for explainers (the tuned presets run at speed 1.05 with low stability, which reads fast): speed 0.7-1.2 per the docs; higher stability = steadier, less theatrical
PRESETS['clear'] = dict(model='eleven_multilingual_v2', settings=dict(stability=0.55, similarity_boost=0.8, style=0.1, use_speaker_boost=True, speed=0.92), rewrite=True, chunk=True, tags=False)
PRESETS['clear-slow'] = dict(model='eleven_multilingual_v2', settings=dict(stability=0.6, similarity_boost=0.8, style=0.05, use_speaker_boost=True, speed=0.85), rewrite=True, chunk=True, tags=False)
GAP = 0.3
# per-language narration (the English presets above rewrite English text; these are for translated text, which narrate_lang prepares)
PRESETS['multilingual-narration'] = dict(model='eleven_multilingual_v2', settings=dict(stability=0.45, similarity_boost=0.75, style=0.15, use_speaker_boost=True, speed=1.0), rewrite=False, chunk=True, tags=False)
PRESETS['v3-narration'] = dict(model='eleven_v3', settings=dict(stability=0.5, similarity_boost=0.75, style=0.0, use_speaker_boost=True, speed=1.0), rewrite=False, chunk=True, tags=False)
PRESETS['v4-narration'] = dict(model='eleven_v4', settings=dict(stability=0.5, similarity_boost=0.75, style=0.0, use_speaker_boost=True, speed=1.0), rewrite=False, chunk=True, tags=False)   # eleven_v4 on /v1/text-to-speech (tested 2026-10-09 with German and Urdu): 90+ languages incl. Urdu; the default for Urdu
# defaults per language: eleven_multilingual_v2 covers German but not Urdu; only eleven_v3 lists Urdu (ElevenLabs model table)
LANG_DEFAULTS = {
    'de': dict(voice='tqsaTjde7edL1GHtFchL', preset='multilingual-narration', numbers='words', name='German'),
    'ur': dict(voice='Vwq3FUaRDrPephO3Qaxs', preset='v4-narration', numbers='words', name='Urdu', max_tempo=1.35),
}
REWRITE_VERSION = 2   # bump when spoken()/presets change so cached narration is regenerated

_ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
_TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def api_key(start='.'):
    """the ElevenLabs client. The official SDK reads ELEVENLABS_API_KEY itself (Hermes passes it in from the skill's
    declared secrets); this code never reads, prints or stores the key. A missing or wrong key stops at the first
    request with HTTP 401, before anything is generated or paid. (`start` is kept for the old call sites.)"""
    try:
        from elevenlabs.client import ElevenLabs
    except ImportError:
        sys.exit('narration needs the ElevenLabs SDK, which setup leaves out unless asked: run the motion-studio skill\'s scripts/setup.sh --with-voice (silent films, `motion init --silent`, never need it)')
    return ElevenLabs(timeout=120)


def _words(n):
    if n < 20: return _ONES[n]
    if n < 100: return _TENS[n // 10] + ('-' + _ONES[n % 10] if n % 10 else '')
    if n < 1000: return _ONES[n // 100] + ' hundred' + (' ' + _words(n % 100) if n % 100 else '')
    if n < 1000000: return _words(n // 1000) + ' thousand' + (' ' + _words(n % 1000) if n % 1000 else '')
    return str(n)


def _say(n):
    whole, _, dec = n.replace(',', '').partition('.')
    return _words(int(whole)) + (' point ' + ' '.join(_ONES[int(c)] for c in dec) if dec else '')


_NUM = r'(\d{1,3}(?:,\d{3})+|\d+)'


def _dollars(n):
    return '%s dollar%s' % (_say(n), '' if n.replace(',', '') == '1' else 's')


def spoken(t):
    """speech-friendly rewrite: dollars/percent spoken out, dashes -> commas (dashes give inconsistent pauses)"""
    def cents(m):
        c = int(m.group(2))
        return _dollars(m.group(1)) + (' and %s cent%s' % (_words(c), '' if c == 1 else 's') if c else '')
    t = re.sub(r'\$' + _NUM + r'\.(\d{2})\b(?!\s*(?:trillion|billion|million|thousand))', cents, t)
    t = re.sub(r'\$' + _NUM + r'(\.\d+)?(?:\s+(trillion|billion|million|thousand))?',
               lambda m: '%s %sdollars' % (_say(m.group(1) + (m.group(2) or '')), (m.group(3) + ' ') if m.group(3) else '') if (m.group(2) or m.group(3) or m.group(1).replace(',', '') != '1') else 'one dollar', t)
    t = re.sub(r'(\d+(?:\.\d+)?)%', lambda m: _say(m.group(1)) + ' percent', t)
    return re.sub(r'\s*[—–]\s*', ', ', t)


def spans(t):
    """character ranges (start, end) of each sentence in t"""
    out, start = [], 0
    for m in re.finditer(r'(?<=[.?!])\s+', t):
        out.append((start, m.start()))
        start = m.end()
    if start < len(t.rstrip()):
        out.append((start, len(t.rstrip())))
    return out


def sentences(t):
    return [t[a:b] for a, b in spans(t)]


def duration(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


def exact_duration(p):
    """decoded length in seconds (mp3 headers over-report by the encoder padding, which adds up across sentences)"""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ar', '44100', '-ac', '1', '-f', 's16le', '-'], capture_output=True)
    if r.returncode:
        raise SystemExit('cannot decode %s: %s' % (p, r.stderr.decode()[-300:]))
    return len(r.stdout) / 2 / 44100


def _post(text, voice, model, settings, key, prev=None, nxt=None, timestamps=False):
    """mp3 bytes; with timestamps=True (the /with-timestamps endpoint) -> (mp3 bytes, per-character alignment of `text`).
    `key` is the client from api_key(): the same request body as the REST call (text, model_id, voice_settings,
    previous_text/next_text, mp3_44100_128), sent through the official SDK."""
    import base64
    import time
    import httpx
    from elevenlabs import VoiceSettings
    from elevenlabs.core.api_error import ApiError
    if model == 'eleven_v3':                       # the API rejects previous_text/next_text for eleven_v3
        prev = nxt = None
    kw = dict(text=text, model_id=model, voice_settings=VoiceSettings(**settings), output_format='mp3_44100_128',
              request_options=dict(max_retries=0, timeout_in_seconds=120))
    if prev: kw['previous_text'] = prev
    if nxt: kw['next_text'] = nxt
    for attempt in range(4):                       # transient network/rate-limit errors retry with backoff; real errors stop
        try:
            if not timestamps:
                return b''.join(key.text_to_speech.convert(voice, **kw))
            r = key.text_to_speech.convert_with_timestamps(voice, **kw)
            a = r.alignment
            align = dict(characters=a.characters, character_start_times_seconds=a.character_start_times_seconds,
                         character_end_times_seconds=a.character_end_times_seconds) if a else None
            return base64.b64decode(r.audio_base_64), align
        except ApiError as e:
            if e.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 ** attempt * 2)
                continue
            body = e.body if isinstance(e.body, str) else json.dumps(e.body)
            if e.status_code in (401, 403):
                sys.exit('ElevenLabs %s: the key is missing or refused (%s). Set ELEVENLABS_API_KEY with `hermes setup` and re-run — nothing was generated.' % (e.status_code, body[:200]))
            if body.lstrip().startswith('<'):          # an HTML error page comes from the network edge, not the API: the key and request are not the problem
                sys.exit('ElevenLabs refused the connection at the network level (HTTP %s, HTML page, even without a key). This machine is blocked or rate-limited right now; wait and re-run — cached sentences are kept, so nothing is paid twice.' % e.status_code)
            sys.exit('ElevenLabs %s: %s' % (e.status_code, body[:300]))
        except (httpx.TransportError, TimeoutError, ConnectionError) as e:
            if attempt == 3:
                sys.exit('ElevenLabs request failed after 4 tries: %r' % (e,))
            time.sleep(2 ** attempt * 2)


def synthesize(text, out_mp3, voice, preset, key):
    """returns the exact text that was spoken (after the preset's rewrite/tags)"""
    P = PRESETS[preset]
    if P['rewrite']:
        text = spoken(text)
    if P['tags']:
        ss = [('[curious] ' + x) if x.endswith('?') else x for x in sentences(text)]
        ss[0] = '[excited] ' + ss[0]
        text = ' '.join(ss)
    os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)
    if not P['chunk']:
        open(out_mp3, 'wb').write(_post(text, voice, P['model'], P['settings'], key))
        return text
    ss, d = sentences(text), tempfile.mkdtemp()
    try:
        files = []
        for i, x in enumerate(ss):
            fp = os.path.join(d, '%03d.mp3' % i)
            open(fp, 'wb').write(_post(x, voice, P['model'], P['settings'], key, ' '.join(ss[max(0, i - 2):i]) or None, ' '.join(ss[i + 1:i + 3]) or None))
            files.append(fp)
        gap = os.path.join(d, 'gap.mp3')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', str(GAP), '-q:a', '9', gap], check=True)
        with open(os.path.join(d, 'list.txt'), 'w') as fh:
            for i, fp in enumerate(files):
                fh.write("file '%s'\n" % fp)
                if i < len(files) - 1:
                    fh.write("file '%s'\n" % gap)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(d, 'list.txt'), '-c:a', 'libmp3lame', '-b:a', '128k', out_mp3], check=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return text


def sentence_text(x, preset):
    """the exact text sent for one sentence under a preset (tags only for v3)"""
    return ('[curious] ' + x) if (PRESETS[preset]['tags'] and x.endswith('?')) else x


def synth_sentence(text, out_mp3, voice, preset, key, prev=None, nxt=None):
    P = PRESETS[preset]
    data, align = _post(text, voice, P['model'], P['settings'], key, prev, nxt, timestamps=True)
    if align:                                      # when each character is spoken: lets cues land on the exact word
        json.dump(dict(text=text, characters=align['characters'], start=align['character_start_times_seconds'], end=align['character_end_times_seconds']), open(align_path(out_mp3), 'w'))
    tmp = out_mp3 + '.part'
    open(tmp, 'wb').write(data)
    os.replace(tmp, out_mp3)                       # a failed request never leaves a half-written cache file


def align_path(mp3):
    return mp3[:-4] + '.align.json'


BREAK_MAX = 3.0   # ElevenLabs: <break time="x.xs" /> pauses up to 3 seconds; not supported by eleven_v3 / eleven_v4


def takes_breaks(preset):
    """True when the preset's model reads <break> tags, so a whole scene can be voiced as ONE continuous take"""
    return PRESETS[preset]['model'] not in ('eleven_v3', 'eleven_v4')


def brk(seconds):
    if seconds > BREAK_MAX + 1e-6:
        raise SystemExit('a pause of %.1f s is longer than the %.0f s an ElevenLabs <break> allows — lower timing.hold_s / gap_s in film.json' % (seconds, BREAK_MAX))
    return ' <break time="%.1fs" /> ' % seconds


def marks_from_alignment(orig, chars, st, en, t0):
    """word marks for one sentence voiced inside a longer take: [[char offset in the script's sentence, seconds after t0], …]"""
    import difflib
    spoken = ''.join(chars)
    norm = lambda w: re.sub(r"[^\w$%']", '', w.lower())
    sw = [(norm(m.group(0)), st[m.start()] - t0) for m in re.finditer(r'\S+', spoken)]
    ow = [(norm(m.group(0)), m.start()) for m in re.finditer(r'\S+', orig)]
    sm = difflib.SequenceMatcher(None, [w for w, _ in ow], [w for w, _ in sw], autojunk=False)
    anchors = [(0, 0.0)]
    for i, j, n in sm.get_matching_blocks():
        anchors += [(ow[i + q][1], max(0.0, sw[j + q][1])) for q in range(n)]
    anchors.append((len(orig), en[-1] - t0 if en else 0.0))
    out, last = [], -1.0
    for c, t in sorted(set(anchors)):
        if t >= last:
            out.append([c, round(t, 3)]); last = t
    return out


def word_marks(orig, mp3):
    """[[char offset in the script's sentence, seconds into its audio], …] for every word start, from the cached alignment;
    the voiced text may differ (numbers spelled out), so the script's words are matched to the spoken words and the rest interpolated.
    None when the sentence was voiced before word timing existed."""
    p = align_path(mp3)
    if not os.path.exists(p):
        return None
    import difflib
    a = json.load(open(p))
    spoken, st, en = ''.join(a['characters']), a['start'], a['end']
    norm = lambda w: re.sub(r"[^\w$%']", '', w.lower())
    sw = [(norm(m.group(0)), st[min(m.start(), len(st) - 1)]) for m in re.finditer(r'\S+', spoken)]
    ow = [(norm(m.group(0)), m.start()) for m in re.finditer(r'\S+', orig)]
    sm = difflib.SequenceMatcher(None, [w for w, _ in ow], [w for w, _ in sw], autojunk=False)
    anchors = [(0, st[0] if st else 0.0)]
    for i, j, n in sm.get_matching_blocks():
        anchors += [(ow[i + q][1], sw[j + q][1]) for q in range(n)]
    anchors.append((len(orig), en[-1] if en else 0.0))
    out, last = [], -1.0
    for c, t in sorted(set(anchors)):
        if t >= last:
            out.append([c, round(t, 3)]); last = t
    return out


def list_voices(key):
    """every voice on the account as plain dicts (voice_id, name, category, labels, verified_languages)"""
    from elevenlabs.core.api_error import ApiError
    try:
        return [v.model_dump() for v in key.voices.get_all().voices]
    except ApiError as e:
        sys.exit('ElevenLabs %s listing voices: %s' % (e.status_code, str(e.body)[:300]))
