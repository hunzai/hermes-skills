"""build / probe / render a chapter through the Remotion engine (rbuild), and assemble the silent chapter videos into film.mp4."""
import concurrent.futures as cf
import os
import shutil
import subprocess

from . import rbuild


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit('%s failed:\n%s' % (cmd[0], (r.stdout + r.stderr)[-1500:]))
    return r.stdout


def build(scene_dir):
    return rbuild.build(scene_dir)


def sheet(files, out):
    """a contact sheet: up to 3 frames per row, 800 px each"""
    cols = min(3, len(files))
    ins = sum([['-i', f] for f in files], [])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if len(files) == 1:
        run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-vf', 'scale=1600:-1', out])
    else:
        sc = ';'.join('[%d]scale=800:450[v%d]' % (i, i) for i in range(len(files)))
        lay = '|'.join('%d_%d' % ((i % cols) * 800, (i // cols) * 450) for i in range(len(files)))
        run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', '%s;%sxstack=inputs=%d:layout=%s:fill=white' % (sc, ''.join('[v%d]' % i for i in range(len(files))), len(files), lay), out])
    return out


def probe(scene_dir, times, out_sheet=None):
    from .film import load_json
    dur = load_json(os.path.join(scene_dir, 'timing.json'), {}).get('dur') or 30
    if not times:
        times = [round(dur * x / 9, 2) for x in range(1, 9)]
    pdir = os.path.join(scene_dir, 'probes')
    files = rbuild.stills(scene_dir, times, pdir)
    return sheet(files, out_sheet or os.path.join(pdir, 'sheet.png')), times


def render(scene_dir, fps=24, jobs=2):
    """silent scene video, exactly the chapter's length; narration is attached once, for the whole film, by assemble()"""
    from .film import load_json
    if not load_json(os.path.join(scene_dir, 'timing.json')):
        raise SystemExit('%s: no timing.json — run `motion build` first' % os.path.basename(scene_dir))
    if fps != 24:
        raise SystemExit('the Remotion engine renders chapters at 24 fps (the intro, end card and every chapter must match for a stream-copy join)')
    return rbuild.render(scene_dir, os.path.join(scene_dir, 'scene.mp4'), jobs)


def render_many(dirs, fps, jobs):
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(render, d, fps): d for d in dirs}
        for fu in cf.as_completed(futs):
            print('rendered', fu.result(), flush=True)


def assemble(film_root, scene_dirs, out_name='film.mp4'):
    """join the silent scene videos into one video with NO audio track; the narration stays a separate file"""
    missing = [os.path.basename(d) for d in scene_dirs if not os.path.exists(os.path.join(d, 'scene.mp4'))]
    if missing:
        raise SystemExit('cannot assemble, scene.mp4 missing for: ' + ', '.join(missing))
    lst = os.path.join(film_root, '_concat.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % os.path.join(d, 'scene.mp4') for d in scene_dirs))
    out = os.path.join(film_root, out_name)
    try:
        run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-map', '0:v', '-c:v', 'copy', '-an', '-movflags', '+faststart', out])
    finally:
        if os.path.exists(lst):
            os.remove(lst)
    return out
