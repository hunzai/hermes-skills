#!/usr/bin/env python3
"""
illustrator/validate.py — enforce render-payload validity + colour consistency.

Walks a project folder and checks every `prompts/*.json` against the contract
that illustrator:render expects AND the project's own style/palette rules. This
is what turns "the same object keeps the same colour across chapters" into a
checked invariant rather than a hope.

Per-prompt FAILs (exit 1):
  - invalid JSON / missing or empty `prompt`
  - `aspect_ratio` not in the renderer's allowed set
  - `resolution` / `size` not a recognized value
  - the design style preamble signature is absent from the prompt
  - a palette entity (matched by name or alias, word-boundary) is mentioned
    WITHOUT its canonical colour word  ← the colour-consistency lint

Per-chapter:
  - FAIL if a chapter has more than 2 prompts (the ≤2-per-chapter cap)
  - WARN if a chapter has 0 prompts, or its chapter.md exceeds ~5 pages

CLI:
  validate.py <project>
  validate.py <project> --strict   # treat warnings as failures too
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Mirrors illustrator/render.py so a payload that passes here renders there.
ALLOWED_ASPECT = {
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4",
    "9:16", "16:9", "21:9", "1:4", "4:1", "1:8", "8:1", "match_input_image",
}
ALLOWED_RESOLUTION = {"512px", "1K", "2K", "4K"}
ALLOWED_SIZE = {"2K", "3K"}
MAX_PROMPTS_PER_CHAPTER = 2
PAGE_CHARS = 1800
MAX_CHAPTER_PAGES = 5


def signature_of(preamble: str) -> str:
    """A distinctive phrase every prompt must carry: the preamble up to its
    first comma (e.g. 'detailed colorful pencil-sketch illustration')."""
    head = preamble.split(",", 1)[0]
    return " ".join(head.split()).lower()


def contains_phrase(haystack: str, phrase: str) -> bool:
    return " ".join(phrase.split()).lower() in " ".join(haystack.split()).lower()


def word_present(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term.lower())}\b", text.lower()) is not None


def check_prompt(path: Path, signature: str, entities: dict) -> list[str]:
    """Return a list of failure strings for one prompt file (empty = clean)."""
    fails: list[str] = []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"invalid JSON: {e}"]

    text = payload.get("prompt")
    if not isinstance(text, str) or not text.strip():
        fails.append("missing or empty 'prompt'")
        text = ""

    aspect = payload.get("aspect_ratio")
    if aspect is not None and aspect not in ALLOWED_ASPECT:
        fails.append(f"aspect_ratio {aspect!r} not allowed")
    res, size = payload.get("resolution"), payload.get("size")
    if res is not None and res not in ALLOWED_RESOLUTION:
        fails.append(f"resolution {res!r} not allowed")
    if size is not None and size not in ALLOWED_SIZE:
        fails.append(f"size {size!r} not allowed")

    if text and not contains_phrase(text, signature):
        fails.append(f"style preamble signature absent ({signature!r})")

    # Colour-consistency lint: any registered element mentioned must carry its colour.
    for name, ent in entities.items():
        aliases = [name] + list(ent.get("aliases", []))
        color = str(ent.get("color", "")).strip()
        if not color:
            continue
        if any(word_present(text, a) for a in aliases):
            # accept the colour if any colour token appears (handles multi-word
            # colours like "teal-green" or "crimson red")
            color_tokens = [t for t in re.split(r"[\s/-]+", color.lower()) if t]
            if not all(word_present(text, t) for t in color_tokens):
                fails.append(f"element '{name}' present without its colour '{color}'")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path, help="project folder to validate")
    ap.add_argument("--strict", action="store_true",
                    help="treat warnings as failures")
    args = ap.parse_args()

    project = args.project.resolve()
    palette_path = project / "palette.json"
    if not palette_path.exists():
        sys.exit(f"no palette.json in {project} — run scaffold.py first")
    palette = json.loads(palette_path.read_text(encoding="utf-8"))
    preamble = palette.get("global_preamble", "")
    if not preamble:
        sys.exit("palette.json has no global_preamble")
    signature = signature_of(preamble)
    entities = palette.get("entities", {})

    chapter_dirs = sorted({p.parent for p in project.rglob("prompts")
                           if p.is_dir() and p.name == "prompts"})
    if not chapter_dirs:
        sys.exit(f"no prompts/ folders found under {project} — run scaffold.py first")

    n_fail = n_warn = n_pass = 0
    print(f"project:  {project}")
    print(f"style:    {signature!r}")
    print(f"entities: {len(entities)} registered  ({', '.join(entities) or 'none'})")
    print()

    for cdir in chapter_dirs:
        prompts = sorted((cdir / "prompts").glob("*.json"))
        print(f"{cdir.name}/  ({len(prompts)} prompt(s))")
        if len(prompts) > MAX_PROMPTS_PER_CHAPTER:
            print(f"  [fail] {len(prompts)} prompts > cap of {MAX_PROMPTS_PER_CHAPTER}")
            n_fail += 1
        if len(prompts) == 0:
            print("  [warn] no prompts in this chapter")
            n_warn += 1
        chapter_md = cdir / "chapter.md"
        if chapter_md.exists():
            pages = max(1, len(chapter_md.read_text(encoding="utf-8")) // PAGE_CHARS)
            if pages > MAX_CHAPTER_PAGES:
                print(f"  [warn] chapter.md ~{pages} pages > {MAX_CHAPTER_PAGES}-page cap")
                n_warn += 1
        for p in prompts:
            fails = check_prompt(p, signature, entities)
            if fails:
                for f in fails:
                    print(f"  [fail] {p.name}: {f}")
                n_fail += 1
            else:
                print(f"  [pass] {p.name}")
                n_pass += 1
        print()

    print(f"summary: {{'pass': {n_pass}, 'warn': {n_warn}, 'fail': {n_fail}}}")
    bad = n_fail + (n_warn if args.strict else 0)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
