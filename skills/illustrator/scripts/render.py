#!/usr/bin/env python3
"""
illustrator/render.py — render every prompt-payload JSON under a folder.

Generic input discovery (works for any project layout):
  - a single `*.json` file              -> render just that prompt
  - a folder named `prompts/`           -> its `*.json` files
  - a folder containing `prompts/`      -> that subfolder's `*.json` files
  - any other folder                    -> every `prompts/*.json` found
                                           recursively beneath it; if none,
                                           the folder's own top-level `*.json`

Each image is saved next to its prompt: `<...>/images/<same-stem>.jpg`
(sibling of the `prompts/` folder, or an `images/` subfolder for bare
JSON folders). Calls Replicate via the official SDK; defaults to the
cheaper bytedance/seedream-5-lite and falls back to google/nano-banana-2
on failure.

Each prompt JSON file is the **bare Replicate request body**. It is
passed to `replicate.run(<model>, input=<file contents>)` essentially
verbatim. Example contents:

    {
      "resolution": "2K",
      "prompt": "Style: warm flat children's reference-book illustration. ...",
      "aspect_ratio": "4:3",
      "image_input": ["https://replicate.delivery/xezq/.../kid.png"]
    }

Model selection: defaults to the cheaper bytedance/seedream-5-lite, with
google/nano-banana-2 as the automatic fallback when a seedream render fails.
Overridable via --model, the ILLUSTRATOR_MODEL env var, or a top-level "model"
key in the JSON (precedence: file "model" > --model > env > default). When a
render fails on the chosen model, render_one retries once on the OTHER model in
the pair (seedream <-> nano-banana). Payloads are written nano-banana-shaped
(a `resolution` field); normalize_payload() maps that to seedream's `size`
(and vice-versa) so the same prompt file renders on either model — see
normalize_payload(). Any model outside the pair is passed through verbatim.

Required environment:
  REPLICATE_API_TOKEN — read only by the official Replicate SDK, never by this
  script. A missing or wrong token stops the batch at the first 401/403
  (no prediction is created, nothing is paid).

CLI:
  python render.py <folder>
  python render.py <folder>/<chapter>                  # single chapter
  python render.py <folder>/<chapter>/prompts/<x>.json # single prompt
  python render.py <folder> --model google/nano-banana-2  # pin a model
  python render.py <folder> --resolution 2K            # override resolution (all)
  python render.py <folder> --aspect-ratio 1:1         # override dimensions (all)
  python render.py <folder> --force                    # re-render existing
  python render.py <folder> --dry-run                  # list, no API calls

Image dimensions + resolution: each prompt JSON carries its own `aspect_ratio`
and `resolution` (written by art_director, usually scene-specific). `--resolution`
and `--aspect-ratio` override those for the whole run; a missing resolution falls
back to the default (2K). See apply_dimensions().
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import replicate
    import requests
except ImportError as e:
    sys.exit(f"missing dependency: {e}. Install with: "
             "pip install replicate requests")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prediction_ledger as ledger  # noqa: E402


# The two-model pair. The cheaper seedream is the default; nano-banana is the
# automatic fallback when a seedream render fails (and vice-versa). fallback_for()
# returns the OTHER member of the pair; a model outside the pair has no fallback.
SEEDREAM_MODEL = "bytedance/seedream-5-lite"
NANO_BANANA_MODEL = "google/nano-banana-2"
DEFAULT_MODEL = SEEDREAM_MODEL
# Default model. Overridable per-run via --model or the ILLUSTRATOR_MODEL env
# var, or per-file via a top-level "model" key in the payload JSON (popped
# before the request — "model" is not a Replicate input field). Precedence:
# file "model" > --model > env > default.
MODEL = os.getenv("ILLUSTRATOR_MODEL", DEFAULT_MODEL)

# Image dimension + resolution parameters. These are the illustration-related
# knobs: `resolution` (image quality) and `aspect_ratio` (the image dimensions).
# Each prompt JSON usually carries its own scene-specific values (the art_director
# writes them — e.g. cover 3:4, OK/NOT-OK pairs 1:1). The CLI flags below let a
# run OVERRIDE every payload's value; when neither the flag nor the file supplies
# a resolution, DEFAULT_RESOLUTION is used. Set from --resolution / --aspect-ratio.
DEFAULT_RESOLUTION = "2K"
# nano-banana-2's supported aspect ratios (seedream renders via the size mapping).
# A passed --aspect-ratio is validated against this so a typo fails fast locally
# instead of erroring at the API after spend.
ALLOWED_ASPECT = {
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4",
    "9:16", "16:9", "21:9", "1:4", "4:1", "1:8", "8:1", "match_input_image",
}
RESOLUTION: str | None = None      # --resolution override (None = per-file/default)
ASPECT_RATIO: str | None = None    # --aspect-ratio override (None = per-file value)


def apply_dimensions(payload: dict) -> dict:
    """Apply the resolution + aspect_ratio parameters to one payload (in place).

    Precedence for each field: CLI override > per-file value > default. A missing
    resolution always falls back to DEFAULT_RESOLUTION so a prompt never renders
    at the model's silent default; aspect_ratio is left untouched when neither the
    CLI nor the file sets it (the model then uses its own default).
    """
    if RESOLUTION:
        payload["resolution"] = RESOLUTION
    elif "resolution" not in payload and "size" not in payload:
        payload["resolution"] = DEFAULT_RESOLUTION
    if ASPECT_RATIO:
        payload["aspect_ratio"] = ASPECT_RATIO
    return payload


def fallback_for(model: str) -> str | None:
    """Return the other model in the seedream<->nano-banana pair, else None."""
    if model == SEEDREAM_MODEL:
        return NANO_BANANA_MODEL
    if model == NANO_BANANA_MODEL:
        return SEEDREAM_MODEL
    return None


# google/nano-banana-2 takes `resolution` (512px/1K/2K/4K) and rejects
# seedream-only keys (`size`, `sequential_image_generation`, `max_images`) with
# a 422. bytedance/seedream-5-lite is the mirror image: it takes `size` (2K/3K
# only) and has no `resolution`. Prompt files are authored nano-banana-shaped
# (a `resolution` field); normalize_payload() maps between the two so one prompt
# file renders on either model without re-authoring.
_SEEDREAM_ONLY_KEYS = ("sequential_image_generation", "max_images")


def normalize_payload(payload: dict, model: str) -> dict:
    """Return a request body valid for `model`.

    nano-banana: map a legacy `size` field to `resolution`, drop seedream-only
    keys. seedream: map `resolution` to `size` (clamped to seedream's 2K/3K).
    Every other model is passed through verbatim (the skill stays a thin client).
    """
    if "nano-banana" in model:
        out = dict(payload)
        if "size" in out:
            out.setdefault("resolution", out["size"])
            del out["size"]
        for key in _SEEDREAM_ONLY_KEYS:
            out.pop(key, None)
        return out
    if "seedream" in model:
        out = dict(payload)
        res = out.pop("resolution", out.get("size"))
        # seedream `size` accepts only 2K or 3K; map the richer nano-banana
        # resolution scale onto that (4K -> 3K, everything else -> 2K).
        out["size"] = "3K" if res in ("4K", "3K") else "2K"
        return out
    return payload

# Pre-flight content checks (warnings only — never refuse to render):
#   1. Age-check: a prompt that mentions a human role word but no age-related
#      word will produce adult-looking faces by default. Warn so the operator
#      can revise before the API spend lands. See SKILL.md "Content rules" §2.
_HUMAN_ROLE_WORDS = re.compile(
    r"\b("
    r"boy|girl|child|kid|preteen|pupil|student|peer|classmate|friend|sibling|"
    r"man|woman|adult|parent|mother|father|mama|papa|mum|dad|"
    r"teacher|lehrer|lehrkraft|lehrerin|"
    r"helper|schulhelfer|schulhelferin|"
    r"erzieher|erzieherin|hort"
    r")\b",
    re.IGNORECASE,
)
_AGE_WORDS = re.compile(
    r"(\d{1,2}[- ]?year[- ]?old|\d{1,2}\s*years?\s*old|"
    r"\d{1,2}[- ]?jahr(?:e|en)?[- ]?alt|"
    r"\btwelve\b|\beleven\b|\bten\b|\bthirteen\b|\bfourteen\b|"
    r"\bzwölf\b|\belf\b|\bzehn\b|\bdreizehn\b|\bvierzehn\b|"
    r"\bage\s*\d{1,2}|\balter\s*\d{1,2}|"
    r"\bpreteen\b|\bteenager\b|\btween\b|\badolescent\b|\bgrown[- ]?up\b|\badult\b|"
    r"\bsixth[- ]?grade\b|\bsechste\s+klasse\b|\bgrundschule\b|\bgymnasium\b|"
    r"\bsilhouette\b|\bfeatureless\b|\bgeneric.*shape\b)",
    re.IGNORECASE,
)


def preflight_warnings(payload: dict) -> list[str]:
    """Return human-readable warnings for the prompt. Empty list = looks fine.

    Currently checks: if the prompt mentions a human role word but contains
    no age-related word, warn the operator. Image models default to adult
    faces when no age is given; this catches the common omission. See SKILL.md
    "Content rules the incoming prompts MUST satisfy".
    """
    out: list[str] = []
    text = str(payload.get("prompt") or "")
    if _HUMAN_ROLE_WORDS.search(text) and not _AGE_WORDS.search(text):
        out.append(
            "no age-related word found near a human role word — the image "
            "model will default to adult faces; restate the age (e.g. "
            "'twelve-year-old preteen boy') in the scene body, or mark the "
            "figure as 'featureless silhouette / generic body shape'."
        )
    return out


def download_image(output, out_path: Path) -> None:
    """Persist the Replicate SDK output to `out_path`.

    `replicate.run(...)` returns one of:
      - FileOutput object (has .read())
      - a list of FileOutputs or URL strings
      - a single URL string
    """
    if isinstance(output, list):
        output = output[0]
    if hasattr(output, "read"):
        out_path.write_bytes(output.read())
        return
    url = str(output)
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    out_path.write_bytes(r.content)


def render_one(prompt_json: Path, force: bool) -> str:
    # Images live in an `images/` folder that is a SIBLING of `prompts/`;
    # a bare JSON (not inside a prompts/ folder) gets an `images/`
    # subfolder next to the file instead.
    if prompt_json.parent.name == "prompts":
        base_dir = prompt_json.parent.parent
    else:
        base_dir = prompt_json.parent
    images_dir = base_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    out_path = images_dir / f"{prompt_json.stem}.jpg"
    if out_path.exists() and not force:
        return f"[skip] {base_dir.name}/images/{out_path.name} exists"

    with prompt_json.open(encoding="utf-8") as fh:
        payload = json.load(fh)
    apply_dimensions(payload)

    for warn in preflight_warnings(payload):
        print(f"        warn: {prompt_json.name}: {warn}")

    primary = payload.pop("model", MODEL)
    # Try the chosen model first; on any failure fall through to the other model
    # in the pair (seedream <-> nano-banana). The same payload is re-normalized
    # for each model so it renders correctly on either.
    chain = [primary]
    fb = fallback_for(primary)
    if fb:
        chain.append(fb)

    last_err: Exception | None = None
    for attempt, model in enumerate(chain):
        request = normalize_payload(payload, model)
        # Pay once: the prediction id goes to <base>/_pending.json before waiting,
        # so a timeout is resumed on the next run instead of bought again.
        key = f"{out_path.name}|{model}"
        fp = ledger.fingerprint(request, prompt_json.parent)
        try:
            started = time.time()
            output, pred_id, resumed = ledger.run_once(model, request, base_dir, key, fp)
        except ledger.StillRunning:
            raise  # never fall back while the first job may still deliver (and bill)
        except Exception as e:  # noqa: BLE001 — surface, then try the fallback
            if getattr(e, "status", None) in (401, 403):
                # No job was created, nothing was paid. Stop the whole batch: every
                # other prompt would fail the same way. The token is read only by the
                # Replicate SDK; Hermes injects it from the skill's declared secrets.
                raise SystemExit(f"Replicate refused the token ({e}). Set REPLICATE_API_TOKEN "
                                 "with `hermes setup`, then re-run the same command.")
            last_err = e
            if attempt + 1 < len(chain):
                print(f"        warn: {prompt_json.name}: {model} failed "
                      f"({e}); falling back to {chain[attempt + 1]}")
            continue
        try:
            download_image(output, out_path)
        except Exception as e:  # noqa: BLE001 — paid job, do not buy the fallback
            if resumed:
                ledger.done(base_dir, key)
            raise RuntimeError(f"prediction {pred_id} succeeded but download failed ({e}); "
                               + ("its output link has expired — the next run renders anew"
                                  if resumed else "re-run to retry the download (no new charge)"))
        ledger.done(base_dir, key)
        elapsed = time.time() - started

        log_path = base_dir / "_runs.log"
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "prompt": prompt_json.name,
                "image": out_path.name,
                "model": model,
                "fellback_from": primary if model != primary else None,
                "resolution": request.get("resolution"),
                "size": request.get("size"),
                "aspect_ratio": request.get("aspect_ratio"),
                "image_input_count": len(request.get("image_input", [])),
                "elapsed_s": round(elapsed, 1),
                "prediction_id": pred_id,
                "resumed": resumed,
            }) + "\n")
        tag = f"  (fallback from {primary})" if model != primary else ""
        if resumed:
            tag += f"  (resumed {pred_id}, no new charge)"
        return (f"[ok]   {base_dir.name}/images/{out_path.name}  "
                f"({elapsed:.1f}s){tag}")

    raise last_err if last_err else RuntimeError("render failed with no error")


def discover_prompts(input_path: Path) -> list[Path]:
    if input_path.is_file() and input_path.suffix == ".json":
        return [input_path]
    if input_path.is_dir() and input_path.name == "prompts":
        return sorted(input_path.glob("*.json"))
    if input_path.is_dir() and (input_path / "prompts").is_dir():
        return sorted((input_path / "prompts").glob("*.json"))
    if input_path.is_dir():
        # Generic: every prompts/*.json anywhere beneath the folder
        # (covers NN_chapter layouts and any other nesting). Sorted for
        # deterministic order; skip hidden dirs.
        out = sorted(
            p for p in input_path.rglob("prompts/*.json")
            if not any(part.startswith(".") for part in p.parts)
        )
        if out:
            return out
        # Bare folder of payload JSONs (no prompts/ subfolder anywhere).
        return sorted(input_path.glob("*.json"))
    sys.exit(f"input path is not a prompt, chapter, or project folder: {input_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path,
                    help="project folder, chapter folder, or a single prompt .json")
    ap.add_argument("--model", default=None,
                    help=f"Replicate model to use (default: {DEFAULT_MODEL}). "
                         f"On failure, falls back to the other model in the "
                         f"seedream<->nano-banana pair. A per-file 'model' key "
                         f"in a prompt JSON overrides this.")
    ap.add_argument("--resolution", default=None,
                    help=f"image resolution for ALL prompts: 512px / 1K / 2K / 4K "
                         f"(default: each prompt's own value, else {DEFAULT_RESOLUTION}). "
                         f"seedream maps 4K/3K->3K, else 2K.")
    ap.add_argument("--aspect-ratio", "--aspect_ratio", dest="aspect_ratio", default=None,
                    help="image dimensions (aspect ratio) for ALL prompts, e.g. "
                         "1:1, 3:4, 4:3, 16:9 (default: each prompt's own value). "
                         "Overrides what art_director wrote into the JSON files.")
    ap.add_argument("--force", action="store_true",
                    help="re-render images that already exist on disk")
    ap.add_argument("--dry-run", action="store_true",
                    help="list what would render; make no API calls")
    args = ap.parse_args()

    global MODEL, RESOLUTION, ASPECT_RATIO
    if args.model:
        MODEL = args.model
    RESOLUTION = args.resolution
    ASPECT_RATIO = args.aspect_ratio
    if ASPECT_RATIO and ASPECT_RATIO not in ALLOWED_ASPECT:
        sys.exit(f"--aspect-ratio {ASPECT_RATIO!r} is not supported. Choose one of: "
                 f"{', '.join(sorted(ALLOWED_ASPECT))}")

    input_path = args.input.resolve()
    prompts = discover_prompts(input_path)
    if not prompts:
        sys.exit(f"no prompts found at {input_path}")

    print(f"input:   {input_path}")
    print(f"prompts: {len(prompts)}")
    print()

    summary = {"ok": 0, "skip": 0, "err": 0, "dry": 0}
    for i, p in enumerate(prompts, 1):
        if args.dry_run:
            try:
                with p.open(encoding="utf-8") as fh:
                    payload = json.load(fh)
                apply_dimensions(payload)
                aspect = payload.get("aspect_ratio", "?")
                res = payload.get("resolution", payload.get("size", "?"))
                n_refs = len(payload.get("image_input", []))
                line = (f"dry  {p.parent.parent.name if p.parent.name == 'prompts' else p.parent.name}/{p.name}  "
                        f"res={res}  aspect={aspect}  image_input={n_refs}")
                summary["dry"] += 1
            except Exception as e:
                line = f"err  {p.name}: {e}"
                summary["err"] += 1
            print(f"[{i:3}/{len(prompts)}] {line}")
            continue
        try:
            line = render_one(p, args.force)
        except Exception as e:
            line = f"[err] {p.name}: {e}"
        print(f"[{i:3}/{len(prompts)}] {line}")
        if line.startswith("[ok]"):
            summary["ok"] += 1
        elif line.startswith("[skip]"):
            summary["skip"] += 1
        else:
            summary["err"] += 1

    print()
    print(f"summary: {summary}")
    return 0 if summary["err"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
