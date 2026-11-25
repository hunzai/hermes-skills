"""hskill — lint and scaffold Hermes skills in this repo.

    python3 -m hskill lint [skill ...]
    python3 -m hskill new <name> --risk none|spend|funds --description "..."
    python3 -m hskill scan [skill ...]      # Hermes install scanner (pip install hermes-agent)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import lint, scaffold, scan

REPO = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="hskill", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_lint = sub.add_parser("lint", help="check skills against the Hermes schema and house rules")
    p_lint.add_argument("skills", nargs="*", help="skill names or folders (default: all)")
    p_scan = sub.add_parser("scan", help="run Hermes's install-time security scanner")
    p_scan.add_argument("skills", nargs="*")
    p_new = sub.add_parser("new", help="scaffold a new skill")
    p_new.add_argument("name")
    p_new.add_argument("--risk", choices=sorted(["none", "spend", "funds"]), required=True)
    p_new.add_argument("--description", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "lint":
        return lint.run(REPO, args.skills)
    if args.cmd == "scan":
        return scan.run(REPO, args.skills)
    root = scaffold.new_skill(REPO, args.name, args.risk, args.description)
    print(f"created {root.relative_to(REPO)}; fill in the TODOs, then: python3 -m hskill lint {args.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
