#!/usr/bin/env python3
"""
illustrator/scaffold.py — build the chapter tree, drop the design, seed the palette.

Given a chapter-plan JSON (written by the compose skill after it reads the
document), this creates the directory layout that illustrator:render consumes,
installs the default design.md if the project has none, and seeds an empty
palette ledger from that design's style preamble.

It NEVER overwrites a chapter.md that already has prose, an existing prompt, or
an existing palette/design — it only fills in what is missing. Re-running after
editing the plan is safe.

Plan JSON (a list, lowest index = cover chapter):
  [
    {"slug": "the-river-wakes", "title": "The River Wakes", "scenes": 2},
    {"slug": "downstream",      "title": "Downstream",      "scenes": 1}
  ]
Each chapter gets a folder `NN_<slug>/` with `chapter.md` (H1 = title) and a
`prompts/` folder. `scenes` is advisory (the cap is 2, enforced by validate.py);
no prompt files are written here — the skill authors those.

CLI:
  scaffold.py --project <dir> --plan plan.json
  scaffold.py --project <dir> --plan plan.json --design custom-design.md
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

PREAMBLE_RE = re.compile(
    r"<!--\s*STYLE_PREAMBLE\s*-->\s*(.*?)\s*<!--\s*/STYLE_PREAMBLE\s*-->",
    re.DOTALL,
)
DEFAULT_DESIGN = Path(__file__).resolve().parent.parent / "templates" / "design.md"
SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    return SLUG_RE.sub("-", text.lower()).strip("-") or "chapter"


def extract_preamble(design_text: str) -> str:
    m = PREAMBLE_RE.search(design_text)
    if not m:
        sys.exit("design.md has no <!-- STYLE_PREAMBLE -->...<!-- /STYLE_PREAMBLE --> "
                 "block — cannot seed the palette. Add one (see the default template).")
    return " ".join(m.group(1).split())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", type=Path, required=True,
                    help="project folder to scaffold (created if missing)")
    ap.add_argument("--plan", type=Path, required=True,
                    help="chapter-plan JSON: [{slug,title,scenes}]")
    ap.add_argument("--design", type=Path, default=DEFAULT_DESIGN,
                    help=f"design.md to install if the project has none "
                         f"(default: {DEFAULT_DESIGN})")
    args = ap.parse_args()

    project = args.project.resolve()
    project.mkdir(parents=True, exist_ok=True)

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001 — surface bad plan JSON
        sys.exit(f"cannot read plan {args.plan}: {e}")
    if not isinstance(plan, list) or not plan:
        sys.exit("plan must be a non-empty JSON list of chapters")

    # design.md — install default only if the project has none (never clobber).
    design_path = project / "design.md"
    if not design_path.exists():
        if not args.design.exists():
            sys.exit(f"design template not found: {args.design}")
        shutil.copy(args.design, design_path)
        print(f"design:  installed default -> {design_path.name}")
    else:
        print(f"design:  kept existing {design_path.name}")
    preamble = extract_preamble(design_path.read_text(encoding="utf-8"))

    # palette.json — seed empty ledger only if absent (never clobber the ledger).
    palette_path = project / "palette.json"
    if not palette_path.exists():
        palette_path.write_text(json.dumps({
            "style_id": slugify(plan[0].get("title", "illustration")),
            "global_preamble": preamble,
            "entities": {},
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"palette: seeded {palette_path.name} (0 entities)")
    else:
        print(f"palette: kept existing {palette_path.name}")

    made, kept = 0, 0
    for i, ch in enumerate(plan):
        title = str(ch.get("title") or ch.get("slug") or f"Chapter {i+1}").strip()
        slug = slugify(str(ch.get("slug") or title))
        cdir = project / f"{i:02d}_{slug}"
        (cdir / "prompts").mkdir(parents=True, exist_ok=True)
        chapter_md = cdir / "chapter.md"
        if not chapter_md.exists():
            chapter_md.write_text(f"# {title}\n", encoding="utf-8")
            made += 1
        else:
            kept += 1
        print(f"  [{i:02d}] {cdir.name}/  (scenes≈{ch.get('scenes', '?')})")

    print(f"chapters: {len(plan)}  (chapter.md created {made}, kept {kept})")
    print(f"project:  {project}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
