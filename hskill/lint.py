"""Run every rule over one or more skill folders."""
from __future__ import annotations

from pathlib import Path

from . import rules_body, rules_meta
from .frontmatter import SkillParseError, load
from .report import Finding, render


def lint_skill(root: Path, repo: Path) -> list[Finding]:
    try:
        s = load(root)
    except SkillParseError as exc:
        return [Finding("E", "parse", str(exc))]
    out: list[Finding] = []
    for rule in rules_meta.RULES:
        out += rule(s)
    out += rules_body.check_sections(s)
    out += rules_body.check_gates(s, repo)
    out += rules_body.check_files(s)
    return out


def skill_dirs(repo: Path, names: list[str]) -> list[Path]:
    base = repo / "skills"
    if names:
        return [base / n if not Path(n).is_dir() else Path(n) for n in names]
    return sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))


def run(repo: Path, names: list[str]) -> int:
    failed = 0
    for d in skill_dirs(repo, names):
        findings = lint_skill(d, repo)
        print(render(d.name, findings))
        failed += any(f.level == "E" for f in findings)
    print(f"\n{failed} skill(s) failed" if failed else "\nall skills pass")
    return 1 if failed else 0
