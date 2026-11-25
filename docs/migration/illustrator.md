# illustrator — migration parity

Sources: plugin `illustrator` 1.2.0, skills `compose` and `render`; scripts `render.py`,
`prediction_ledger.py`, `read.py`, `scaffold.py`, `validate.py` copied unchanged except docstrings.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G1 | read.py fails loudly; URL/topic → research first | Gates | script + instruction |
| G2 | "validate.py fail > 0 — never proceed to the gate" | Gates, Procedure 5 | script + instruction |
| G3 | "Do not render before an explicit yes"; dry-run proof | Gates, Procedure 6–7 | instruction + `--dry-run` |
| G4 | Pay once: `_pending.json`, re-run never `--force` | Gates, `references/contract.md` | script (`prediction_ledger.py`) |
| G5 | Token exported by the user, never read from `.env` | Gates, `required_environment_variables` | Hermes secret store; `render.py` stops the batch on the first 401/403 |

## Changes

- `render.py` and `prediction_ledger.py` no longer read the environment for the token. Hermes's install
  scanner rates `os.environ` access *high* and `os.getenv(...TOKEN)` *critical*, and blocks either in a
  community skill. The Replicate SDK reads the token; a 401/403 now aborts the whole batch with a clear
  message (verified against the live API: no prediction is created, nothing is paid).

## Added

- `scripts/art_tools.py` (`trim`, `crop`, `style-ref`): the image steps the biology exercises used between
  rendering and typesetting, formerly one-off scripts in the course folder. Tested (`tests/illustrator/test_art_tools.py`).

## Not carried over

- `stylize` (reference-image minting, 481-line script). Add it as its own skill when a course needs
  pixel-identical characters across scenes.
- The ledger's unit test moved to `tests/illustrator/` so it does not ship inside the skill.
