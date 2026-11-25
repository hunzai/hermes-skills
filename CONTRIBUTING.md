# Writing a skill for this repo

The rules below are checked by `python3 -m hskill lint` (CI fails on any error). They follow
the Hermes docs ([creating skills](https://hermes-agent.nousresearch.com/docs/developer-guide/creating-skills),
[skills hub](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)) plus a few house rules.

## Skill or plugin?

Hermes has both. Write a **skill** (a folder with `SKILL.md`) when instructions, shell commands, helper
scripts and Hermes's own tools are enough. Write a **plugin** (`plugin.yaml` + `__init__.py` with
`register(ctx)`) only for a new tool with its own auth, precise repeated execution, binary/streaming
work, or a hook (for example `pre_tool_call` to block a command). Everything here is a skill.

## Layout

```
skills/<name>/              # <name> = frontmatter name = install slug, kebab-case
  SKILL.md                  # required; body under 24k chars
  scripts/                  # helpers, run as ${HERMES_SKILL_DIR}/scripts/...
  references/               # detail loaded on demand (<= 60 files)
  templates/                # files the agent copies and fills
docs/migration/<name>.md    # required when the skill was migrated: gate parity table
tests/<name>/               # tests live outside the skill, so they don't ship
```

A skill is self-contained: it never reads another skill's files. It may name other skills in
`related_skills` and tell the agent to use them.

## Frontmatter

```yaml
name: my-skill
description: >            # <= 1024 chars; what it does + "Use when ..." trigger phrases
version: 1.0.0            # semver; bump on every change
author: hunzai
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [...]           # required
    related_skills: [...]
    requires_toolsets: [terminal]   # hide the skill when a toolset it needs is off
  house:
    risk: none | spend | funds      # required; spend = costs money, funds = moves money
    gates: [G1, G2]                 # required unless risk is none
    migrated_from: [...]            # requires docs/migration/<name>.md
required_environment_variables:     # every secret the skill or its scripts read
  - name: MY_API_KEY
    prompt: "..."
    help: "where to get it"         # required
    required_for: "..."
```

## Body

Sections, in this order: `## When to Use`, `## Quick Reference` (optional), `## Procedure`,
`## Gates` (required when gates are declared), `## Pitfalls`, `## Verification`.

- **Gates** are written `- **G3 name** — rule.` Every declared id must appear, and no undeclared one.
  If a gate can be checked by code, write the script and make it exit non-zero; leave only judgement
  (asking the user, looking at a page) as instructions.
- **Paths**: only `${HERMES_SKILL_DIR}/...` and project-relative paths. No home directories, no
  Claude Code variables. Every `references/…`, `templates/…`, `scripts/…` path named in `SKILL.md` must exist.
- **Python deps**: prefer the standard library. Otherwise `scripts/requirements.txt` + `scripts/setup.sh`
  creating a venv under `${HERMES_HOME:-$HOME/.hermes}/venvs/<name>` (never inside the skill folder).
- **Secrets are never read by scripts.** Hermes's install scanner blocks community skills whose code
  touches `os.environ`, `os.getenv(...KEY/TOKEN...)`, `process.env[` or mentions the Hermes `.env` file.
  Declare the secret; let the vendor SDK or CLI read it; turn its 401 into a clear stop.
- **No silent fallbacks**: a missing tool, key or file stops with the exact error and the fix.
- **Privacy**: no email addresses, names or details of real people. Keep user-specific rules in the
  user's project files, never in a published skill.

## Migrating from a Claude Code plugin

| Claude Code | Hermes |
|---|---|
| `${CLAUDE_PLUGIN_ROOT}` | `${HERMES_SKILL_DIR}` (substituted in `SKILL.md`) |
| `allowed-tools: Bash(*)` | `metadata.hermes.requires_toolsets: [terminal]` |
| env vars read by hand | `required_environment_variables` (Hermes prompts, stores in `~/.hermes/.env`) |
| sub-agent with `skills:` | one skill whose Procedure is the agent's workflow |
| `hooks.json` SubagentStart setup | a pre-flight step in Procedure (or a Hermes plugin hook) |
| Task tool / independent reviewer | Hermes delegation toolset (a fresh subagent) |
| auto-loaded `CLAUDE.md` | a project file the Procedure reads first, plus the `memory` tool |

Then list every gate of the source in `docs/migration/<name>.md` (`| G1 | source rule | where | enforced by |`),
and say what was not carried over. Lint fails when a gate has no row.

## Before a pull request

```bash
python3 -m hskill lint
python3 -m hskill scan          # pip install hermes-agent; a blocked skill cannot be installed by anyone
python3 -m unittest discover -s tests -t .
shellcheck skills/*/scripts/*.sh
```

Then install the skill into a real Hermes and run it once:
`hermes chat --toolsets skills,terminal -q "Use the <name> skill to ..."`.
