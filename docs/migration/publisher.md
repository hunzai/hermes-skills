# publisher — migration parity

Sources: plugin `publisher`, skills `book` and `sheet`; `build.py`, `sheet.py`, `templates/`,
`config.yaml` copied unchanged except docstrings.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G1 | "the epigraph must be a real, attributed quote — never invented" | Gates | instruction |
| G2 | sheet: "Render and look before handing it over"; `--one-page` exits 1 | Gates, Verification | script (`--one-page`) + instruction |

## Changes

- G2 now applies to books too (the source only asked for it on sheets and in learning-material).
- `setup.sh` stops when `pandoc` or `tectonic` is missing (it used to warn and continue).
