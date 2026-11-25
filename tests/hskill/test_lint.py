"""The linter must pass the real skills and catch each kind of violation."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from hskill import lint, scaffold  # noqa: E402


def codes(findings):
    return {f.code for f in findings if f.level == "E"}


class LintRealSkills(unittest.TestCase):
    def test_every_published_skill_passes(self):
        for d in lint.skill_dirs(REPO, []):
            with self.subTest(skill=d.name):
                self.assertEqual(codes(lint.lint_skill(d, REPO)), set())


class LintCatches(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        shutil.copytree(REPO / "hskill", self.repo / "hskill")
        (self.repo / "docs" / "migration").mkdir(parents=True)
        shutil.copytree(REPO / "skills" / "jupiter-trading", self.repo / "skills" / "jupiter-trading")
        shutil.copy(REPO / "docs" / "migration" / "jupiter-trading.md", self.repo / "docs" / "migration")
        self.skill = self.repo / "skills" / "jupiter-trading"
        self.md = self.skill / "SKILL.md"

    def tearDown(self):
        shutil.rmtree(self.repo)

    def edit(self, old, new, path=None):
        p = path or self.md
        text = p.read_text()
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, 1))

    def errors(self):
        return codes(lint.lint_skill(self.skill, self.repo))

    def test_copy_starts_clean(self):
        self.assertEqual(self.errors(), set())

    def test_missing_section(self):
        self.edit("## Pitfalls", "## Gotchas")
        self.assertIn("section-missing", self.errors())

    def test_gate_declared_but_not_written(self):
        self.edit("- **G12 all signatures**", "- all signatures")
        self.assertIn("gate-undocumented", self.errors())

    def test_gate_written_but_not_declared(self):
        self.edit("- **G13 compatible flags**", "- **G13 compatible flags**\n- **G99 extra** — x")
        self.assertIn("gate-undeclared", self.errors())

    def test_gate_without_parity_row(self):
        self.edit("| G7 |", "| G7x |", self.repo / "docs" / "migration" / "jupiter-trading.md")
        self.assertIn("parity-gap", self.errors())

    def test_claude_path(self):
        self.edit("bash $J/preflight.sh", "bash ${CLAUDE_PLUGIN_ROOT}/scripts/preflight.sh")
        self.assertIn("non-portable", self.errors())

    def test_home_path(self):
        (self.skill / "scripts" / "x.sh").write_text("cat /home/alice/wallet.json\n")
        self.assertIn("non-portable", self.errors())

    def test_undeclared_secret(self):
        (self.skill / "scripts" / "x.py").write_text('print("${OPENAI_API_KEY}")\n')
        self.assertIn("secret-undeclared", self.errors())

    def test_email(self):
        (self.skill / "references" / "x.md").write_text("contact someone@gmail.com\n")
        self.assertIn("privacy-email", self.errors())

    def test_dangling_reference(self):
        self.edit("`references/spot.md`", "`references/nope.md`")
        self.assertIn("dangling-ref", self.errors())

    def test_name_must_match_folder(self):
        self.edit("name: jupiter-trading", "name: jupiter")
        self.assertIn("name-dir", self.errors())

    def test_description_needs_trigger(self):
        self.edit("Use when asked", "Handy when asked")
        self.assertIn("description-trigger", self.errors())

    def test_risk_required(self):
        self.edit("risk: funds", "risk: lots")
        self.assertIn("risk", self.errors())


class Scaffold(unittest.TestCase):
    def test_new_skill_has_required_structure(self):
        repo = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(REPO / "hskill", repo / "hskill")
            root = scaffold.new_skill(repo, "demo-skill", "spend", "Does a demo.")
            errs = codes(lint.lint_skill(root, repo))
            self.assertFalse(errs & {"section-missing", "gates-section", "gate-undocumented", "parse", "name-dir"}, errs)
            with self.assertRaises(SystemExit):
                scaffold.new_skill(repo, "demo-skill", "none", "again")
        finally:
            shutil.rmtree(repo)


if __name__ == "__main__":
    unittest.main()
