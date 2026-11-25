# Illustrator contracts

## Project folder

```
<project>/
  design.md            # global look (STYLE_PREAMBLE block), installed by scaffold.py
  palette.json         # {"global_preamble": "...", "entities": {name: {aliases, color, descriptor}}}
  outline.md           # chapter titles, synopses, transitions
  .ingest/             # corpus.txt, sources.json, plan.json
  00_<slug>/chapter.md  prompts/01_<scene>.json  [02_<scene>.json]  images/01_<scene>.jpg
  01_<slug>/...
  _runs.log            # one JSON line per render (model, fellback_from)
  _pending.json        # in-flight Replicate prediction ids (pay-once ledger)
```

## Render input discovery

| Input | Renders |
|---|---|
| `<file>.json` | that prompt |
| a folder named `prompts/` | its `*.json` |
| a folder containing `prompts/` | that subfolder's `*.json` |
| any other folder | every `prompts/*.json` beneath it; if none, its own top-level `*.json` |

Output goes next to the prompt: `<base>/images/<stem>.jpg`, `<base>` = parent of `prompts/`.

## Payload (one JSON per image, the bare Replicate request body)

```json
{ "prompt": "<global_preamble>. <scene, each registered element with its colour>",
  "aspect_ratio": "3:4", "resolution": "2K" }
```

- `aspect_ratio`: 1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 …; `resolution`: 512px 1K 2K 4K (default 2K).
- Optional `image_input` (1–14 hosted URLs) for image-to-image continuity, `output_format`,
  and a top-level `"model"` key to pin a model for that file.
- The only transform is the seedream ↔ nano-banana shim (`resolution` ↔ `size`).

## Render options

```bash
render.py <folder> --force                       # re-render existing (pays again)
render.py <folder> --dry-run                     # list, no API calls
render.py <folder> --model google/nano-banana-2  # pin a model for the run
render.py <folder> --resolution 2K --aspect-ratio 4:3
```

Model precedence: per-file `"model"` → `--model` → `ILLUSTRATOR_MODEL` → `bytedance/seedream-5-lite`.
On failure it retries once on the other model of the seedream ↔ nano-banana pair.
`REPLICATE_MAX_WAIT_S` (default 1800) bounds the wait; past it the run stops with
"still running … re-run to resume" and never retries on its own.

## Pay-once ledger (`_pending.json`)

- The prediction id is saved the moment the job is created, before waiting.
- Re-running resumes it and downloads the result; no new charge.
- Download failed → re-run re-downloads. Output link expired (~1 h) → the entry is dropped, next run renders anew.
- Failed or canceled job → entry dropped. An edited prompt or source image is a new job (fingerprint).
