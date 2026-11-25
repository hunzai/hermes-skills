"""Body and file rules: sections, gates, parity, portability, secrets, privacy."""
from __future__ import annotations

import re
from pathlib import Path

from .frontmatter import Skill
from .report import Finding

REQUIRED_SECTIONS = ["When to Use", "Procedure", "Pitfalls", "Verification"]
MAX_BODY = 24_000          # Hermes skill_manage "oversized-body" threshold
MAX_REFERENCES = 60        # Hermes "references-sprawl" threshold
NON_PORTABLE = [
    (re.compile(r"/home/[a-z]|/Users/[A-Za-z]"), "absolute home path"),
    (re.compile(r"CLAUDE_PLUGIN_ROOT|~/\.claude|\.claude-plugin"), "Claude Code path (use ${HERMES_SKILL_DIR})"),
]
SECRET_VAR = re.compile(r"\$\{?([A-Z][A-Z0-9_]*(?:_API_KEY|_TOKEN|_SECRET|_KEY))\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
SKILL_REF = re.compile(r"\$\{HERMES_SKILL_DIR\}/([\w./-]+)")
LOCAL_REF = re.compile(r"`((?:references|templates|scripts|assets|examples)/[\w./-]+)`")
TEXT = {".md", ".py", ".sh", ".yaml", ".yml", ".json", ".tex", ".latex", ".lua", ".txt"}


def check_sections(s: Skill) -> list[Finding]:
    out = [Finding("E", "section-missing", f"body needs a `## {t}` section")
           for t in REQUIRED_SECTIONS if t not in s.sections]
    if len(s.body) > MAX_BODY:
        out.append(Finding("E", "body-size", f"body is {len(s.body)} chars (> {MAX_BODY}); move detail to references/"))
    refs = list((s.root / "references").glob("*")) if (s.root / "references").is_dir() else []
    if len(refs) > MAX_REFERENCES:
        out.append(Finding("E", "references-sprawl", f"{len(refs)} reference files (> {MAX_REFERENCES})"))
    return out


def check_gates(s: Skill, repo: Path) -> list[Finding]:
    """Every declared gate is written in `## Gates` and mapped in the migration doc."""
    gates = s.house.get("gates") or []
    if not gates:
        return []
    out, text = [], s.section("Gates")
    if not text:
        return [Finding("E", "gates-section", "risky skill needs a `## Gates` section")]
    for g in gates:
        if not re.search(rf"\*\*{re.escape(g)}\b", text):
            out.append(Finding("E", "gate-undocumented", f"gate {g} is declared but not written as **{g} ...** in ## Gates"))
    written = set(re.findall(r"\*\*(G\d+)\b", text))
    for g in sorted(written - set(gates)):
        out.append(Finding("E", "gate-undeclared", f"gate {g} is in ## Gates but not in metadata.house.gates"))
    if s.house.get("migrated_from"):
        doc = repo / "docs" / "migration" / f"{s.name}.md"
        if not doc.is_file():
            out.append(Finding("E", "parity-doc", f"migrated skill needs docs/migration/{s.name}.md"))
        else:
            mapped = doc.read_text(encoding="utf-8")
            for g in gates:
                if not re.search(rf"\|\s*{re.escape(g)}\s*\|", mapped):
                    out.append(Finding("E", "parity-gap", f"gate {g} has no row in docs/migration/{s.name}.md"))
    return out


def _texts(s: Skill):
    for p in s.files():
        if p.suffix in TEXT or p.name == "SKILL.md":
            yield p, p.read_text(encoding="utf-8", errors="replace")


def check_files(s: Skill) -> list[Finding]:
    out = []
    declared = {v.get("name") for v in s.meta.get("required_environment_variables") or [] if isinstance(v, dict)}
    for path, text in _texts(s):
        rel = path.relative_to(s.root)
        for rx, why in NON_PORTABLE:
            if rx.search(text):
                out.append(Finding("E", "non-portable", f"{rel}: {why}"))
        for var in sorted(set(SECRET_VAR.findall(text)) - declared):
            out.append(Finding("E", "secret-undeclared", f"{rel}: uses ${var}; declare it in required_environment_variables"))
        for addr in sorted(set(EMAIL.findall(text))):
            if not addr.endswith(("example.com", "noreply.github.com")):
                out.append(Finding("E", "privacy-email", f"{rel}: contains an email address ({addr})"))
    for ref in sorted(set(SKILL_REF.findall(s.body)) | set(LOCAL_REF.findall(s.body))):
        if not (s.root / ref.rstrip(".")).exists():
            out.append(Finding("E", "dangling-ref", f"SKILL.md points at {ref}, which does not exist"))
    return out
