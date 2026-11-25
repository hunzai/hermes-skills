"""Finding type and printing."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    level: str  # "E" error (fails the lint) or "W" warning
    code: str
    message: str


def render(skill: str, findings: list[Finding]) -> str:
    if not findings:
        return f"ok    {skill}"
    lines = [f"FAIL  {skill}" if any(f.level == "E" for f in findings) else f"warn  {skill}"]
    lines += [f"  [{f.level}] {f.code}: {f.message}" for f in findings]
    return "\n".join(lines)
