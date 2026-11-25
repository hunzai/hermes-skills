# Fact gate: claims, sources, independent QA

A learner believes what is printed. Nothing that states a fact reaches a page unless it is a
claim with a verbatim quote from a reliable source, checked by an independent reviewer.

## Files (in `learning/<course>/research/`)

`sources.jsonl`, one object per line:

```json
{"id":"s01","url":"https://www.nasa.gov/...","title":"Why is the sky blue?","publisher":"NASA","tier":1,"accessed":"2026-11-25"}
```

`claims.jsonl`, one object per line:

```json
{"id":"c01","text":"Air scatters blue light more than red light.","kind":"fact",
 "evidence":[{"source":"s01","quote":"blue light is scattered more than the other colors"}]}
```

- `kind`: `number`, `date`, `definition` (each needs a tier-1 source), `fact`, `explanation`.
- `quote`: copied verbatim from the page as opened with `web_extract` — never from memory or a search snippet.
- Ids are never reused; a dropped claim's id stays unused.

In `research.md`, chapters and learn pages, every sentence that states a fact ends with its tag(s):
`Air scatters blue light more than red light [c01].` Tags are removed when the page is typeset.

## Source tiers

- **Tier 1** (required for numbers, dates, definitions): curricula and education ministries, government
  agencies and statistics, standards bodies, WHO/UN agencies, peer-reviewed papers, university and
  research-institute pages, textbook publishers.
- **Tier 2** (explanations only): encyclopedias and museums with a named editorial team, national
  broadcasters' education pages.
- **Refused by `factcheck.py`**: wikipedia.org (cite what its footnote cites), reddit, quora, medium,
  facebook, x/twitter, youtube, tiktok, instagram. **Refused by QA**: unattributed or AI-written pages,
  content farms, forums, paywalled pages.
- A number keeps its unit, year and scope. Disputed → say so and cite both sides, or drop the claim.

## Independent QA round → `research/qa/round-N.json`

Delegate the round to a **fresh subagent** (Hermes delegation toolset) that did not write the claims.
Give it only `claims.jsonl`, `sources.jsonl`, the text being checked, and this brief:

> You are an independent fact-checker and you do not trust this research. For every claim: open each
> source with web_extract (unreachable after a retry → SOURCE-UNREACHABLE); find the quote (not there →
> QUOTE-NOT-FOUND); check the quote in context says the same thing — number, unit, year, scope, no
> overstatement (says otherwise → WRONG, does not say it → UNSUPPORTED); check the tier (→ TIER-TOO-LOW);
> otherwise SUPPORTED. One-line reason per verdict. List every untagged factual sentence under `unclaimed`.

```json
{"round":1,"date":"2026-11-25","results":[{"claim":"c01","verdict":"SUPPORTED","reason":"quote on page, same meaning"}],
 "unclaimed":[]}
```

Fix every non-SUPPORTED claim (new source, reworded claim, or drop it), then run a new round on the
**whole** set. Three failing rounds in a row → stop and show the user the findings.

## Gate command

```bash
python3 ${HERMES_SKILL_DIR}/scripts/factcheck.py --research learning/<course>/research \
  --qa learning/<course>/research/qa/round-N.json  <chapter.md> <learn-page.md> ...
```

Exit 0 is required before a chapter is given to the user, and before any page that states facts is typeset.
