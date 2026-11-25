#!/usr/bin/env python3
r"""
Compile a chaptered markdown book into a calmly typeset A4 PDF.

Walks ANY project folder containing `NN_<slug>/chapter.md` chapters
(images at `NN_<slug>/images/*.jpg`, legacy `visuals/images/` still
supported), places each illustration under its chapter title via a
raw-LaTeX `\chapterimage{...}` block, then runs:

    pandoc <assembled.md>
      --template templates/book.latex
      --pdf-engine=tectonic
      -o <project-folder>/book.pdf

The first chapter (lowest-numbered, e.g. `00_preface`) is treated as
front matter: its illustration becomes the cover image and its H1
becomes the book title (split on " — " into title + subtitle). The
preface chapter heading is then re-titled "Preface" so the book title
does not appear twice.

Outputs are named after the project slug (the folder under `outputs/`),
so the files identify the book: `<slug>.pdf`, `<slug>.md`, `<slug>.tex`
(e.g. `how-plants-grow.pdf`). With `--two-column` and no explicit
`--output`, the PDF is written to `<slug>-2col.pdf` so it can sit beside
the single-column build in the same folder.

Theme/config: skill defaults live in config.yaml next to this script's
parent; a project overrides them with `--config <file>` or by placing a
`book.yaml` inside the input folder (deep-merged over the defaults).

CLI:
    python build.py --input <project-folder>/
    python build.py --input <project-folder>/ --output dist/my.pdf
    python build.py --input <...>/ --title "..." --subtitle "..." --author "..."
    python build.py --input <...>/ --config my-theme.yaml
    python build.py --input <...>/ --md-only        # write <slug>.md only
    python build.py --input <...>/ --tex-only       # write <slug>.md + <slug>.tex
    python build.py --input <...>/ --two-column     # writes <slug>-2col.pdf
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("missing dependency: pip install PyYAML")


PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = PLUGIN_ROOT / "templates" / "book.latex"
DIVS_FILTER_PATH = PLUGIN_ROOT / "templates" / "divs-to-environments.lua"
CONFIG_PATH = PLUGIN_ROOT / "config.yaml"

CHAPTER_DIR_RE = re.compile(r"^(\d{2})_(.+)$")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def _font_setup(kind: str, spec: dict) -> str:
    r"""Compose a fontspec \setmainfont / \setmonofont call from a spec dict.

    spec keys:
      family       — fontspec family name (required)
      path         — directory containing the font files (optional)
      extension    — file extension when path is set, e.g. ".ttf" (optional)
      upright/bold/italic/bolditalic — file basenames without extension (optional)

    If `path` is given, the font is loaded by explicit file paths (most
    reliable under tectonic). If not, fontconfig family lookup is used.
    """
    cmd = r"\setmainfont" if kind == "main" else r"\setmonofont"
    family = spec["family"]
    opts: list[str] = []

    if "path" in spec and spec["path"]:
        opts.append(f"Path = {spec['path']}")
        if spec.get("extension"):
            opts.append(f"Extension = {spec['extension']}")
        for face_key, fontspec_key in (
            ("upright", "UprightFont"),
            ("bold", "BoldFont"),
            ("italic", "ItalicFont"),
            ("bolditalic", "BoldItalicFont"),
        ):
            if spec.get(face_key):
                opts.append(f"{fontspec_key} = {spec[face_key]}")

    if kind == "main":
        opts.append("Ligatures = TeX")
        opts.append("Numbers = {OldStyle, Proportional}")
    else:
        opts.append("Scale = MatchLowercase")

    opts_str = ",\n  ".join(opts)
    return f"{cmd}{{{family}}}[\n  {opts_str}\n]"


# -------------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------------

def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(override_path: Path | None = None,
                book_root: Path | None = None) -> dict:
    """Plugin config.yaml = theme defaults; a project overrides them via
    --config <file> or a book.yaml inside the input folder (deep-merged)."""
    with CONFIG_PATH.open() as fh:
        cfg = yaml.safe_load(fh)
    candidate = override_path
    if candidate is None and book_root is not None:
        auto = book_root / "book.yaml"
        candidate = auto if auto.is_file() else None
    if candidate is not None:
        if not candidate.is_file():
            sys.exit(f"--config file not found: {candidate}")
        with candidate.open() as fh:
            cfg = _deep_merge(cfg, yaml.safe_load(fh) or {})
        print(f"config override: {candidate}")
    return cfg


def find_chapter_dirs(book_root: Path) -> list[tuple[int, Path]]:
    """Return [(num, path), ...] sorted by num for every NN_<slug> folder."""
    out: list[tuple[int, Path]] = []
    for entry in sorted(book_root.iterdir()):
        if not entry.is_dir():
            continue
        m = CHAPTER_DIR_RE.match(entry.name)
        if not m:
            continue
        out.append((int(m.group(1)), entry))
    out.sort(key=lambda t: t[0])
    return out


def find_chapter_image(chapter_dir: Path) -> Path | None:
    """Look for the first illustration in <chapter>/images/, then fall back
    to the legacy <chapter>/visuals/images/ layout."""
    for candidate in (chapter_dir / "images", chapter_dir / "visuals" / "images"):
        if candidate.is_dir():
            for f in sorted(candidate.iterdir()):
                if f.is_file() and f.suffix.lower() in IMAGE_EXTS:
                    return f.resolve()
    return None


def split_title(h1: str) -> tuple[str, str | None]:
    """Split 'Title — Subtitle' on em-dash; returns (title, subtitle?)."""
    # Try em-dash with surrounding spaces, then plain em-dash, then '--'
    for sep in (" — ", " – ", " -- "):
        if sep in h1:
            t, s = h1.split(sep, 1)
            return t.strip(), s.strip()
    return h1.strip(), None


def extract_first_h1(md_text: str) -> tuple[str, int, int] | None:
    """Find the first H1 line. Returns (title, line_start, line_end_excl) or None."""
    m = re.search(r"^# +(.+?)[ \t]*$", md_text, flags=re.MULTILINE)
    if not m:
        return None
    return (m.group(1).strip(), m.start(), m.end())


def replace_h1(md_text: str, new_title: str) -> str:
    """Rewrite the first H1's title text, leave everything else untouched."""
    return re.sub(r"^# +.+?[ \t]*$", f"# {new_title}", md_text, count=1, flags=re.MULTILINE)


def inject_chapter_image(md_text: str, image_path: Path) -> str:
    r"""Insert a raw-LaTeX \chapterimage{...} block right after the first H1."""
    m = re.search(r"^# +.+?[ \t]*$", md_text, flags=re.MULTILINE)
    if not m:
        # No H1: just prepend
        head = f"```{{=latex}}\n\\chapterimage{{{image_path}}}\n```\n\n"
        return head + md_text
    insert_at = m.end()
    block = f"\n\n```{{=latex}}\n\\chapterimage{{{image_path}}}\n```"
    return md_text[:insert_at] + block + md_text[insert_at:]


def rewrite_inline_image_paths(md_text: str, chapter_dir: Path) -> str:
    """Rewrite relative image paths in pandoc image syntax to absolute paths.

    When chapters are concatenated into a single book.md, relative paths like
    `![alt](images/X.jpg)` are no longer resolvable — book.md lives one level
    above the chapter folders, not inside them. Pandoc emits "could not fetch
    resource" warnings and silently drops the image (only the alt text is
    rendered). The chapterimage and cover-image use absolute paths and so
    have always worked; this fix gives inline images the same treatment.
    """
    pattern = re.compile(r"(!\[[^\]]*\])\((images/[^)\s]+)\)")

    def _sub(match: re.Match) -> str:
        prefix, rel_path = match.group(1), match.group(2)
        abs_path = (chapter_dir / rel_path).resolve()
        return f"{prefix}({abs_path})"

    return pattern.sub(_sub, md_text)


def images_to_fullpage_plates(md_text: str) -> str:
    r"""Facing-plate mode: turn each image page into a caption-less full-page plate.

    An image page authored as `## Title\n\n![alt](abs.jpg)` becomes a raw-LaTeX
    `\fullpageplate{abs.jpg}` call (the redundant H2 is dropped — the facing text
    page already carries the chapter/section title, and a full-page plate must
    not show a heading or a "Figure N" caption). Any remaining lone image is
    likewise converted. Run this AFTER rewrite_inline_image_paths so the path is
    absolute.
    """
    def _plate(path: str) -> str:
        return f"```{{=latex}}\n\\fullpageplate{{{path}}}\n```"

    # 1) An H2 immediately followed by a lone image → plate (drop the H2).
    md_text = re.sub(
        r"^##[^\n]*\n\s*\n!\[[^\]]*\]\((?P<path>[^)\s]+)\)[ \t]*$",
        lambda m: _plate(m.group("path")),
        md_text,
        flags=re.MULTILINE,
    )
    # 2) Any remaining lone image paragraph → plate.
    md_text = re.sub(
        r"^!\[[^\]]*\]\((?P<path>[^)\s]+)\)[ \t]*$",
        lambda m: _plate(m.group("path")),
        md_text,
        flags=re.MULTILINE,
    )
    # 3) Collapse runs of blank \newpage so a dropped block leaves no blank page.
    md_text = re.sub(r"(?:\\newpage\s*){2,}", "\\\\newpage\n\n", md_text)
    return md_text


def strip_first_image_block(md_text: str) -> str:
    r"""Remove the first `## Title\n\n![alt](path)` block (used for the cover
    chapter in facing-plate mode, so the cover image is not repeated in the body
    — it already appears on the title page)."""
    return re.sub(
        r"^##[^\n]*\n\s*\n!\[[^\]]*\]\([^)\s]+\)[ \t]*\n",
        "",
        md_text,
        count=1,
        flags=re.MULTILINE,
    )


def images_to_halfpage(md_text: str) -> str:
    r"""Half-page mode: pin each section's image to the top of its page.

    Pandoc renders `![alt](path)` as a floating `figure` with a "Figure N"
    caption. Floats migrate to the next page when they don't fit, which in a
    tight image-plus-bilingual-text page detaches the image from its section
    (the image ends up over the *next* section's text). A picture book needs
    the opposite: a fixed, caption-less half-page image sitting at the TOP of
    its own page with the bilingual text directly below.

    This rewrite (run AFTER paths are made absolute) moves a section's lone
    inline image ABOVE its `## Heading` and turns it into a non-floating
    `\halfpageimage{...}` block — so every page reads image-top, text-below,
    deterministically, with no float migration and no "Figure N" label.
    """
    def _block(path: str) -> str:
        return f"```{{=latex}}\n\\halfpageimage{{{path}}}\n```"

    # 1) "## Heading\n\n![alt](path)" → image block, then the heading.
    md_text = re.sub(
        r"^(?P<h>##[^\n]*)\n\s*\n!\[[^\]]*\]\((?P<path>[^)\s]+)\)[ \t]*$",
        lambda m: f"{_block(m.group('path'))}\n\n{m.group('h')}",
        md_text,
        flags=re.MULTILINE,
    )
    # 2) Any remaining lone image paragraph → non-floating block in place.
    md_text = re.sub(
        r"^!\[[^\]]*\]\((?P<path>[^)\s]+)\)[ \t]*$",
        lambda m: _block(m.group("path")),
        md_text,
        flags=re.MULTILINE,
    )
    return md_text


def defuse_vfill_footnotes(md_text: str) -> str:
    r"""Half-page mode: stop page-bottom footnotes from ejecting to a blank page.

    Chapters anchor their page-bottom footnote footer with a raw `\vfill`
    (designed for the old one-section-per-page layout, where the section had a
    whole page to itself). In half-page mode the image + bilingual text already
    fill most of the page, so `\vfill` has no room and LaTeX pushes the entire
    footnote block onto the next page — leaving a near-blank page carrying only
    the footnote. Replacing `\vfill` with a fixed small gap lets the footnote
    sit directly under the text on the same page.
    """
    return re.sub(
        r"\\vfill\s*\n(\\noindent\{\\footnotesize)",
        r"\\vspace{10pt}\n\1",
        md_text,
    )


COVER_META_RE = re.compile(
    r"<!--\s*(?P<key>subtitle|epigraph)\s*:\s*(?P<val>.+?)\s*-->",
    re.DOTALL,
)


def extract_cover_meta(cover_text: str) -> dict[str, str]:
    r"""Read author-owned title-page metadata from the cover chapter.

    The author writes the title-page subtitle and the inspiring,
    attributed quote as HTML-comment markers at the top of the cover chapter
    (`<!-- subtitle: ... -->`, `<!-- epigraph: ... -->`). The publisher reads
    them so the author OWNS the title page — no manual `--subtitle`/`--epigraph`
    needed. CLI flags still override. The book title itself stays the cover H1.
    """
    out: dict[str, str] = {}
    for m in COVER_META_RE.finditer(cover_text):
        out[m.group("key")] = m.group("val").strip()
    return out


def strip_cover_meta(md_text: str) -> str:
    """Remove the title-page metadata comment markers from rendered output."""
    return re.sub(r"[ \t]*<!--\s*(?:subtitle|epigraph)\s*:.*?-->[ \t]*\n?",
                  "", md_text, flags=re.DOTALL)


def h1_to_kicker(md_text: str) -> str:
    r"""Half-page mode: turn the Part H1 into a compact kicker line.

    Picture-book Parts are authored as `# Part Title\n\n\newpage\n\n## Section`.
    Rendered as a LaTeX \chapter, the Part title becomes a \Huge banner that
    either eats a whole near-blank divider page or (on its first content page)
    pushes the half-page image + bilingual text + footnote over the edge. Worse,
    in an RTL/Urdu edition the `bidi` package overrides titlesec, so the chapter
    size can't be tamed the normal way.

    This rewrite replaces the first H1 (and the \newpage after it) with a small
    raw-LaTeX kicker line plus a TOC entry — no \chapter at all. The Part title
    now leads its first section compactly (no wasted divider page), the table of
    contents still lists every Part, and `bidi` has nothing to clobber. Each
    Part still starts on a fresh page because the previous Part's last section
    ends with its own \newpage.
    """
    def _repl(m: re.Match) -> str:
        title = m.group("t").strip()
        return (
            "```{=latex}\n"
            f"\\phantomsection\\addcontentsline{{toc}}{{chapter}}{{{title}}}\n"
            f"{{\\noindent\\normalsize\\bfseries\\scshape\\color{{earthTan}}{title}}}"
            "\\par\\smallskip\n"
            "```"
        )

    return re.sub(
        r"(?m)\A\s*\# +(?P<t>.+?)[ \t]*\n(?:\s*\n\\newpage[ \t]*\n)?",
        _repl,
        md_text,
        count=1,
    )


def assemble_book_markdown(
    chapters: list[tuple[int, Path]],
    *,
    cover_chapter_num: int = 0,
    front_matter_title: str = "Preface",
    facing_plates: bool = False,
    half_page: bool = False,
) -> tuple[str, str | None, str | None, Path | None]:
    r"""
    Read every chapter.md, inject the per-chapter image, return:
        (assembled_markdown, book_title, book_subtitle, cover_image_path)

    The first chapter (cover_chapter_num) is treated specially:
      - its illustration is returned as cover_image and NOT injected into the body
      - its H1 is returned as the book title (split on em-dash → title + subtitle)
      - its H1 is rewritten in the body to `front_matter_title` ("Preface")

    half_page mode (bilingual picture-book layout): the per-chapter
    `\chapterimage` opener is NOT injected — each section's own inline
    `![](images/..)` already sits half-page at the top of its page, with the
    bilingual two-column text below it. The near-blank Part-title divider is
    also collapsed so the Part title leads its first section. This is the fix
    for the "same image shown full-page, then again half-page" duplication.
    """
    sections: list[str] = []
    book_title: str | None = None
    book_subtitle: str | None = None
    cover_image: Path | None = None

    for num, chapter_dir in chapters:
        md_path = chapter_dir / "chapter.md"
        if not md_path.is_file():
            print(f"  [skip] {chapter_dir.name}: no chapter.md", file=sys.stderr)
            continue

        text = md_path.read_text(encoding="utf-8")
        # Drop the author-owned title-page metadata markers (read separately
        # in main()) so they never render in the body.
        text = strip_cover_meta(text)
        # Rewrite inline `![alt](images/X.jpg)` paths to absolute so pandoc
        # can resolve them from book.md (which lives one level above the
        # chapter folders). chapterimage + cover-image already use absolute
        # paths via LaTeX commands.
        text = rewrite_inline_image_paths(text, chapter_dir)
        image = find_chapter_image(chapter_dir)

        if num == cover_chapter_num:
            # Pull the cover title from the H1
            h1 = extract_first_h1(text)
            if h1:
                book_title, book_subtitle = split_title(h1[0])
            cover_image = image
            # Re-title the front-matter chapter so the book title does not
            # appear a second time as a chapter heading.
            text = replace_h1(text, front_matter_title)
            # Don't inject the image into the body — it's on the cover.
            if half_page:
                # Compact kicker title (no empty "Preface" divider page) and
                # pin the cover chapter's inline image (e.g. how-to-use)
                # half-page, non-floating, caption-less.
                text = h1_to_kicker(text)
                text = images_to_halfpage(text)
                text = defuse_vfill_footnotes(text)
            if facing_plates:
                # Facing-plate mode also strips the cover image *page* from the
                # body so the cover is not repeated below the title page, and
                # drops the page breaks so the front-matter heading and the
                # how-to-use text share a single page (no blank opener).
                text = strip_first_image_block(text)
                text = re.sub(r"^\\newpage[ \t]*$", "", text, flags=re.MULTILINE)
                text = re.sub(r"\n{3,}", "\n\n", text)
        else:
            if facing_plates:
                # Drop the \newpage directly after the chapter H1 so the first
                # text section shares the page with the chapter title — no
                # near-blank opener page. The \newpage before each image is kept
                # so the plate still lands on its own facing page.
                text = re.sub(r"(?m)^(\# [^\n]*)\n\s*\\newpage[ \t]*\n",
                              r"\1\n", text, count=1)
                # Full-page plates instead of an opener banner + captioned figure.
                text = images_to_fullpage_plates(text)
            elif half_page:
                # Half-page bilingual layout: the Part H1 becomes a compact
                # kicker (no \chapterimage opener, no empty divider page) and
                # each section's inline image is pinned non-floating +
                # caption-less to the top of its own page, bilingual text below.
                text = h1_to_kicker(text)
                text = images_to_halfpage(text)
                text = defuse_vfill_footnotes(text)
            elif image is not None:
                text = inject_chapter_image(text, image)

        sections.append(text.rstrip() + "\n")

    # Pandoc joins H1s into chapters; insert a hard break between them
    # so footnote definitions in chapter N never bleed into chapter N+1.
    assembled = "\n\n".join(sections)
    return assembled, book_title, book_subtitle, cover_image


# -------------------------------------------------------------------------
# Pandoc invocation
# -------------------------------------------------------------------------

def build_pandoc_cmd(
    *,
    cfg: dict,
    md_path: Path,
    out_path: Path,
    tex_only: bool,
    title: str,
    subtitle: str | None,
    author: str,
    lang: str,
    cover_image: Path | None,
    two_column: bool,
    epigraph: str | None = None,
    facing_plates: bool = False,
    half_page: bool = False,
    has_urdu: bool = False,
    urdufont_setup: str | None = None,
) -> list[str]:
    pandoc = cfg.get("pandoc", "pandoc")
    cmd: list[str] = [
        pandoc,
        str(md_path),
        "--from", "markdown+footnotes+raw_attribute+pipe_tables+yaml_metadata_block+fenced_divs",
        "--to", "latex" if tex_only else "pdf",
        "--template", str(TEMPLATE_PATH),
        # Map fenced Divs (::: classname) to matching LaTeX environments
        # — required so the bilingual / en / de envs defined in book.latex
        # actually get triggered. Without this filter, pandoc strips the
        # ::: fences and emits inner text as plain paragraphs.
        "--lua-filter", str(DIVS_FILTER_PATH),
        "--top-level-division=chapter",
        "--toc",
        "--toc-depth=1",
    ]
    if not tex_only:
        cmd += ["--pdf-engine", cfg.get("pdf_engine", "tectonic")]

    cmd += ["-o", str(out_path)]

    # Variables consumed by templates/book.latex
    def var(k: str, v) -> None:
        cmd.extend(["--variable", f"{k}={v}"])

    var("paper", cfg["paper"])
    var("mainfont_setup", _font_setup("main", cfg["fonts"]["main"]))
    var("monofont_setup", _font_setup("mono", cfg["fonts"]["mono"]))
    if has_urdu:
        var("has_urdu", "true")
        if urdufont_setup:
            var("urdufont_setup", urdufont_setup)
    var("body_size_pt", cfg["body_size_pt"])
    var("line_stretch", cfg["line_stretch"])
    var("margin_side_mm", cfg["margin_side_mm"])
    var("margin_top_mm", cfg["margin_top_mm"])
    var("margin_bottom_mm", cfg["margin_bottom_mm"])
    var("image_width_frac", cfg["image_width_frac"])
    var("column_sep_mm", cfg.get("column_sep_mm", 6))
    var("default_title", cfg.get("default_title", "Untitled book"))
    if two_column:
        var("two_column", "true")
    if facing_plates:
        var("facing_plates", "true")
    if half_page:
        var("half_page", "true")

    for name, hex_code in cfg.get("colors", {}).items():
        var(f"color_{name}", hex_code)

    # Document metadata (these populate $title$, $author$, etc.)
    var("title", title)
    if subtitle:
        var("subtitle", subtitle)
    if epigraph:
        var("epigraph", epigraph)
    if author:
        var("author", author)
    var("date", date.today().isoformat())
    var("lang", lang)

    if cover_image is not None:
        var("cover_image", str(cover_image))

    return cmd


def run(cmd: list[str]) -> None:
    print("→", " ".join(cmd))
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        sys.exit(f"command failed (exit {res.returncode}): {' '.join(cmd)}")


# -------------------------------------------------------------------------
# CLI
# -------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", "-i", dest="book_root", type=Path, required=True,
                    help="path to a project folder containing NN_<slug>/chapter.md chapters")
    ap.add_argument("--config", type=Path, default=None,
                    help="YAML theme/config override, deep-merged over the skill "
                         "config.yaml (default: <input>/book.yaml when present)")
    ap.add_argument("--output", "-o", type=Path, default=None,
                    help="output PDF path (default: <project-folder>/<slug>.pdf, "
                         "or <project-folder>/<slug>-2col.pdf with --two-column)")
    ap.add_argument("--title", default=None,
                    help="override book title (default: H1 of first chapter)")
    ap.add_argument("--subtitle", default=None,
                    help="override book subtitle")
    ap.add_argument("--epigraph", default=None,
                    help="inspiring quote/fact shown on the title page "
                         "(LaTeX allowed, e.g. use \\\\ for a line break). "
                         "Must be real and attributed — never invented.")
    ap.add_argument("--author", default=None,
                    help="override author name")
    ap.add_argument("--lang", default=None,
                    help="document language (default: derived from book-root parent dir)")
    ap.add_argument("--front-matter-title", default="Preface",
                    help="chapter heading shown for the first (cover) chapter (default: Preface)")
    ap.add_argument("--two-column", action="store_true",
                    help="render body in two columns (cover + TOC stay single-column); "
                         "chapter title and illustration span the full text width")
    ap.add_argument("--facing-plates", action="store_true",
                    help="facing-page picture-book layout: each image page becomes a "
                         "caption-less FULL-PAGE plate (facing its text page); no "
                         "chapter-opener banner; the cover image is not repeated in the "
                         "body. Best for image-first bilingual picture books.")
    ap.add_argument("--half-page", action="store_true",
                    help="half-page bilingual picture-book layout: every page is the "
                         "section's own inline image (capped to the upper half of the "
                         "page) with the bilingual two-column text below it. Suppresses "
                         "the duplicated \\chapterimage opener and the near-blank "
                         "Part-title divider page. Use for same-page bilingual picture "
                         "books (image-top, EN-left / other-language-right).")
    ap.add_argument("--md-only", action="store_true",
                    help="write the assembled <slug>.md only; skip pandoc + PDF")
    ap.add_argument("--tex-only", action="store_true",
                    help="write <slug>.md and <slug>.tex; skip the PDF compile")
    args = ap.parse_args()

    book_root = args.book_root.resolve()
    if not book_root.is_dir():
        sys.exit(f"book root is not a directory: {book_root}")

    cfg = load_config(args.config, book_root)

    # Sanity checks
    if not args.md_only:
        if not shutil.which(cfg.get("pandoc", "pandoc")):
            sys.exit(f"pandoc not found on PATH (looked for {cfg.get('pandoc', 'pandoc')!r})")
    if not args.md_only and not args.tex_only:
        engine = cfg.get("pdf_engine", "tectonic")
        if not shutil.which(engine):
            # Allow project-local tectonic
            project_root = book_root
            while project_root != project_root.parent and not (project_root / "tectonic").is_file():
                project_root = project_root.parent
            local_tectonic = project_root / "tectonic"
            if local_tectonic.is_file():
                cfg["pdf_engine"] = str(local_tectonic.resolve())
            else:
                sys.exit(f"PDF engine {engine!r} not found on PATH and no ./tectonic in project tree")

    chapters = find_chapter_dirs(book_root)
    if not chapters:
        sys.exit(f"no NN_<slug> chapter folders found under {book_root}")

    cover_num = chapters[0][0]
    print(f"book root: {book_root}")
    print(f"chapters:  {len(chapters)} (cover: {chapters[0][1].name})")

    md_text, detected_title, detected_subtitle, cover_image = assemble_book_markdown(
        chapters,
        cover_chapter_num=cover_num,
        front_matter_title=args.front_matter_title,
        facing_plates=args.facing_plates,
        half_page=args.half_page,
    )

    # Title-page metadata the author wrote into the cover chapter (subtitle +
    # the inspiring attributed quote). The author owns the title page; CLI
    # flags still override. The book title itself is the cover chapter's H1.
    cover_md = chapters[0][1] / "chapter.md"
    cover_meta = (extract_cover_meta(cover_md.read_text(encoding="utf-8"))
                  if cover_md.is_file() else {})

    title = args.title or detected_title or cfg.get("default_title", "Untitled book")
    subtitle = (args.subtitle if args.subtitle is not None
                else (detected_subtitle or cover_meta.get("subtitle")))
    epigraph = args.epigraph if args.epigraph is not None else cover_meta.get("epigraph")
    author = args.author or cfg.get("default_author", "") or ""
    lang = args.lang or book_root.name or cfg.get("default_lang", "en")

    # Name every output after the project slug (the folder under outputs/) so
    # the files identify the book — e.g. how-plants-grow.pdf, not book.pdf.
    # Layout is outputs/<slug>/<lang>/, so the slug is the parent dir name; fall
    # back to the root's own name for any non-standard layout.
    slug = book_root.parent.name
    if slug in ("", ".", "outputs"):
        slug = book_root.name

    md_out = book_root / f"{slug}.md"
    md_out.write_text(md_text, encoding="utf-8")
    print(f"wrote: {md_out}  ({len(md_text):,} chars)")

    # Urdu / RTL edition detection (additive — leaves EN/DE books untouched).
    # Triggered by --lang ur OR by any ::: ur fenced div in the assembled book.
    has_urdu = (lang == "ur") or ("::: ur" in md_text)
    urdufont_setup = None
    if has_urdu:
        # Resolution order: config fonts.urdu.file -> <walk-up>/fonts/ ->
        # <walk-up>/_references/fonts/ (legacy layout).
        font = None
        cfg_font = (cfg.get("fonts", {}).get("urdu") or {}).get("file")
        if cfg_font:
            cand = Path(cfg_font)
            if not cand.is_absolute():
                cand = (book_root / cand)
            if cand.is_file():
                font = cand.resolve()
        if font is None:
            root = book_root
            while root != root.parent:
                for sub in ("fonts", "_references/fonts"):
                    cand = root / sub / "NotoNastaliqUrdu-Regular.ttf"
                    if cand.is_file():
                        font = cand
                        break
                if font:
                    break
                root = root.parent
        if font is None:
            sys.exit("Urdu edition needs NotoNastaliqUrdu-Regular.ttf — set "
                     "fonts.urdu.file in book.yaml/--config, or place it in "
                     "<project>/fonts/ (legacy _references/fonts/ also works)")
        # Keep emphasised Urdu (**bold** / *italic*) in Nastaliq instead of
        # falling back to the Latin main font (no Arabic glyphs → missing
        # chars). The variable font ships one usable instance, so synthesise
        # bold via AutoFakeBold and map italic faces to the same file.
        urdufont_setup = (
            f"\\newfontfamily\\urdufont[Path={font.parent}/,"
            f"Script=Arabic,Language=Urdu,AutoFakeBold=2,"
            f"ItalicFont={{{font.name}}},BoldItalicFont={{{font.name}}},"
            f"BoldItalicFeatures={{FakeBold=2}}]"
            f"{{{font.name}}}"
        )
        print(f"urdu edition: bidi + {font.name}")

    if args.md_only:
        return 0

    if args.output:
        pdf_out = args.output.resolve()
    else:
        pdf_name = f"{slug}-2col.pdf" if args.two_column else f"{slug}.pdf"
        pdf_out = book_root / pdf_name
    pdf_out.parent.mkdir(parents=True, exist_ok=True)

    if args.tex_only:
        tex_out = pdf_out.with_suffix(".tex") if args.output else (book_root / f"{slug}.tex")
        cmd = build_pandoc_cmd(
            cfg=cfg, md_path=md_out, out_path=tex_out, tex_only=True,
            title=title, subtitle=subtitle, author=author, lang=lang,
            cover_image=cover_image, two_column=args.two_column,
            epigraph=epigraph, facing_plates=args.facing_plates,
            half_page=args.half_page,
            has_urdu=has_urdu, urdufont_setup=urdufont_setup,
        )
        run(cmd)
        print(f"wrote: {tex_out}")
        return 0

    cmd = build_pandoc_cmd(
        cfg=cfg, md_path=md_out, out_path=pdf_out, tex_only=False,
        title=title, subtitle=subtitle, author=author, lang=lang,
        cover_image=cover_image, two_column=args.two_column,
        epigraph=epigraph, facing_plates=args.facing_plates,
        half_page=args.half_page,
        has_urdu=has_urdu, urdufont_setup=urdufont_setup,
    )
    run(cmd)
    print(f"wrote: {pdf_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
