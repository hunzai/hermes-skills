#!/usr/bin/env python3
"""sheet.py — one markdown question (or answer) sheet → one clean A4 PDF.

    python3 sheet.py --input questions.md --output questions.pdf [--one-page]
    python3 sheet.py --input answers.md --output answers.pdf --answers

Input: `# Title`, optional plain lines before the first item (shown small under the title, e.g. "Name: ___"),
then numbered items `1. …`. After an item, `<!-- lines: N -->` sets its ruled answer lines (default 3;
`--answers` draws none). Inline markdown in items (bold, italics) is kept. pandoc converts each item's text to
LaTeX; tectonic (XeLaTeX) typesets the page. `--one-page` fails (exit 1) if the PDF has more than one page.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / 'templates' / 'sheet.latex'
ITEM = re.compile(r'^\s*(\d+)[.)]\s+(.*)$')
LINES = re.compile(r'<!--\s*lines:\s*(\d+)\s*-->')


def parse(md: str):
    title, header, items = '', [], []
    for line in md.splitlines():
        if line.startswith('# ') and not title:
            title = line[2:].strip()
            continue
        m = ITEM.match(line)
        if m:
            items.append({'text': m.group(2).strip(), 'lines': None})
            continue
        n = LINES.search(line)
        if n and items:
            items[-1]['lines'] = int(n.group(1))
        elif line.strip() and items and not n:
            items[-1]['text'] += ' ' + line.strip()
        elif line.strip() and not items:
            header.append(line.strip())
    if not title or not items:
        raise SystemExit('sheet needs a "# Title" line and numbered items "1. …"')
    return title, header, items


def to_latex(text: str) -> str:
    r = subprocess.run(['pandoc', '-f', 'markdown', '-t', 'latex', '--wrap=none'], input=text, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('pandoc failed: ' + r.stderr)
    return r.stdout.strip()


def pages(pdf: Path) -> int:
    if shutil.which('pdfinfo'):
        out = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        if m:
            return int(m.group(1))
    return len(re.findall(rb'/Type\s*/Page[^s]', pdf.read_bytes()))


def build(src: Path, out: Path, answers=False) -> Path:
    title, header, items = parse(src.read_text())
    body = '\n'.join('\\item %s%s' % (to_latex(i['text']),
                                      '' if answers else '\n\\answerlines{%d}' % (3 if i['lines'] is None else i['lines']))
                     for i in items)
    tex = (TEMPLATE.read_text().replace('@TITLE@', to_latex(title))
           .replace('@HEADER@', ' \\\\ '.join(to_latex(h) for h in header) or '~').replace('@ITEMS@', body))
    engine = shutil.which('tectonic')
    if not engine:
        raise SystemExit('tectonic is not on PATH')
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'sheet.tex'
        t.write_text(tex)
        r = subprocess.run([engine, '--keep-logs', '-o', tmp, str(t)], capture_output=True, text=True)
        if r.returncode:
            log = Path(tmp) / 'sheet.log'
            raise SystemExit('tectonic failed:\n' + (log.read_text(errors='ignore')[-2500:] if log.exists() else (r.stderr or r.stdout)[-2000:]))
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(tmp) / 'sheet.pdf', out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--input', '-i', type=Path, required=True)
    ap.add_argument('--output', '-o', type=Path, required=True)
    ap.add_argument('--answers', action='store_true', help='no answer lines (the answer key)')
    ap.add_argument('--one-page', action='store_true', help='fail if the sheet runs onto a second page')
    a = ap.parse_args(argv)
    out = build(a.input, a.output, a.answers)
    n = pages(out)
    print('%s (%d page%s)' % (out, n, '' if n == 1 else 's'))
    if a.one_page and n != 1:
        print('sheet is %d pages — shorten it or use fewer answer lines' % n, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
