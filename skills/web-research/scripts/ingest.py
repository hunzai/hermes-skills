#!/usr/bin/env python3
"""
web-research/scripts/ingest.py — normalize supplied sources into one corpus + a manifest.

This is the source-reader for the web-research skill: it turns whatever local
material the user supplies into a single, ordered corpus the research step can
read alongside the topic. The topic itself and any web research are handled by
the skill (through the Hermes web tools) — this script
only normalizes files that already exist on disk.

Input (a single path):
  - a .txt / .md / .markdown / .text file   -> read as UTF-8 text
  - a .pdf file                             -> extracted via system `pdftotext`
  - a .docx file                            -> extracted via python-docx
  - a folder                                -> every supported text file beneath
                                               it (sorted), each a separate source

Websites are NOT fetched here. Extract them with the Hermes `web_extract` tool first,
then point this script at the folder of crawled markdown.

Output (written under --out, default <input-or-cwd>/.ingest):
  corpus.txt    concatenated text, each source preceded by a labelled marker
  sources.json  ordered [{index, path, title, chars, start, end}] with char
                offsets into corpus.txt — so the research step can attribute
                claims back to the sources they came from.

No silent fallbacks: a missing extractor (pdftotext / python-docx) or an
unreadable file is a hard error, surfaced to the operator.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".text"}
SUPPORTED = TEXT_SUFFIXES | {".pdf", ".docx"}
SOURCE_MARKER = "\n\n===== SOURCE {n}: {title} =====\n\n"


def read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def read_pdf(path: Path) -> str:
    from shutil import which
    if which("pdftotext") is None:
        sys.exit(f"cannot read {path.name}: 'pdftotext' (poppler-utils) is not "
                 "on PATH. Install it (e.g. `apt install poppler-utils`) or "
                 "convert the PDF to text/markdown first.")
    proc = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"pdftotext failed on {path.name}: {proc.stderr.strip()}")
    return proc.stdout


def read_docx(path: Path) -> str:
    try:
        import docx  # python-docx
    except ImportError:
        sys.exit(f"cannot read {path.name}: python-docx is not installed. "
                 "Run the skill's scripts/setup.sh.")
    document = docx.Document(str(path))
    return "\n".join(p.text for p in document.paragraphs)


def extract(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return read_text_file(path)
    if suffix == ".pdf":
        return read_pdf(path)
    if suffix == ".docx":
        return read_docx(path)
    sys.exit(f"unsupported file type: {path.name} ({suffix or 'no suffix'})")


def derive_title(path: Path, text: str) -> str:
    """First markdown H1, else a humanized filename stem."""
    for line in text.splitlines():
        m = re.match(r"#\s+(.+)", line.strip())
        if m:
            return m.group(1).strip()
        if line.strip():
            break
    return re.sub(r"[-_]+", " ", path.stem).strip().title()


def collect_inputs(input_path: Path) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() not in SUPPORTED:
            sys.exit(f"unsupported file type: {input_path.name}")
        return [input_path]
    if input_path.is_dir():
        files = sorted(
            p for p in input_path.rglob("*")
            if p.is_file()
            and p.suffix.lower() in SUPPORTED
            and not any(part.startswith(".") for part in p.relative_to(input_path).parts)
        )
        if not files:
            sys.exit(f"no supported files (.txt/.md/.pdf/.docx) found under {input_path}")
        return files
    sys.exit(f"input path does not exist: {input_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="a text/pdf/docx file or a folder")
    ap.add_argument("--out", type=Path, default=None,
                    help="output dir for corpus.txt + sources.json "
                         "(default: <input parent>/.ingest)")
    args = ap.parse_args()

    input_path = args.input.resolve()
    out_dir = (args.out or (input_path.parent if input_path.is_file() else input_path) / ".ingest").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    files = collect_inputs(input_path)

    corpus_parts: list[str] = []
    sources: list[dict] = []
    cursor = 0
    for i, path in enumerate(files):
        text = extract(path).strip()
        if not text:
            print(f"  warn: {path.name} produced no text — skipped")
            continue
        title = derive_title(path, text)
        marker = SOURCE_MARKER.format(n=i + 1, title=title)
        block = marker + text
        start = cursor
        cursor += len(block)
        corpus_parts.append(block)
        sources.append({
            "index": len(sources),
            "path": str(path),
            "title": title,
            "chars": len(text),
            "start": start,
            "end": cursor,
        })

    if not sources:
        sys.exit("no readable text extracted from input")

    corpus = "".join(corpus_parts).lstrip("\n")
    (out_dir / "corpus.txt").write_text(corpus, encoding="utf-8")
    (out_dir / "sources.json").write_text(
        json.dumps(sources, indent=2, ensure_ascii=False), encoding="utf-8")

    total_chars = sum(s["chars"] for s in sources)
    print(f"out:     {out_dir}")
    print(f"sources: {len(sources)}")
    for s in sources:
        print(f"  [{s['index']}] {s['title']}  ({s['chars']} chars)")
    print(f"corpus:  {total_chars} chars  (~{max(1, total_chars // 1800)} pages "
          "at ~1800 chars/page)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
