# web-research — migration parity

Sources: plugin `researcher` (skill `research`, `scripts/ingest.py`), plugins `firecrawl` and `perplexity`.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G1 | "Never paraphrase a source you could not actually read"; ingest fails loudly | Gates, `scripts/ingest.py` (unchanged) | script |
| G2 | "Do not invent facts… say so in the document" | Gates, Procedure 5 | instruction |
| G3 | "Never fetch URLs here yourself"; firecrawl/perplexity unavailable → stop | Gates | instruction |

## Changes

- Crawling (firecrawl plugin) and web search (perplexity plugin) are replaced by Hermes's built-in
  `web_extract` and `web_search` tools (`requires_toolsets: [web]`). Hermes's guidance is to prefer
  existing tools over bundling an HTTP client.
- `research.md` now ends with "What the sources do not show" (was implicit).
- The venv lives in `~/.hermes/venvs/web-research`, outside the skill, so the installed skill stays
  identical to the published one.

## Not carried over

- `build-knowledge` (URL file → knowledge base) and the perplexity `embed` command.
