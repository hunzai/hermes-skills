"""Component library tooling: list the reusable animations (remotion/components/*.tsx headers) and test each one (Remotion render of its demo)."""
import json
import os
import re

from . import rbuild, render

DIR = os.path.join(rbuild.ENGINE, 'components')
HEAD = re.compile(r'/\*\*\s*component:\s*([\w-]+)\s*\n(.*?)\*/', re.S)


def catalog():
    out = {}
    for f in sorted(os.listdir(DIR)):
        if not f.endswith('.tsx'):
            continue
        heads = list(HEAD.finditer(open(os.path.join(DIR, f), encoding='utf-8').read()))
        if not heads:
            raise SystemExit('%s: missing "/** component: name" header' % f)
        for m in heads:
            doc, opts, demo = [], '', None
            for ln in m.group(2).splitlines():
                ln = re.sub(r'^\s*\*\s*', '', ln).rstrip()
                if ln.startswith('opts:'):
                    opts = ln[5:].strip()
                elif ln.startswith('demo:'):
                    demo = json.loads(ln[5:].strip())
                elif ln:
                    doc.append(ln)
            out[m.group(1)] = dict(file=f, doc=' '.join(doc), opts=opts, demo=demo or {})
    return out


def show():
    for name, c in catalog().items():
        print('%-14s %s\n%-14s opts: %s' % (name, c['doc'], '', c['opts']))


def test(names, out_dir):
    """render each component's demo through the Remotion engine (window 0.5–9.5 s of a 10 s clip) and write a 6-frame sheet; FAIL on any error"""
    cat = catalog()
    names = names or list(cat)
    os.makedirs(out_dir, exist_ok=True)
    listed = set(re.findall(r"import '\./([\w-]+)'", open(os.path.join(DIR, 'index.ts'), encoding='utf-8').read()))
    files = {f[:-4] for f in os.listdir(DIR) if f.endswith('.tsx')}
    allok = True
    if files - listed:
        allok = False
        print('FAIL  components/index.ts does not import: %s' % ', '.join(sorted(files - listed)))
    for name in names:
        if name not in cat:
            raise SystemExit('unknown component: %s (have: %s)' % (name, ', '.join(cat)))
        try:
            times = [0.5 + 9 * x for x in (0.08, 0.25, 0.42, 0.6, 0.78, 0.96)]
            frames = rbuild.use(name, cat[name]['demo'], 10, t0=0.5, t1=9.5, stills_at=times)
            print('PASS  %-14s %s' % (name, render.sheet(frames, os.path.join(out_dir, name + '.png'))))
        except SystemExit as e:
            allok = False
            print('FAIL  %-14s %s' % (name, str(e).splitlines()[-1][:200]))
    return allok
