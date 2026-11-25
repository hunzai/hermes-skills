"""Frontmatter rules: the Hermes schema plus this repo's house fields."""
from __future__ import annotations

import re

from .frontmatter import Skill
from .report import Finding

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
PLATFORMS = {"macos", "linux", "windows"}
RISKS = {"none", "spend", "funds"}


def check_identity(s: Skill) -> list[Finding]:
    out, m = [], s.meta
    name = m.get("name")
    if not name:
        out.append(Finding("E", "name-missing", "frontmatter `name` is required"))
    elif not NAME_RE.match(str(name)):
        out.append(Finding("E", "name-format", f"`name` {name!r} must be lowercase kebab-case, <= 64 chars"))
    elif name != s.name:
        out.append(Finding("E", "name-dir", f"`name` {name!r} must equal the folder name {s.name!r} (the install slug)"))
    for key in ("version", "author", "license"):
        if not m.get(key):
            out.append(Finding("E", f"{key}-missing", f"frontmatter `{key}` is required"))
    if m.get("version") and not SEMVER_RE.match(str(m["version"])):
        out.append(Finding("E", "version-format", "`version` must be MAJOR.MINOR.PATCH"))
    bad = set(m.get("platforms") or []) - PLATFORMS
    if bad:
        out.append(Finding("E", "platforms", f"unknown platforms {sorted(bad)}; valid: {sorted(PLATFORMS)}"))
    return out


def check_description(s: Skill) -> list[Finding]:
    d = str(s.meta.get("description") or "").strip()
    if not d:
        return [Finding("E", "description-missing", "frontmatter `description` is required")]
    out = []
    if len(d) > 1024:
        out.append(Finding("E", "description-long", f"description is {len(d)} chars; agentskills.io caps it at 1024"))
    if "use when" not in d.lower():
        out.append(Finding("E", "description-trigger", "description must say when to load it ('Use when ...')"))
    return out


def check_hermes(s: Skill) -> list[Finding]:
    out = []
    if not s.hermes.get("tags"):
        out.append(Finding("E", "tags", "metadata.hermes.tags must list at least one tag"))
    for i, var in enumerate(s.meta.get("required_environment_variables") or []):
        if not isinstance(var, dict) or not var.get("name"):
            out.append(Finding("E", "env-entry", f"required_environment_variables[{i}] needs a `name`"))
        elif not var.get("help"):
            out.append(Finding("E", "env-help", f"env var {var['name']} needs `help` (where to get it)"))
    for i, c in enumerate(s.hermes.get("config") or []):
        if not isinstance(c, dict) or not c.get("key") or not c.get("description"):
            out.append(Finding("E", "config-entry", f"metadata.hermes.config[{i}] needs `key` and `description`"))
    return out


def check_house(s: Skill) -> list[Finding]:
    """House rule: every skill states its risk; risky skills list named gates."""
    out, h = [], s.house
    risk = h.get("risk")
    if risk not in RISKS:
        return [Finding("E", "risk", f"metadata.house.risk must be one of {sorted(RISKS)}")]
    gates = h.get("gates") or []
    if risk != "none" and not gates:
        out.append(Finding("E", "gates-missing", f"risk={risk} skills must list metadata.house.gates"))
    if len(set(gates)) != len(gates):
        out.append(Finding("E", "gates-dupe", "metadata.house.gates has duplicate ids"))
    return out


RULES = [check_identity, check_description, check_hermes, check_house]
