# motion-studio — migration parity

Sources: plugin `motion-studio` 3.2.0 — skills `script` and `film`, `make-a-film.md`, `scripts/setup.sh`,
`bin/motion`, and the engine `vendor/motion/` (Python CLI + Remotion/three.js library), used to build the
biology course's chapter films.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G1 | film §0 "Stop if ffmpeg/node/npm are missing or the Remotion engine fails… no fallbacks" | `scripts/setup.sh`, Gates | script |
| G2 | film §0b "ALWAYS ask which brand folder… never assume one"; `motion brand` fails on a broken folder | Gates, Procedure 3, `references/brand.md` | instruction + `motion brand` / `brand.problems()` |
| G3 | script §2–5: research first, status tags, `[VERIFY]`, `motion check`, honesty check with sources re-opened | Gates, `references/script.md` | instruction + `motion check` |
| G4 | film §1b "The look… ask once… never default to the old pencil look" | Gates, Procedure 4 | instruction |
| G5 | film §2 voice gate (samples, 140–155 wpm, never `tuned-spoken`) | Gates, Procedure 5 | instruction |
| G6 | film §1b legend + `drawings.tsx` "checked with one build + probe before any scene agent starts" | Gates, Procedure 4 | instruction + `motion build`/`probe` |
| G7 | film §3 `motion points check` → POINTS OK; point = anchor, never transcript | Gates | `motion points check` |
| G8 | film §4 `motion narrate --dry` reports characters billed | Gates (now also: wait for a yes) | instruction + `--dry`; 401/403 stops before generating |
| G9 | film §3 hard rules: nothing cut by the frame, no frozen stretch > 12 s | Gates | `motion build` / `motion verify` FAIL lines |
| G10 | film §7 `motion verify --fix` → VERIFIED; §6b with-audio file always | Gates, Verification | `motion verify` |
| G11 | film §7b explain-back test | Gates, Procedure 8 | instruction (fresh subagent) |
| G12 | film "Tool-first rule" | Gates | instruction |
| G13 | "Nothing is ever overwritten" (-v2, -v3) | Gates | `motion new` / `motion init` / `assemble` |
| G14 | new in 1.1.0 (no source rule): the voice is optional, so the mode must be a decision, not an accident — silent films may not drift into half-narrated ones | Gates, Procedure 0, `references/silent.md` | `motion init --silent`; `narrate`/`voice`/`translate` refuse; `motion verify` fails on narration or a voice in a silent film |

## Changes needed for Hermes (all verified)

- **ElevenLabs through the official SDK.** `tts.py` read the key from the environment and from `.env`
  files above the film; Hermes's install scanner rates that *critical* and blocks the skill. Requests now go
  through `elevenlabs` 2.80.0 (same endpoint, same body: text, model, voice settings, previous/next text,
  `mp3_44100_128`, with-timestamps), and the SDK reads `ELEVENLABS_API_KEY`, which Hermes injects from the
  declared secret. Checked live: a 5-character request returned audio plus per-character timing; with no
  key the run stops with a 401 before anything is generated.
- **No `os.environ` anywhere** (rated *high*, also blocks): non-secret settings use `os.getenv`
  (`MOTION_BRAND_DIR`, `MOTION_FILMS_DIR`, `HERMES_HOME`); `driver.mjs` takes the engine folder from its cwd.
- **Engine data under `${HERMES_HOME:-~/.hermes}/motion-studio`** (was `~/.claude/plugins/data/motion-studio`).
- **Hand models as files.** The two WebXR hand models were base64 strings in `hands-data.ts`; the scanner
  read a fragment as a leaked AWS key (*critical*). They are now `engine/remotion/assets/hands/*.glb`
  (byte-identical), inlined by webpack at bundle time, so scenes still need no files.
- **No built-in brand.** The original channel's sting components, its `seal.mp4` intro and the forest ambience are the
  owner's brand, not shipped. A film names a brand folder the user owns (`references/brand.md`), or sets
  `"intro": false`. The `banner` sting (drawn from the brand's own images) remains.
- **Skill size** stays under Hermes's 1 MB limit (the bundled intro and ambience were 1.4 MB).
- **SIL OFL notice** added for the bundled Anton and Archivo fonts (`engine/assets/fonts/OFL.txt`).

## Silent films (1.1.0)

The skill no longer depends on ElevenLabs. `motion init --silent` makes a film with no narration, voice or key:
the script's word count at `timing.wpm` (default 145, the estimate the engine always used before narration)
sets every chapter's length, `setup.sh` installs no Python packages unless `--with-voice` is given, and
`ELEVENLABS_API_KEY` is declared `optional`. Gates G5 and G8 apply to narrated films only; every other gate,
including points (G7), frame and frozen-shot checks (G9), `verify` (G10) and explain-back (G11), applies to
both. G14 keeps the two modes from mixing. Checked: a two-chapter silent film built, rendered, assembled and
verified with no voice venv and no key (see the test suite and the run notes in the repository history).

## Verified end to end

The biology course's approved chapter-1 film (8 chapters, macro look, the user's local brand folder) was
rebuilt from its own scene files with this skill in a scratch `HERMES_HOME`: narration fully cached
(0 characters billed), `build`, `render`, `assemble`, `verify` → **VERIFIED** (8 chapters, points cover every
sentence, silent film, audible narration, sting 5.00 s + film 321.92 s + end card 15.46 s). The finished
`final/*.mp4` is 342.375 s, the same length as the approved original to the millisecond, and frames sampled
at 20, 60, 130, 200 and 300 s match the original (mean pixel difference below 1/255 per channel).

## Not carried over

- `motion music` (ElevenLabs sound effects + music bed): unused by the course films, and its raw HTTP calls
  would need the same SDK port. Add it back through the SDK when a film needs music.
- The `dub` and `social` skills' procedures. Their engine code ships (`motion translate`, `motion social`),
  but the skill does not document or gate them yet.
