# Course tracking: COURSE.md and PROGRESS.md

The user works over many sessions; without a tracker the next session repeats or contradicts the
last one. Create both files before the first pack and update them in the same turn as any change.

## `learning/<course>/COURSE.md` — rules that do not change

- One paragraph: who the course is for (described, not identified) and its goal.
- A table of where things are (syllabus, chapters, packs, sources, art).
- Languages per reader (e.g. adult sheet English, learner pages German with English underneath).
- What the learner must be protected from (colours, words, kinds of pictures) and fixed colour or symbol codes.
- The pack build recipe that worked (commands, theme file).
- Learner-specific corrections (the general ones go into the skill's references).

## `learning/<course>/PROGRESS.md`

```markdown
# <Course> — progress

**Next step:** <one concrete action>

## Decisions (by the user)
- 2026-11-25: <decision, in their words>

## Status
| Item | Status | Date | Note |
|---|---|---|---|
| ch01 day 1 pack | built | 2026-11-25 | print/day01/day01.pdf |

## What we know about the learner
- <observations from lessons, dated>

## Log
- 2026-11-25: <what was done>
```

Statuses: `planned` → `built` (file exists and you looked at it) → `approved` (the user said yes)
→ `used` → `feedback in`. Never mark anything `approved` yourself.

Save a memory (Hermes `memory` tool) that names the course folder and says to read
`PROGRESS.md` first, so a new session continues instead of re-planning.
