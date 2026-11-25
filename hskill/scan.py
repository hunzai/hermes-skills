"""Run Hermes's own install-time security scanner (tools/skills_guard.py from the
hermes-agent package) over every skill, as a community tap install would.

A skill that is not allowed here cannot be installed from this repo by anyone,
so CI fails on it. Needs `pip install hermes-agent`.
"""
from __future__ import annotations

from pathlib import Path


def run(repo: Path, names: list[str]) -> int:
    try:
        from tools import skills_guard as guard  # module of the hermes-agent package
    except ImportError:
        print("scan needs the hermes-agent package: pip install hermes-agent")
        return 2
    from .lint import skill_dirs
    blocked = 0
    for d in skill_dirs(repo, names):
        result = guard.scan_skill(d, source="community")
        allowed, reason = guard.should_allow_install(result)
        print(f"{'ok   ' if allowed else 'BLOCK'} {d.name}: {result.verdict} — {reason}")
        for f in result.findings:
            if f.severity in ("critical", "high") or not allowed:
                print(f"    [{f.severity}] {f.pattern_id} {f.file}:{f.line}  {f.match[:80]}")
        blocked += not allowed
    print(f"\n{blocked} skill(s) would be blocked" if blocked else "\nall skills installable from a community tap")
    return 1 if blocked else 0
