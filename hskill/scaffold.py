"""Create a new skill folder that already passes the linter's structure rules."""
from __future__ import annotations

from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "templates" / "SKILL.md.tmpl"
GATES = """## Gates

Every gate below is a hard stop. Name the gate id when you stop at it.

- **G1 confirm** — show exactly what will be spent or changed and wait for an explicit "yes".
"""


def new_skill(repo: Path, name: str, risk: str, description: str) -> Path:
    root = repo / "skills" / name
    if root.exists():
        raise SystemExit(f"{root} already exists; nothing is overwritten")
    gates = "[G1]" if risk != "none" else "[]"
    text = TEMPLATE.read_text(encoding="utf-8").format(
        name=name, description=description, risk=risk, gates=gates,
        gates_section=GATES if risk != "none" else "",
        title=name.replace("-", " ").title(),
    )
    for sub in ("scripts", "references"):
        (root / sub).mkdir(parents=True)
        (root / sub / ".gitkeep").touch()
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    return root
