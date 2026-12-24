#!/usr/bin/env python3
"""Check one chapter of a course built in the school style. Builds both PDFs, then verifies.

usage: check_chapter.py <chapter-dir> [--no-build]

FAIL (exit 1) when:
  - a TEMPLATE-CONTENT line is left in read.tex / exercises.tex / theme.tex
  - a chapter file uses colour directly (\\color, \\textcolor, \\colorbox, \\definecolor ...): all colour goes through roles
  - read.tex or exercises.tex does not load ../school/school and \\input{theme} (colours must come from ONE theme.tex)
  - read.tex or exercises.tex lacks \\documentkind{..}{..} (big heading = what the document is: Learning / Exercises), or both say the same
  - a PDF is not A4, or does not use Lexend
  - PAGE BUDGET: read.pdf is not exactly 2 pages, or exercises.pdf is not 2 or 4 pages (squeeze: small type, small pictures)
  - SMALL: read.pdf has body type over 14 pt, or a row picture over 11 mm
  - HAND-DRAWN CONCEPT: read.pdf has no \\concept{..} illustration that explains the idea with pictures and wobbly arrows
  - BUILDS ON: no syllabus.md in the course folder; the chapter guide chNN-slug.md is missing, still has TEMPLATE-CONTENT, or has no
    "## Builds on" section that names the syllabus row and the previous chapter's folder; read.pdf reuses less than 25% of the
    previous chapter's words (each lesson builds on the one before)
  - theme.tex lacks a grammar-name \\rolelabel per role, or has fewer than 4 \\themesent rows
  - read.pdf has no theme table on page 1, or exercises.pdf has no colour key on page 1
  - a role enabled in theme.tex is never used in the sentences of read.pdf or of exercises.pdf
  - exercises.pdf uses a role that read.pdf does not use
  - a picture file is missing, a picture is used twice on one page, or an exercise picture was never shown in read.pdf
  - exercises.pdf contains a word that read.pdf does not contain (THE RULE)
  - GRAMMAR (G17, check_grammar.py): a subject and verb that disagree anywhere (also in word prompts and scrambled words: she have), English and
    German of a row that are not the same sentence, a/an errors, a scramble that gives the answer away or is already correct German, a gap with
    two right answers, an English/German hint list that does not cover the same forms, a structure never taught, no independent grammar-audit.md
  - RESEARCH (G19, check_research.py): <learning>/research/latest/ holds a file that research/digest.md does not record, or the chapter
    guide has no "## Research" section
WARN: Overfull \\hbox over 3 pt (text wider than its column), missing chapter guide.
"""
import os, re, subprocess, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_grammar
import check_research

READ_PAGES, EX_MAX = 2, 4
TEXT_MAX_PT, PIC_MAX_MM = 14.5, 11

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

    # ---- grammar (G17): every sentence shown is correct, EN and DE the same, one right answer, independently reviewed ----
    gf_, gw_, _ = check_grammar.run(ch)
    for x in gf_: fail(x)
    for x in gw_: warn(x)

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
        if n == 'read' and pages != READ_PAGES: fail('read.pdf has %d pages: the learning material must be exactly %d (squeeze: \\readmode, small type, small pictures)' % (pages, READ_PAGES))
        if n == 'exercises' and (pages > EX_MAX or pages % 2): fail('exercises.pdf has %d pages: at most %d, and even (2 or 4)' % (pages, EX_MAX))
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
    bigpics = set()
    for n in ('read', 'exercises'):
        per = {}
        for l in log[n]:
            if l[0] in ('PIC', 'CPIC') and len(l) >= 4:
                key = (l[1], l[-1]); per[key] = per.get(key, 0) + 1; seen[n].add(l[1])
                if n == 'read' and l[0] == 'PIC' and float(l[2]) > PIC_MAX_MM: bigpics.add('%s %s mm' % (l[1], l[2]))
                if not os.path.exists(os.path.join(pics, l[1] + '.png')): fail('picture %s.png is not in school/pics' % l[1])
        for (name, page), c in per.items():
            if c > 1: fail('%s.pdf: picture "%s" is used %d times on page %s (one picture per item, never repeated on a page)' % (n, name, c, page))
    if bigpics: fail('read.pdf: row pictures over %d mm (%s): small pictures only, use \\readmode' % (PIC_MAX_MM, ', '.join(sorted(bigpics))))
    for name in sorted(seen['exercises'] - seen['read']): fail('exercises.pdf shows picture "%s" that read.pdf never showed' % name)

    # ---- squeezed learning page: small type, a hand-drawn concept illustration ----
    if not any(l[0] == 'CONCEPT' for l in log['read']): fail('read.pdf has no \\concept{..} illustration: draw the idea (pictures joined by hand-drawn arrows), do not only list sentences')
    if os.path.exists(os.path.join(ch, 'read.pdf')):
        bb = subprocess.run(['pdftotext', '-bbox', os.path.join(ch, 'read.pdf'), '-'], capture_output=True, text=True).stdout
        big = [(float(h) / 1.245) for y0, h in ((m.group(1), float(m.group(2)) - float(m.group(1))) for m in re.finditer(r'yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)"', bb)) if float(y0) > 88 and h / 1.245 > TEXT_MAX_PT]
        if big: fail('read.pdf has body type of about %.0f pt (at most %.0f pt): use \\readmode and small sizes' % (max(big), TEXT_MAX_PT))

    # ---- builds on the syllabus and on the previous chapter ----
    course = os.path.dirname(ch); name = os.path.basename(ch)
    if not os.path.exists(os.path.join(course, 'syllabus.md')): fail('no syllabus.md in the course folder: every lesson is built on the syllabus')
    root = os.path.dirname(course)
    for x in check_research.run(root): fail(x)
    gf = os.path.join(ch, name + '.md')
    mnum = re.match(r'ch(\d+)-', name)
    if not os.path.exists(gf): fail('no chapter guide %s.md (it holds "Builds on" and the coverage table)' % name)
    else:
        g = open(gf, encoding='utf-8').read()
        for x in check_research.guide_fails(root, g): fail(x)
        if 'TEMPLATE-CONTENT' in g: fail('%s.md still has the TEMPLATE-CONTENT line' % name)
        mb = re.search(r'^##\s+Builds on\s*$(.*?)(?=^##\s|\Z)', g, re.S | re.M)
        if not mb: fail('%s.md has no "## Builds on" section (which syllabus row, which earlier chapter)' % name)
        else:
            sec = mb.group(1).lower()
            if 'syllabus' not in sec: fail('%s.md "Builds on" does not name the syllabus row this lesson comes from' % name)
            if mnum and int(mnum.group(1)) > 1:
                prev = sorted(d for d in os.listdir(course) if d.startswith('ch%02d-' % (int(mnum.group(1)) - 1)))
                if prev and prev[0].lower() not in sec: fail('%s.md "Builds on" does not name the previous chapter (%s) and what is carried over from it' % (name, prev[0]))
                if prev and os.path.exists(os.path.join(course, prev[0], 'read.pdf')) and os.path.exists(os.path.join(ch, 'read.pdf')):
                    def vocab(path):
                        t = subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True).stdout
                        return set(w.lower() for w in re.findall(r"[A-Za-zÄÖÜäöüß]{3,}", t))
                    pv, cv = vocab(os.path.join(course, prev[0], 'read.pdf')) - {'learning', 'lernen', 'examples', 'beispiele', 'how', 'der', 'die', 'das', 'und'}, vocab(os.path.join(ch, 'read.pdf'))
                    if pv and len(pv & cv) / len(pv) < 0.25: fail('read.pdf reuses only %d%% of the words of %s (at least 25%%: each lesson builds on the one before; bring its sentences back)' % (100 * len(pv & cv) // len(pv), prev[0]))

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

    for w in warns: print('WARN ', w)
    for f in fails: print('FAIL ', f)
    if not fails:
        print('PASS  %s: read %s pages, exercises %s pages; roles %s; theme table on page 1; colour key on exercises page 1; no repeated pictures; exercise words all in read.pdf'
              % (os.path.basename(ch), pdfs.get('read'), pdfs.get('exercises'), ','.join(enabled)))
        print('NOW LOOK at every page:  pdftoppm -r 60 -png read.pdf /tmp/x  (and exercises.pdf) -- wraps, gaps, pictures')
    sys.exit(1 if fails else 0)

main()
