"""`motion intro`: the opening of every film = the brand's sting (5 s, drawn from the brand folder's banner + watermark) + a 2 s "education & entertainment only" notice, and the end card that closes it.

  motion intro still|video|sting --out FILE [--audio MP3|--no-audio]    the sting: a frame, the silent video, or the finished intro (sting + notice, with the sting's ambience; --no-notice for the sting alone)
  motion intro notice --out FILE                                        the 2 s notice card on its own
  motion intro show [--sheet SHEET.png]                                 the ready-made intros bundled with the plugin: path, length, size, up to date?, + a contact sheet to look at
  motion intro use FILE [--style S]                                     adopt a finished intro mp4 (e.g. films/brand/<name>/intro.mp4) as the default intro of every film
  motion intro build [--style S]                                        (re)render the bundled intro (only after changing a component); films never render it, they copy it
  motion intro stitch MOVIE --out FILE [--style S]                      put the bundled intro in front of ANY movie (its own sound kept, scaled to the movie's size)
  motion intro outro --dir FILM [--out FILE] [--sheet SHEET.png]        the end card: research sources (from the script's ## Sources), then the thank-you

`motion assemble` calls attach(): it COPIES the bundled intro (assets/intro/<style>.mp4, rendered once by `motion intro build`) and writes film-full.mp4 = intro + film + end card, narration-full.mp3 = the narration delayed by the sting.
"""
import filecmp
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile

from . import brand as _brand, rbuild
from .film import load_json

STYLES = {'banner': ('brandSting', 5.0)}      # 'calm' is the older neon sting, kept only for films that name it in film.json; 'banner' is drawn from a brand's own banner + watermark
ASSETS = os.path.join(rbuild.VENDOR, 'assets')
COMPONENTS = os.path.join(rbuild.ENGINE, 'components')
INTRO_DIR = os.path.join(ASSETS, 'intro')                # the ready-made intros: <style>.mp4 (+ <style>.json: hash of the sources it was drawn from)
DEFAULT_INTRO = 'banner'
NOTICE = ('disclaimer', 2.0)                                      # the education & entertainment notice that follows the sting: silent, drawn by remotion/components/disclaimer.tsx
HERE = os.path.dirname(os.path.abspath(__file__))


def style_of(cfg):
    """the sting style a film opens with (film.json "intro": a style name; absent/true = the default), or None when "intro": false"""
    v = cfg.get('intro', DEFAULT_INTRO)
    return (DEFAULT_INTRO if v is True else v) or None


def _ff(args):
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + args, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('ffmpeg failed:\n' + r.stderr[-800:])


def _dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return float(r.stdout.strip())


def _stale(out, style=None):
    """a cached sting/end card is rebuilt when any file that draws it is newer; the intro also when it was made with another style or without the notice (intro.json stamp, length)"""
    if not os.path.exists(out):
        return True
    comp = COMPONENTS
    srcs = [os.path.join(comp, f) for f in os.listdir(comp) if f.startswith(('brandSting', 'endCard', 'disclaimer'))] + [os.path.join(HERE, 'intro.py'), os.path.join(rbuild.ENGINE, 'lib', 'kit.tsx'), os.path.join(rbuild.ENGINE, 'lib', 'stage.tsx')]
    if max(os.path.getmtime(p) for p in srcs if os.path.exists(p)) > os.path.getmtime(out):
        return True
    if style:
        stamp = os.path.join(os.path.dirname(os.path.abspath(out)), 'intro.json')
        try:
            made = json.load(open(stamp))
        except (OSError, ValueError):
            return True
        return made.get('style') != style or abs(_dur(out) - (STYLES[style][1] + NOTICE[1])) > 0.1
    return False


def _render(component, opts, length, out, sheet=None, still_at=None, fps=24, exact=False, brand=None):
    """one component on its own through the Remotion engine: a still, or the video (+ a contact sheet); `exact` is kept for callers (lengths are always exact now)"""
    if still_at is not None:
        return rbuild.use(component, opts, length, out=out, still_at=still_at, brand=brand, fps=fps)
    if sheet:
        files = rbuild.use(component, opts, length, stills_at=[round(length * x, 2) for x in (0.04, 0.12, 0.2, 0.3, 0.4, 0.5, 0.58, 0.64, 0.7, 0.78, 0.88, 0.97)], brand=brand, fps=fps)
        from .render import sheet as _sheet
        _sheet(files, sheet)
    return rbuild.use(component, opts, length, out=out, brand=brand, fps=fps)


def _style(style):
    if style not in STYLES:
        raise SystemExit('style must be one of: ' + ', '.join(STYLES))
    return STYLES[style]


def video(style, out, sheet=None, opts=None, brand=None):
    comp, length = _style(style)
    return _render(comp, opts or {}, length, out, sheet=sheet, brand=brand)


def still(style, out, at=None):
    comp, length = _style(style)
    return _render(comp, {'exit': False}, length, out, still_at=at if at is not None else length * 0.97)


def add_audio(video_path, audio, out, fade_in=1.2, fade_out=1.8, start=0.0):
    """mux ambience under a silent video: looped if short, trimmed to the video, faded in/out, loudness-normalised (the source is very quiet), AAC 44.1 kHz stereo"""
    d = _dur(video_path)
    af = 'atrim=0:%.3f,asetpts=PTS-STARTPTS,loudnorm=I=-24:TP=-2:LRA=7,afade=t=in:d=%.2f,afade=t=out:st=%.3f:d=%.2f,aresample=44100' % (d, fade_in, d - fade_out, fade_out)
    _ff(['-i', video_path, '-stream_loop', '-1', '-ss', '%.2f' % start, '-i', audio, '-filter_complex', '[1:a]%s[a]' % af, '-map', '0:v', '-map', '[a]', '-ac', '2', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % d, '-movflags', '+faststart', out])
    return out


def notice_video(out, opts=None, brand=None):
    """the 2 s education & entertainment notice, silent"""
    return _render(NOTICE[0], opts or {}, NOTICE[1], out, exact=True, brand=brand)


def sting_opts(style, brand):
    """what the sting component draws: the brand's words, and for the banner sting its own images"""
    if not brand:
        return None
    o = dict(by=brand['by'], studio=brand['studio'])
    if style == 'banner':
        o.update(banner=_brand.data_uri(brand, 'banner'), seal=_brand.data_uri(brand, 'watermark'))
    return o


def brand_audio(style, brand):
    """the sound laid under the sting: the brand's sting_audio file, else None (silence)"""
    if brand and brand.get('sting_audio'):
        return os.path.join(brand['dir'], brand['sting_audio'])
    return None


def silent_track(video_path, out):
    """a video with a silent stereo AAC track (the intro must carry an audio stream)"""
    d = _dur(video_path)
    _ff(['-i', video_path, '-f', 'lavfi', '-t', '%.3f' % d, '-i', 'anullsrc=r=44100:cl=stereo', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % d, '-movflags', '+faststart', out])
    return out


def build_brand_intro(brand):
    """(re)draw a brand's own intro.mp4 (its intro_style sting + the notice) into its folder; `motion intro build --brand NAME`"""
    style = brand.get('intro_style', DEFAULT_INTRO)
    _style(style)
    return make_intro(style, os.path.join(brand['dir'], _brand.INTRO_FILE), brand=brand)


def make_intro(style, out, audio=None, with_audio=True, notice=True, brand=None):
    """the finished opening: the sting with its ambience (the bundled forest bed unless `audio` is given), then the silent 2 s notice; sound only under the sting"""
    tmp = tempfile.mkdtemp(prefix='intro-av-')
    try:
        silent = os.path.join(tmp, 'v.mp4')
        video(style, silent, opts=sting_opts(style, brand), brand=brand)
        src = audio or brand_audio(style, brand)
        sting = os.path.join(tmp, 'sting.mp4')
        if with_audio:
            if src is None:
                silent_track(silent, sting)
            elif not os.path.exists(src):
                raise SystemExit('audio not found: ' + src)
            else:
                add_audio(silent, src, sting, fade_in=0.5, fade_out=1.2)
        else:
            shutil.copy(silent, sting)
        if not notice:
            shutil.copy(sting, out)
            return out
        note = notice_video(os.path.join(tmp, 'notice.mp4'), brand.get('notice') if brand else None, brand=brand)
        lst, vid = os.path.join(tmp, 'l.txt'), os.path.join(tmp, 'both.mp4')
        open(lst, 'w').write("file '%s'\nfile '%s'\n" % (silent, note))
        _ff(['-f', 'concat', '-safe', '0', '-i', lst, '-an', '-c:v', 'copy', vid])
        total = _dur(vid)
        if not with_audio:
            shutil.copy(vid, out)
            return out
        _ff(['-i', vid, '-i', sting, '-filter_complex', '[1:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur=%.3f[a]' % total, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-ar', '44100', '-ac', '2', '-b:a', '192k', '-t', '%.3f' % total, '-movflags', '+faststart', out])
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def bundle_path(style):
    return os.path.join(INTRO_DIR, style + '.mp4')


def _src_hash(style):
    """hash of everything that draws the intro (its components, the shared kit, the ambience): tells whether the bundled mp4 is still what the sources would render"""
    comp = COMPONENTS
    files = sorted(os.path.join(comp, f) for f in os.listdir(comp) if f.startswith(('brandSting', 'disclaimer'))) + [os.path.join(rbuild.ENGINE, 'lib', 'kit.tsx'), os.path.join(rbuild.ENGINE, 'lib', 'stage.tsx')]
    h = hashlib.sha1(('%s %s %s' % (style, STYLES[style], NOTICE)).encode())
    for f in files:
        if os.path.exists(f):
            h.update(open(f, 'rb').read())
    return h.hexdigest()[:16]


def build_bundle(style=DEFAULT_INTRO, brand=None):
    """render the intro once into the plugin's assets/intro/ (sting + notice, with the ambience under the sting)"""
    _style(style)
    os.makedirs(INTRO_DIR, exist_ok=True)
    out = make_intro(style, bundle_path(style), brand=brand)
    json.dump(dict(style=style, src=_src_hash(style), seconds=round(_dur(out), 2), sting=STYLES[style][1], notice=NOTICE[1]), open(os.path.join(INTRO_DIR, style + '.json'), 'w'))
    return out


def use_file(src, style=DEFAULT_INTRO):
    """adopt a finished intro mp4 as the default intro of every film: it is copied INTO the plugin (a plugin never points at a path on one machine)"""
    _style(style)
    if not os.path.exists(src):
        raise SystemExit('not found: ' + src)
    w, h, fps, has_a = _probe(src)
    if not has_a:
        raise SystemExit('%s has no audio track — the intro must carry one (silence is fine); the film mixes its own narration after it' % src)
    d = _dur(src)
    if d < 1:
        raise SystemExit('%s is %.1f s long' % (src, d))
    os.makedirs(INTRO_DIR, exist_ok=True)
    shutil.copy(src, bundle_path(style))
    json.dump(dict(style=style, external=os.path.basename(src), sha256=hashlib.sha256(open(src, 'rb').read()).hexdigest()[:16], seconds=round(d, 2)), open(os.path.join(INTRO_DIR, style + '.json'), 'w'))
    return bundle_path(style), d, w, h


def bundle_status(style):
    """'ok' | 'outdated' (sources changed since it was rendered) | 'missing'; an adopted file ('use') is always 'ok (adopted: NAME)'"""
    mp4, js = bundle_path(style), os.path.join(INTRO_DIR, style + '.json')
    if not os.path.exists(mp4) or not os.path.exists(js):
        return 'missing'
    meta = json.load(open(js))
    if meta.get('external'):
        return 'ok (adopted: %s)' % meta['external']
    return 'ok' if meta.get('src') == _src_hash(style) else 'outdated'


def show(sheet=None):
    """list the bundled intros; write a contact sheet of the default one"""
    rows = ['films made from this folder open with: ' + intro_source(_brand.find(os.getcwd()), DEFAULT_INTRO)[1], '']
    for st in STYLES:
        mp4 = bundle_path(st)
        if os.path.exists(mp4):
            rows.append('%-5s %s\n      %.1f s, %.2f MB, %s%s' % (st, mp4, _dur(mp4), os.path.getsize(mp4) / 1e6, bundle_status(st), '   <- default' if st == DEFAULT_INTRO else ''))
        else:
            rows.append('%-5s (no bundled file — `motion intro build --style %s` renders it)' % (st, st))
    if sheet and os.path.exists(bundle_path(DEFAULT_INTRO)):
        times = [0.4, 1.0, 1.6, 2.2, 2.9, 3.6, 4.4, 5.6, 6.6]
        os.makedirs(os.path.dirname(os.path.abspath(sheet)), exist_ok=True)
        sel = '+'.join('eq(n,%d)' % round(t * 24) for t in times)
        _ff(['-i', bundle_path(DEFAULT_INTRO), '-vf', "select='%s',scale=640:-1,tile=3x3" % sel, '-frames:v', '1', sheet])
        rows.append('contact sheet: ' + sheet)
    return '\n'.join(rows)


def _probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate', '-of', 'json', p], capture_output=True, text=True)
    st = json.loads(r.stdout or '{}').get('streams', [])
    v = next((x for x in st if x.get('codec_type') == 'video'), None)
    if not v:
        raise SystemExit('no video stream in ' + p)
    return int(v['width']) // 2 * 2, int(v['height']) // 2 * 2, v.get('r_frame_rate', '24/1'), any(x.get('codec_type') == 'audio' for x in st)


def stitch(movie, out, style=DEFAULT_INTRO):
    """the bundled intro in front of any movie: intro sound (ambience under the sting) then the movie's own sound (silence if it has none); the intro is scaled to the movie's size and frame rate"""
    _style(style)
    mp4, label, _ = intro_source(_brand.find(movie), style)
    if not mp4:
        raise SystemExit('no intro for %r: no brand folder and nothing bundled — run `motion intro build --style %s`' % (style, style))
    print('  intro: %s' % label)
    w, h, fps, has_a = _probe(movie)
    vf = 'scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=0xFFF4E0,setsar=1,fps=%s,format=yuv420p' % (w, h, w, h, fps)
    aud = 'aresample=44100,aformat=channel_layouts=stereo'
    ins = ['-i', mp4, '-i', movie] + ([] if has_a else ['-f', 'lavfi', '-t', '%.3f' % _dur(movie), '-i', 'anullsrc=r=44100:cl=stereo'])
    fg = '[0:v]%s[v0];[1:v]%s[v1];[0:a]%s[a0];[%d:a]%s[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]' % (vf, vf, aud, 1 if has_a else 2, aud)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    _ff(ins + ['-filter_complex', fg, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])
    return out


def outro_length(groups):
    return 0.5 + sum(0.9 + 0.45 * min(7, len(g['items'])) + 1.8 for g in groups) + 0.4 + 6.0


def make_outro(film_root, out, sheet=None):
    """the end card: the film's research sources (sources.json, from the script's ## Sources) and then the thank-you — silent, no audio track"""
    sj = os.path.join(film_root, 'sources.json')
    groups = json.load(open(sj, encoding='utf-8')).get('groups', []) if os.path.exists(sj) else []
    b = _brand.find(film_root, load_json(os.path.join(film_root, 'film.json'), {}))
    opts = dict(groups=groups, **(dict(studio=b['studio'], handle=b['handle']) if b else {}))
    if b and b.get('end_logo'):
        opts['logo'] = _brand.data_uri(b, 'logo')  # FOLLOW FOR MORE + the plain logo: no banner, no people, no frame
    elif b and b.get('end_banner'):
        opts['banner'] = _brand.data_uri(b, 'banner')
    return _render('endCard', opts, outro_length(groups), out, sheet=sheet, brand=b)


def intro_source(b, style):
    """(file, label, sting seconds) of the finished intro a film opens with: the brand folder's intro when there is a brand, else the copy bundled in the plugin; (None, ..) = nothing ready, render it"""
    if b:
        return b['intro'], 'brand %s (%s)' % (b['name'], b['intro']), float(b['sting_s'])
    if os.path.exists(bundle_path(style)):
        return bundle_path(style), 'no brand folder found (films/brand, MOTION_BRAND_DIR, film.json brand_dir) — the intro bundled in the plugin', STYLES[style][1]
    return None, 'rendered (no brand folder, no bundled intro)', STYLES[style][1]


def wants_notice(cfg):
    """the 2 s "education & entertainment only" notice after the sting is OFF unless film.json says "notice": true"""
    return bool((cfg or {}).get('notice', False))


def _timescale(path):
    tb = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=time_base', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
    return tb.split('/')[-1] if '/' in tb else '12288'


def trim_sting(src, dst, sting, like):
    """the brand intro cut to its sting alone (no notice): re-encoded exactly like the film's chapters so the concat stays a stream copy; the ambience fades out over the last 0.4 s"""
    _ff(['-i', src, '-t', '%.3f' % sting, '-vf', 'fps=24,format=yuv420p', '-af', 'afade=t=out:st=%.3f:d=0.4' % max(0, sting - 0.4),
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-video_track_timescale', _timescale(like),
         '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2', '-movflags', '+faststart', dst])
    return dst


def _sha(path):
    """the first 16 hex of a file's sha256: which brand intro a film's intro.mp4 was made from"""
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:16]


def intro_problem(film_root, cfg):
    """why a film's intro.mp4 is not what it must open with (None = fine): missing, not the brand's intro, or the notice present/absent against film.json notice"""
    style = style_of(cfg)
    intro = os.path.join(film_root, 'intro.mp4')
    if not style:
        return None
    if not os.path.exists(intro):
        return 'intro.mp4 is missing'
    b = _brand.find(film_root, cfg)
    notice = wants_notice(cfg)
    sting = float(b['sting_s']) if b else STYLES[style][1]
    if not notice:
        made = load_json(os.path.join(film_root, 'intro.json'), {})
        if made.get('notice', True) or abs(_dur(intro) - sting) > 0.15:
            return 'intro.mp4 still has the notice (or is not the %.1f s sting) — film.json has no "notice": true' % sting
        src = intro_source(b, style)[0]
        if src and made.get('source_sha256') != _sha(src):      # the sting is cut from the brand intro: a changed brand intro (or a film cut before this was recorded) is stale
            return 'intro.mp4 was not cut from the current brand intro %s' % src
        return None
    if b:
        if not filecmp.cmp(intro, b['intro'], shallow=False):
            return 'intro.mp4 is not the brand intro %s' % b['intro']
        want = sting + float(b['notice_s'])
    else:
        want = sting + NOTICE[1]
    if _dur(intro) < want - 0.15:
        return 'intro.mp4 is %.1f s, shorter than the %.1f s intro (sting + notice)' % (_dur(intro), want)
    return None


def attach(film_root, style=DEFAULT_INTRO, force=False):
    """film-full.mp4 = intro (the sting; + the education & entertainment notice only when film.json has "notice": true) + film + end card (film.mp4 itself stays untouched); narration-full.mp3 = the narration delayed by the whole intro so both stay in sync"""
    film, nar = os.path.join(film_root, 'film.mp4'), os.path.join(film_root, 'narration.mp3')
    intro, outro = os.path.join(film_root, 'intro.mp4'), os.path.join(film_root, 'outro.mp4')
    sj = os.path.join(film_root, 'sources.json')
    cfg = load_json(os.path.join(film_root, 'film.json'), {})
    b = _brand.find(film_root, cfg)
    notice = wants_notice(cfg)
    src, label, sting = intro_source(b, style)
    if src and (notice or _dur(src) <= sting + 0.1):    # the finished intro (brand folder, else the plugin's own copy) is copied — never re-rendered per film
        shutil.copy(src, intro)
        print('  intro: %s' % label)
    elif src:                                            # default: the sting alone, cut from the same file before its notice
        trim_sting(src, intro, sting, film)
        print('  intro: %s — sting only, no notice (film.json "notice": true adds it)' % label)
    else:
        raise SystemExit('no brand folder for this film: name one (`motion brand --list`, then film.json "brand") or set "intro": false in film.json')
    json.dump(dict(style=style, source=label, notice=notice, source_sha256=_sha(src) if src else None), open(os.path.join(film_root, 'intro.json'), 'w'))
    bj = b['json'] if b else None
    if force or _stale(outro) or (os.path.exists(sj) and os.path.getmtime(sj) > os.path.getmtime(outro)) or (bj and os.path.getmtime(bj) > os.path.getmtime(outro)):
        make_outro(film_root, outro)
    il, fl, ol = _dur(intro), _dur(film), _dur(outro)
    total = il + fl + ol
    tmp = tempfile.mkdtemp(prefix='full-')
    try:
        lst, vid = os.path.join(tmp, 'l.txt'), os.path.join(tmp, 'v.mp4')
        open(lst, 'w').write("file '%s'\nfile '%s'\nfile '%s'\n" % (intro, film, outro))
        _ff(['-f', 'concat', '-safe', '0', '-i', lst, '-map', '0:v', '-an', '-c:v', 'copy', vid])
        full = os.path.join(film_root, 'film-full.mp4')
        fg = '[1:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur=%.3f[a]' % total      # only the sting has sound; the film and the end card are silent
        _ff(['-i', vid, '-i', intro, '-filter_complex', fg, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-ar', '44100', '-ac', '2', '-b:a', '192k', '-t', '%.3f' % total, '-movflags', '+faststart', full])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    outs = [full]
    for name in sorted(os.listdir(film_root)):                     # narration.mp3 and every dubbed narration.<lang>.mp3
        if name == 'narration.mp3' or (name.startswith('narration.') and name.endswith('.mp3') and name.count('.') == 2):
            dst = os.path.join(film_root, name.replace('narration', 'narration-full', 1))
            outs.append(full_narration(os.path.join(film_root, name), dst, il, total))
    outs.append(write_timeline(film_root, il, ol, sting))
    for name in sorted(os.listdir(film_root)):                     # the one watchable file per narration: video + narration mixed, always made
        if name.startswith('narration-full') and name.endswith('.mp3'):
            outs.append(mux_with_audio(film_root, name))
    return outs, il, ol


def full_narration(src, dst, intro_len, total):
    """a narration delayed by the sting and padded to the length of film-full.mp4, so the pair lines up in any editor"""
    _ff(['-i', src, '-af', 'adelay=%d:all=1,apad=whole_dur=%.3f' % (round(intro_len * 1000), total), '-t', '%.3f' % total, '-ar', '44100', '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '192k', dst])
    return dst


def mux_with_audio(film_root, narration_full):
    """film-with-audio[.<lang>].mp4 = film-full.mp4 (its sting sound kept) + the delayed narration mixed in, video copied untouched; `motion assemble` makes it every time and `final/` gets it as <name>-with-audio[.<lang>].mp4"""
    lang = narration_full[len('narration-full'):-len('.mp3')]                  # '' or '.de'
    full, out = os.path.join(film_root, 'film-full.mp4'), os.path.join(film_root, 'film-with-audio%s.mp4' % lang)
    _ff(['-i', full, '-i', os.path.join(film_root, narration_full), '-filter_complex', '[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-map_metadata', '-1', '-fflags', '+bitexact', '-movflags', '+faststart', out])
    return out


def refresh_full(film_root, name):
    """after a (dubbed) narration changes: rebuild its narration-full copy if the film has been assembled with the sting"""
    intro, full = os.path.join(film_root, 'intro.mp4'), os.path.join(film_root, 'film-full.mp4')
    if os.path.exists(intro) and os.path.exists(full):
        nf = full_narration(os.path.join(film_root, name), os.path.join(film_root, name.replace('narration', 'narration-full', 1)), _dur(intro), _dur(full))
        mux_with_audio(film_root, os.path.basename(nf))               # a new/changed (dubbed) narration gets its own combined video
        return nf
    return None


def _tc(x):
    return '%d:%05.2f' % (int(x) // 60, x - 60 * (int(x) // 60))


def write_timeline(film_root, il, ol, sting=None):
    """timeline.json + timeline.md: when every part of film-full.mp4 happens and when every sentence is spoken (film-full time)"""
    silent = bool(load_json(os.path.join(film_root, 'film.json'), {}).get('silent'))
    if silent:
        from .clock import silent_narration
        nj = silent_narration(film_root)
    else:
        nj = json.load(open(os.path.join(film_root, 'narration.json'), encoding='utf-8'))
    rows, md = [], ['# Timeline of film-full.mp4', '', '| From | To | Part |', '| --- | --- | --- |', '| %s | %s | studio sting (no narration) |' % (_tc(0), _tc(sting or il))]
    if sting and il - sting > 0.1:
        md.append('| %s | %s | notice: education & entertainment only (silent) |' % (_tc(sting), _tc(il)))
    for slug, sc in nj['scenes'].items():
        spec = json.load(open(os.path.join(film_root, slug, 'spec.json'), encoding='utf-8'))
        a = il + sc['start']
        sents = [dict(t0=round(a + s['t0'], 2), t1=round(a + s['t1'], 2), text=spec['narration'][s['c0']:s['c1']].strip()) for s in sc['sentences']]
        rows.append(dict(chapter=sc['n'], slug=slug, start=round(a, 2), card_end=round(a + sc['lead'], 2), speech_end=round(a + sc['speech_end'], 2), end=round(a + sc['dur'], 2), sentences=sents))
        md.append('| %s | %s | **%s** — chapter card (%s) |' % (_tc(a), _tc(a + sc['lead']), spec['title'], 'the question, spoken' if sc.get('spoken_card') else ('the question, shown' if silent else 'silent')))
        md += ['| %s | %s | %s |' % (_tc(x['t0']), _tc(x['t1']), x['text'].replace('|', '/')) for x in sents]
        md.append('| %s | %s | pause before the next chapter (silent) |' % (_tc(a + sc['speech_end']), _tc(a + sc['dur'])))
    end = il + nj['total']
    md.append('| %s | %s | end card: research sources, thank you (silent) |' % (_tc(end), _tc(end + ol)))
    json.dump(dict(video='film-full.mp4', narration=None if silent else 'narration-full.mp3', silent=silent, sting=[0, sting or il], notice=[sting, il] if sting and il - sting > 0.1 else None, end_card=[round(end, 2), round(end + ol, 2)], total=round(end + ol, 2), cues=nj.get('cues', 'sentence'), chapters=rows), open(os.path.join(film_root, 'timeline.json'), 'w'), indent=1, ensure_ascii=False)
    open(os.path.join(film_root, 'timeline.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    return os.path.join(film_root, 'timeline.md')
