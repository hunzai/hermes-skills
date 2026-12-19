#!/usr/bin/env python3
"""Start a chapter in the locked school style.

usage: new_chapter.py <course-dir> <chNN-slug> --num N --en "I like …" --de "Ich mag …"
       new_chapter.py <course-dir>        (only refresh <course-dir>/school/: after a style fix or new pictures)

- Copies school.sty, fonts/ and any missing pictures from this skill into <course-dir>/school/
  (school.sty and fonts are refreshed every time, so a style fix reaches the whole course;
  pictures are only added, never overwritten).
- Creates <course-dir>/<chNN-slug>/ with theme.tex, read.tex, exercises.tex and the guide chNN-slug.md ("Builds on" + coverage table) from templates/.
  Every template starts with a TEMPLATE-CONTENT line: replace the example content and delete it (also in the guide);
  scripts/check_chapter.py fails while one is left.
"""
import argparse, os, shutil, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('course_dir'); ap.add_argument('chapter', nargs='?')
    ap.add_argument('--num'); ap.add_argument('--en'); ap.add_argument('--de')
    a = ap.parse_args()
    school = os.path.join(a.course_dir, 'school')
    os.makedirs(os.path.join(school, 'fonts'), exist_ok=True)
    os.makedirs(os.path.join(school, 'pics'), exist_ok=True)
    shutil.copy(os.path.join(HERE, 'school.sty'), school)
    for f in os.listdir(os.path.join(HERE, 'fonts')):
        shutil.copy(os.path.join(HERE, 'fonts', f), os.path.join(school, 'fonts'))
    added = 0
    for f in os.listdir(os.path.join(HERE, 'pics')):
        dst = os.path.join(school, 'pics', f)
        if not os.path.exists(dst):
            shutil.copy(os.path.join(HERE, 'pics', f), dst); added += 1
    if not a.chapter:
        print('school/ refreshed (+%d pictures); no chapter created' % added); return
    if not (a.num and a.en and a.de): sys.exit('--num, --en and --de are required with a chapter name')
    ch = os.path.join(a.course_dir, a.chapter)
    if os.path.exists(ch) and os.listdir(ch):
        sys.exit('refusing: %s already has files (nothing is overwritten)' % ch)
    os.makedirs(ch, exist_ok=True)
    for t in ('theme.tex', 'read.tex', 'exercises.tex'):
        s = open(os.path.join(HERE, 'templates', t), encoding='utf-8').read()
        s = s.replace('@NUM@', a.num).replace('@TITLE_EN@', a.en).replace('@TITLE_DE@', a.de)
        open(os.path.join(ch, t), 'w', encoding='utf-8').write(s)
    g = open(os.path.join(HERE, 'templates', 'chapter-guide.md'), encoding='utf-8').read()
    g = g.replace('@NUM@', a.num).replace('@TITLE_EN@', a.en)
    open(os.path.join(ch, a.chapter + '.md'), 'w', encoding='utf-8').write(g)
    print('school/ refreshed (+%d pictures); chapter files in %s (theme.tex, read.tex, exercises.tex, %s.md)' % (added, ch, a.chapter))

main()
