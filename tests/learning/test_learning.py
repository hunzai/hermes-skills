"""factcheck.py gate, the practice-sheet template compiles to 4 A4 pages, and the school-style chapter template passes its check."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "learning-material"
sys.path.insert(0, str(SKILL / "scripts"))
import factcheck  # noqa: E402

SOURCES = [{"id": "s01", "url": "https://www.nasa.gov/sky", "title": "Sky", "publisher": "NASA", "tier": 1, "accessed": "2026-11-25"},
           {"id": "s02", "url": "https://www.britannica.com/sky", "title": "Sky", "publisher": "Britannica", "tier": 2, "accessed": "2026-11-25"}]
CLAIMS = [{"id": "c01", "kind": "fact", "text": "Air scatters blue light more.", "evidence": [{"source": "s02", "quote": "blue is scattered more"}]},
          {"id": "c02", "kind": "number", "text": "Sunlight takes 8 minutes to arrive.", "evidence": [{"source": "s01", "quote": "about 8 minutes"}]}]


class FactCheck(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.write(CLAIMS, SOURCES)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, claims, sources):
        (self.dir / "claims.jsonl").write_text("\n".join(json.dumps(c) for c in claims))
        (self.dir / "sources.jsonl").write_text("\n".join(json.dumps(s) for s in sources))

    def text(self, body):
        p = self.dir / "chapter.md"
        p.write_text(body)
        return p

    def qa(self, supported):
        p = self.dir / "round-1.json"
        p.write_text(json.dumps({"round": 1, "results": [{"claim": c, "verdict": "SUPPORTED"} for c in supported]}))
        return p

    def test_clean(self):
        t = self.text("# Sky\n\nAir scatters blue light more [c01]. Light takes 8 minutes to arrive [c02].\n")
        self.assertEqual(factcheck.run(self.dir, self.qa(["c01", "c02"]), [t]), [])

    def test_untagged_figure(self):
        t = self.text("Light takes 8 minutes to arrive.\n")
        self.assertTrue(any("no claim tag" in p for p in factcheck.run(self.dir, None, [t])))

    def test_claim_not_supported_by_qa(self):
        t = self.text("Light takes 8 minutes [c02].\n")
        self.assertTrue(any("not SUPPORTED" in p for p in factcheck.run(self.dir, self.qa(["c01"]), [t])))

    def test_number_needs_tier_one(self):
        claims = [dict(CLAIMS[1], evidence=[{"source": "s02", "quote": "8 minutes"}])]
        self.write(claims, SOURCES)
        self.assertTrue(any("tier-1" in p for p in factcheck.run(self.dir, None, [])))

    def test_banned_and_http_sources(self):
        self.write(CLAIMS, [dict(SOURCES[0], url="https://en.wikipedia.org/wiki/Sky"), dict(SOURCES[1], url="http://x.org")])
        problems = factcheck.run(self.dir, None, [])
        self.assertTrue(any("not allowed" in p for p in problems))
        self.assertTrue(any("https://" in p for p in problems))

    def test_unknown_tag(self):
        t = self.text("Something [c09].\n")
        self.assertTrue(any("unknown claim c09" in p for p in factcheck.run(self.dir, None, [t])))


@unittest.skipUnless(shutil.which("tectonic") and shutil.which("pdfinfo"), "needs tectonic + pdfinfo")
class Template(unittest.TestCase):
    def pages(self, name):
        work = Path(tempfile.mkdtemp())
        try:
            shutil.copy(SKILL / "templates" / f"{name}.tex", work)
            subprocess.run(["tectonic", "-X", "compile", f"{name}.tex"], cwd=work, check=True, capture_output=True)
            info = subprocess.run(["pdfinfo", str(work / f"{name}.pdf")], capture_output=True, text=True).stdout
            self.assertIn("595.28 x 841.89 pts (A4)", info)
            return int(info.split("Pages:")[1].split()[0])
        finally:
            shutil.rmtree(work)

    def test_practice_sheet_is_four_a4_pages_without_images(self):
        self.assertEqual(self.pages("practice-sheet"), 4)

    def test_science_sheet_is_six_a4_pages_without_images(self):
        self.assertEqual(self.pages("science-practice"), 6)


@unittest.skipUnless(shutil.which("tectonic") and shutil.which("pdfinfo") and shutil.which("pdftotext"), "needs tectonic + poppler")
class SchoolStyle(unittest.TestCase):
    STYLE = SKILL / "references" / "school-style" / "scripts"

    def run_script(self, *args):
        return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)

    def test_new_chapter_then_check(self):
        work = Path(tempfile.mkdtemp())
        try:
            made = self.run_script(self.STYLE / "new_chapter.py", work, "ch01-test", "--num", "1", "--en", "Test", "--de", "Test")
            self.assertEqual(made.returncode, 0, made.stderr)
            ch = work / "ch01-test"
            # the untouched template must FAIL (TEMPLATE-CONTENT left), the cleaned one must PASS
            self.assertNotEqual(self.run_script(self.STYLE / "check_chapter.py", ch).returncode, 0)
            for f in ("theme", "read", "exercises"):
                p = ch / f"{f}.tex"
                p.write_text("\n".join(l for l in p.read_text().splitlines() if "TEMPLATE-CONTENT" not in l))
            ok = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertIn("PASS", ok.stdout)
        finally:
            shutil.rmtree(work)

    def test_raw_colour_is_refused(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.run_script(self.STYLE / "new_chapter.py", work, "ch01-test", "--num", "1", "--en", "T", "--de", "T")
            ch = work / "ch01-test"
            for f in ("theme", "read", "exercises"):
                p = ch / f"{f}.tex"
                p.write_text("\n".join(l for l in p.read_text().splitlines() if "TEMPLATE-CONTENT" not in l))
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\begin{rows}", "\\textcolor{red}{x}\\begin{rows}", 1))
            bad = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("FAIL", bad.stdout)
        finally:
            shutil.rmtree(work)


if __name__ == "__main__":
    unittest.main()
