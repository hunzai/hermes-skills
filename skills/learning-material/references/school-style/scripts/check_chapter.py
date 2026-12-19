#!/usr/bin/env python3
"""Check one chapter of a course built in the school style. Builds both PDFs, then verifies.

usage: check_chapter.py <chapter-dir> [--no-build]

FAIL (exit 1) when:
  - a TEMPLATE-CONTENT line is left in read.tex / exercises.tex / theme.tex
  - a chapter file uses colour directly (\\color, \\textcolor, \\colorbox, \\definecolor ...): all colour goes through roles
  - read.tex or exercises.tex does not load ../school/school and \\input{theme} (colours must come from ONE theme.tex)
  - read.tex or exercises.tex lacks \\documentkind{..}{..} (big heading = what the document is: Learning / Exercises), or both say the same
  - a PDF is not A4, or has an odd number of pages, or does not use Lexend
  - theme.tex lacks a grammar-name \\rolelabel per role, or has fewer than 4 \\themesent rows
  - read.pdf has no theme table on page 1, or exercises.pdf has no colour key on page 1
  - a role enabled in theme.tex is never used in the sentences of read.pdf or of exercises.pdf
  - exercises.pdf uses a role that read.pdf does not use
  - a picture file is missing, a picture is used twice on one page, or an exercise picture was never shown in read.pdf
  - exercises.pdf contains a word that read.pdf does not contain (THE RULE)
WARN: Overfull \\hbox over 3 pt (text wider than its column), missing chapter guide.
"""
import os, re, subprocess, sys, glob

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1: sys.exit(__doc__)
    ch = os.path.abspath(args[0])
    fails, warns = [], []
    def fail(m): fails.append(m)
    def warn(m): warns.append(m)
    src = {n: open(os.path.join(ch, n + '.tex'), encoding='utf-8').read() for n in ('read', 'exercises', 'theme')}

    # ---- source rules ----
    for n, t in src.items():
        if 'TEMPLATE-CONTENT' in t: fail('%s.tex still has the TEMPLATE-CONTENT line (replace the example, delete the line)' % n)
        code = '\n'.join(l.split('%')[0] for l in t.splitlines())
        m = re.findall(r'\\(textcolor|color|colorbox|fcolorbox|definecolor|pagecolor)\b', code)
        if m: fail('%s.tex uses colour directly (%s): use roles (\\W \\V \\R \\role{key}{..})' % (n, ', '.join(sorted(set(m)))))
    for n in ('read', 'exercises'):
        if r'\usepackage{../school/school}' not in src[n]: fail('%s.tex must load \\usepackage{../school/school}' % n)
        if r'\input{theme}' not in src[n]: fail('%s.tex must \\input{theme} (one theme.tex for both PDFs)' % n)
    m = re.search(r'\\useroles\{([^}]*)\}', src['theme'])
    enabled = [x.strip() for x in m.group(1).split(',')] if m else []
    kinds = {}
    for n in ('read', 'exercises'):
        m = re.search(r'\\documentkind\{([^}]*)\}\{([^}]*)\}', src[n])
        if not m: fail('%s.tex has no \\documentkind{EN}{DE}: the top heading must say what the document is (Learning / Exercises), not the chapter title' % n)
        else: kinds[n] = m.groups()
    if len(kinds) == 2 and kinds['read'] == kinds['exercises']: fail('read.tex and exercises.tex have the same \\documentkind: learning material and exercises must be told apart')
    if not enabled: fail('theme.tex has no \\useroles{...}')
    if not re.search(r'\\themetitle\{', src['theme']): fail('theme.tex has no \\themetitle{EN}{DE}')
    if not 2 <= len(enabled) <= 4: fail('theme.tex: \\useroles must list 2 to 4 roles (columns of the table)')
    for r in enabled:
        if not re.search(r'\\rolelabel\{%s\}\{[^}]+\}\{[^}]+\}' % r, src['theme']):
            fail('theme.tex: role "%s" has no \\rolelabel{%s}{EN grammar name}{DE grammar name}' % (r, r))
    sents = re.findall(r'\\themesent\{([^}]*)\}\{([^}]*)\}', src['theme'])
    if len(sents) < 4: fail('theme.tex: the table needs at least 4 \\themesent rows (found %d)' % len(sents))
    for en, de in sents:
        if len(en.split(',')) != len(enabled) or len(de.split(',')) != len(enabled):
            fail('theme.tex: \\themesent{%s}{%s} must have %d comma-separated parts (one per role)' % (en, de, len(enabled)))

    # ---- build ----
    if '--no-build' not in sys.argv:
        for n in ('read', 'exercises'):
            p = subprocess.run(['tectonic', '-X', 'compile', n + '.tex'], cwd=ch, capture_output=True, text=True)
            if p.returncode != 0:
                fail('%s.tex does not build:\n%s' % (n, '\n'.join(p.stderr.splitlines()[-12:])))
            for mm in re.finditer(r'Overfull \\hbox \(([\d.]+)pt too wide\)', p.stderr):
                if float(mm.group(1)) > 3: warn('%s.tex: Overfull hbox %spt (a line is wider than its column)' % (n, mm.group(1)))
    pdfs = {}
    for n in ('read', 'exercises'):
        f = os.path.join(ch, n + '.pdf')
        if not os.path.exists(f): fail('%s.pdf missing' % n); continue
        info = subprocess.run(['pdfinfo', f], capture_output=True, text=True).stdout
        pages = int(re.search(r'Pages:\s+(\d+)', info).group(1))
        size = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)', info)
        if pages % 2: fail('%s.pdf has %d pages (must be even)' % (n, pages))
        if not (abs(float(size.group(1)) - 595.28) < 1 and abs(float(size.group(2)) - 841.89) < 1): fail('%s.pdf is not A4' % n)
        if 'Lexend' not in subprocess.run(['pdffonts', f], capture_output=True, text=True).stdout: fail('%s.pdf does not use Lexend' % n)
        pdfs[n] = pages

    # ---- roles log ----
    log = {}
    for n in ('read', 'exercises'):
        f = os.path.join(ch, n + '.roles')
        log[n] = [l.split() for l in open(f).read().splitlines()] if os.path.exists(f) else []
        if not log[n]: fail('%s.roles missing: build with tectonic (school.sty writes it)' % n)
    def count(n, kind): 
        d = {}
        for l in log[n]:
            if len(l) >= 3 and l[0] == kind: d[l[1]] = d.get(l[1], 0) + 1
        return d
    if not any(l[0] == 'TABLE' and l[-1] == '1' for l in log['read']): fail('read.pdf has no theme table on page 1 (\\themetable)')
    if not any(l[0] == 'KEY' and l[-1] == '1' for l in log['exercises']): fail('exercises.pdf has no colour key on page 1 (\\themekey)')
    rr, er = count('read', 'ROLE'), count('exercises', 'ROLE')
    for r in enabled:
        if rr.get(r, 0) <= 3: fail('role "%s" is enabled but not used in the sentences of read.pdf' % r)
        if er.get(r, 0) <= 2: fail('role "%s" is enabled but not used in exercises.pdf' % r)
    for r in er:
        if r not in rr: fail('exercises.pdf uses role "%s" that read.pdf never shows' % r)

    # ---- pictures ----
    pics = os.path.join(os.path.dirname(ch), 'school', 'pics')
    seen = {'read': set(), 'exercises': set()}
    for n in ('read', 'exercises'):
        per = {}
        for l in log[n]:
            if l[0] == 'PIC' and len(l) >= 3:
                key = (l[1], l[2]); per[key] = per.get(key, 0) + 1; seen[n].add(l[1])
                if not os.path.exists(os.path.join(pics, l[1] + '.png')): fail('picture %s.png is not in school/pics' % l[1])
        for (name, page), c in per.items():
            if c > 1: fail('%s.pdf: picture "%s" is used %d times on page %s (one picture per item, never repeated on a page)' % (n, name, c, page))
    for name in sorted(seen['exercises'] - seen['read']): fail('exercises.pdf shows picture "%s" that read.pdf never showed' % name)

    # ---- words: exercises only from read ----
    def words(n):
        t = subprocess.run(['pdftotext', os.path.join(ch, n + '.pdf'), '-'], capture_output=True, text=True).stdout
        return set(w.lower() for w in re.findall(r"[A-Za-zÄÖÜäöüß]+", t))
    if len(pdfs) == 2:
        allow = {'exercises', 'übungen', 'colours', 'farben', 'say', 'it', 'then', 'write', 'sag', 'es', 'dann', 'schreib', 'read', 'lesen'}
        af = os.path.join(ch, 'check-allow.txt')
        if os.path.exists(af): allow |= set(open(af, encoding='utf-8').read().lower().split())
        missing = sorted(words('exercises') - words('read') - allow)
        if missing: fail('exercises.pdf has words read.pdf does not show (THE RULE): %s' % ', '.join(missing))
    if not glob.glob(os.path.join(ch, '*.md')): warn('no chapter guide (chNN-slug.md) with the coverage table yet')

    for w in warns: print('WARN ', w)
    for f in fails: print('FAIL ', f)
    if not fails:
        print('PASS  %s: read %s pages, exercises %s pages; roles %s; theme table on page 1; colour key on exercises page 1; no repeated pictures; exercise words all in read.pdf'
              % (os.path.basename(ch), pdfs.get('read'), pdfs.get('exercises'), ','.join(enabled)))
        print('NOW LOOK at every page:  pdftoppm -r 60 -png read.pdf /tmp/x  (and exercises.pdf) -- wraps, gaps, pictures')
    sys.exit(1 if fails else 0)

main()
