"""Read a SKILL.md into (frontmatter dict, markdown body)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FENCE = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.S)


@dataclass
class Skill:
    root: Path
    meta: dict
    body: str
    sections: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.root.name

    @property
    def hermes(self) -> dict:
        return ((self.meta.get("metadata") or {}).get("hermes")) or {}

    @property
    def house(self) -> dict:
        return ((self.meta.get("metadata") or {}).get("house")) or {}

    def section(self, title: str) -> str:
        """Text of one `## title` section (up to the next `## `), or ''."""
        m = re.search(rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)", self.body, re.S | re.M)
        return m.group(1) if m else ""

    def files(self) -> list[Path]:
        skip = {"__pycache__", ".venv", "node_modules"}
        return [p for p in sorted(self.root.rglob("*"))
                if p.is_file() and not skip.intersection(p.parts)]


class SkillParseError(ValueError):
    pass


def load(root: Path) -> Skill:
    path = root / "SKILL.md"
    if not path.is_file():
        raise SkillParseError(f"{root}: no SKILL.md")
    m = FENCE.match(path.read_text(encoding="utf-8"))
    if not m:
        raise SkillParseError(f"{path}: frontmatter must open and close with '---'")
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        raise SkillParseError(f"{path}: frontmatter is not valid YAML: {exc}") from exc
    if not isinstance(meta, dict):
        raise SkillParseError(f"{path}: frontmatter must be a mapping")
    body = m.group(2)
    sections = re.findall(r"^## (.+?)\s*$", body, re.M)
    return Skill(root=root, meta=meta, body=body, sections=sections)
