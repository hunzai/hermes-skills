#!/usr/bin/env python3
"""Fact gate: nothing is printed for a learner that is not a QA-supported claim.

  factcheck.py --research <dir> [--qa <dir>/qa/round-N.json] [text.md ...]

<dir> holds claims.jsonl and sources.jsonl (format: references/fact-check.md).
Checks sources (https, tier 1/2, not a banned site), claims (evidence with a
verbatim quote; numbers, dates and definitions need a tier-1 source), every
given text (each sentence with a figure carries a [cNN] tag; each tag is a
known claim) and, with --qa, that every tagged claim is SUPPORTED in that round.
Exit 0 = pass, 1 = problems (listed one per line). Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

BANNED = ["wikipedia.org", "reddit.com", "quora.com", "medium.com", "facebook.com", "x.com",
          "twitter.com", "youtube.com", "tiktok.com", "instagram.com"]
STRICT = ("number", "date", "definition")
KINDS = STRICT + ("fact", "explanation")
TAG = re.compile(r"\[(c\d+(?:\s*,\s*c\d+)*)\]")


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def tags(text: str) -> list[str]:
    return [t.strip() for m in TAG.finditer(text) for t in m.group(1).split(",")]


def sentences(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", "|", "```", "<!--", "\\", "%")):
            continue
        s = re.sub(r"^([-*]|\d+[.)])\s+", "", s)
        out += [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[(])", s) if x.strip()]
    return out


def banned(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in BANNED)


def check_sources(sources: dict) -> list[str]:
    p = []
    for sid, s in sources.items():
        url = s.get("url", "")
        if not url.startswith("https://"):
            p.append(f"{sid}: url must be https:// ({url!r})")
        elif banned(url):
            p.append(f"{sid}: {urlparse(url).hostname} is not allowed as a source")
        if s.get("tier") not in (1, 2):
            p.append(f"{sid}: tier must be 1 or 2, got {s.get('tier')!r}")
        p += [f"{sid}: missing {k}" for k in ("title", "publisher", "accessed") if not str(s.get(k, "")).strip()]
    return p


def check_claims(claims: dict, sources: dict) -> list[str]:
    p = []
    for cid, c in claims.items():
        ev = c.get("evidence") or []
        if not str(c.get("text", "")).strip():
            p.append(f"{cid}: empty text")
        if c.get("kind") not in KINDS:
            p.append(f"{cid}: kind must be one of {'/'.join(KINDS)}")
        if not ev:
            p.append(f"{cid}: no evidence")
        for e in ev:
            if e.get("source") not in sources:
                p.append(f"{cid}: unknown source {e.get('source')}")
            if not str(e.get("quote", "")).strip():
                p.append(f"{cid}: empty quote")
        if c.get("kind") in STRICT and not any(sources.get(e.get("source"), {}).get("tier") == 1 for e in ev):
            p.append(f"{cid}: a {c.get('kind')} needs a tier-1 source")
    return p


def check_text(text: str, claims: dict, where: str, supported: set | None) -> list[str]:
    used = list(dict.fromkeys(tags(text)))
    p = [f"{where}: unknown claim {t}" for t in used if t not in claims]
    p += [f"{where}: sentence with a figure has no claim tag: {s[:90]!r}"
          for s in sentences(text) if re.search(r"\d", TAG.sub("", s)) and not TAG.search(s)]
    if supported is not None:
        p += [f"{where}: claim {t} is not SUPPORTED in the QA round" for t in used if t in claims and t not in supported]
    return p


def unique(rows: list[dict], what: str) -> list[str]:
    ids = [r.get("id") for r in rows]
    return [f"duplicate {what} id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]


def run(research: Path, qa: Path | None, texts: list[Path]) -> list[str]:
    crow, srow = read_jsonl(research / "claims.jsonl"), read_jsonl(research / "sources.jsonl")
    claims, sources = {c["id"]: c for c in crow}, {s["id"]: s for s in srow}
    p = unique(crow, "claim") + unique(srow, "source") + check_sources(sources) + check_claims(claims, sources)
    supported = None
    if qa:
        results = json.loads(qa.read_text(encoding="utf-8")).get("results", [])
        supported = {r["claim"] for r in results if r.get("verdict") == "SUPPORTED"}
    for t in texts:
        p += check_text(t.read_text(encoding="utf-8"), claims, str(t), supported)
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--research", required=True, type=Path)
    ap.add_argument("--qa", type=Path)
    ap.add_argument("texts", nargs="*", type=Path)
    a = ap.parse_args(argv)
    problems = run(a.research, a.qa, a.texts)
    for line in problems:
        print(line)
    print(f"factcheck: {'FAIL, ' + str(len(problems)) + ' problem(s)' if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
