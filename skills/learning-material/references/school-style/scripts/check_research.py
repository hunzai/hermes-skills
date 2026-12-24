#!/usr/bin/env python3
"""Research first (G19): material is made only after the newest research in <learning>/research/latest/ was read.

usage: check_research.py <learning-root>        e.g. check_research.py learning

The adult drops research files into <learning-root>/research/latest/. The builder reads them and records what it
learned in <learning-root>/research/digest.md, which has a "## Files read" table: | file | sha | (sha = first 12
characters of the file's SHA-1). A new or changed file makes the digest stale and this check fails until the file is
read and the digest updated. No research/latest folder = nothing to check.
"""
import hashlib, os, re, sys


def files(root):
    d = os.path.join(root, 'research', 'latest')
    if not os.path.isdir(d): return []
    out = []
    for base, _, names in os.walk(d):
        for n in names:
            if n.startswith('.'): continue
            p = os.path.join(base, n)
            with open(p, 'rb') as f: out.append((os.path.relpath(p, d), hashlib.sha1(f.read()).hexdigest()[:12]))
    return sorted(out)


def run(root):
    """-> list of failures; empty when there is no research or the digest is current."""
    fs = files(root)
    if not fs: return []
    dg = os.path.join(root, 'research', 'digest.md')
    if not os.path.exists(dg):
        return ['RESEARCH (G19): research/latest has %d file(s) but there is no research/digest.md: read them all, write the digest (table "file | sha")' % len(fs)]
    with open(dg, encoding='utf-8') as f: t = f.read()
    seen = dict(re.findall(r'^\|\s*([^|]+?)\s*\|\s*([0-9a-f]{12})\s*\|', t, re.M))
    return ['RESEARCH (G19): "%s" (sha %s) is %s: read it and update research/digest.md' % (n, h, 'changed' if n in seen else 'new') for n, h in fs if seen.get(n) != h]


def guide_fails(root, guide_text):
    if not files(root): return []
    m = re.search(r'^##\s+Research\s*$(.*?)(?=^##\s|\Z)', guide_text, re.S | re.M)
    if not m or len(m.group(1).strip()) < 40 or 'digest' not in m.group(1).lower():
        return ['RESEARCH (G19): the chapter guide needs a "## Research" section: which lesson or rule of research/digest.md this chapter uses, and what it leaves out']
    return []


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    for n, h in files(sys.argv[1]): print('| %s | %s |' % (n, h))
    f = run(sys.argv[1])
    for x in f: print('FAIL ', x)
    if not f: print('PASS  research digest is current')
    sys.exit(1 if f else 0)
