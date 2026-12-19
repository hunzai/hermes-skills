# hermes-skills

Skills for [Hermes Agent](https://hermes-agent.nousresearch.com) (Nous Research): Solana trading
through Jupiter, and a course-building pipeline that turns research into checked, printable lessons.
Every skill states its risk, writes its safety gates as named, numbered stops, and is linted and
tested in CI.

| Skill | What it does | Risk | Needs |
|---|---|---|---|
| [`jupiter-trading`](skills/jupiter-trading/SKILL.md) | Perps (long/short, TP/SL, limit) and spot swaps via the official `jup` CLI; scripted gate check before every write | funds | Node + npm, `WALLET_PATH` |
| [`learning-material`](skills/learning-material/SKILL.md) | Runs a course: intake → research → syllabus → lesson packs, practice sets and school-style read.pdf + exercises.pdf, fact-checked and tracked | spend | the three below |
| [`web-research`](skills/web-research/SKILL.md) | Topic + sources → one sourced `research.md` | none | Hermes `web` toolset |
| [`illustrator`](skills/illustrator/SKILL.md) | Document → colour-consistent prompts → Replicate images, pay-once | spend | `REPLICATE_API_TOKEN` |
| [`publisher`](skills/publisher/SKILL.md) | Chaptered markdown → A4 book PDF; question list → worksheet | none | `pandoc`, `tectonic`, poppler |
| [`motion-studio`](skills/motion-studio/SKILL.md) | Question → researched script → film drawn in code (three.js / Rough.js on Remotion), silent or narrated | spend only if narrated | Node + npm, ffmpeg, your brand folder; `ELEVENLABS_API_KEY` only for a voice |

## Install

```bash
hermes skills tap add hunzai/hermes-skills
hermes skills install hunzai/hermes-skills/jupiter-trading
hermes skills install hunzai/hermes-skills/learning-material   # also install web-research, illustrator, publisher, motion-studio
```

or one skill straight from GitHub: `hermes skills install hunzai/hermes-skills/skills/jupiter-trading`.

Secrets (`WALLET_PATH`, `REPLICATE_API_TOKEN`, …) are declared in each skill's frontmatter; Hermes
asks for them when the skill loads and keeps them in `~/.hermes/.env`, never in the prompt.

## Gates

A gate is a hard stop the agent must name when it stops (`G5 leverage cap`). Where a gate can be
checked by code it is: `jupiter-trading/scripts/check_order.py` exits 2 (BLOCK) or 3 (needs a second
yes) before the user is asked to confirm a trade; `learning-material/scripts/factcheck.py` refuses
any printed fact that is not a QA-supported claim. `docs/migration/` maps every gate to the rule it
came from, so nothing was lost moving these skills from Claude Code plugins.

## Develop

```bash
pip install pyyaml replicate requests shellcheck-py hermes-agent
python3 -m hskill lint                 # Hermes schema + house rules + gate parity
python3 -m unittest discover -s tests -t .   # scripts, linter, template compile
python3 -m hskill scan                 # Hermes's own install scanner, as a community tap
python3 -m hskill new my-skill --risk none --description "Does X."
```

How to write a skill for this repo: [CONTRIBUTING.md](CONTRIBUTING.md).

## Disclaimer

**Use at your own responsibility.** The software is provided "as is", without warranty (see
[LICENSE](LICENSE)). `jupiter-trading` signs real transactions with your wallet and leverage can lose
more than you expect, fast; the gates reduce mistakes, they do not make trades safe or profitable. Paid
skills (`illustrator`, `motion-studio`) bill your own Replicate and ElevenLabs accounts. Nothing here is
financial, legal or medical advice, and learning material is not a substitute for a teacher, therapist or
doctor. Full text: [DISCLAIMER.md](DISCLAIMER.md).

## License

MIT, see [LICENSE](LICENSE). `jupiter-trading` calls `@jup-ag/cli` (GPL-3.0) as an external
program; no GPL code is included here. `motion-studio` installs Remotion at setup time (not bundled):
Remotion is free for individuals and companies of up to 3 people, larger companies need a
[Remotion licence](https://www.remotion.dev/license). Bundled third-party files keep their own licences:
fonts under SIL OFL 1.1 (`engine/assets/fonts/OFL.txt`), WebXR hand models under MIT
(`engine/remotion/assets/LICENSE-webxr-hands.md`).
