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
            (work / "syllabus.md").write_text("# Syllabus\n| 1 | test |\n")
            ch = work / "ch01-test"
            # the untouched template must FAIL (TEMPLATE-CONTENT left), the cleaned one must PASS
            self.assertNotEqual(self.run_script(self.STYLE / "check_chapter.py", ch).returncode, 0)
            for f in ("theme.tex", "read.tex", "exercises.tex", "ch01-test.md"):
                p = ch / f
                p.write_text("\n".join(l for l in p.read_text().splitlines() if "TEMPLATE-CONTENT" not in l))
            no_german = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertIn("german-native.md", no_german.stdout)   # German not written by the native pass: refused
            self.finish(ch)
            ok = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertIn("PASS", ok.stdout)
            self.assertIn("read 2 pages", ok.stdout)
        finally:
            shutil.rmtree(work)

    def grammar(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_grammar", self.STYLE / "check_grammar.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m

    def finish(self, ch):
        """What the native-German writer and the independent reviewer do, simulated: bank rows from the printed pairs, audit all ok."""
        import re
        g = self.grammar(); ch = Path(ch)
        guide = ch / (ch.name + ".md")
        guide.write_text(guide.read_text().replace("(replace this line)", "what, do"))
        self.run_script(self.STYLE / "check_grammar.py", ch, "--write-brief")
        src, rows, hints = g.load(str(ch))
        pairs = {}
        for n, m, en, de in rows:
            a, b = g.norm(g.key_of(g.text_of(en))), g.norm(g.key_of(g.text_of(de)))
            if g.complete(a) and g.complete(b): pairs[a] = b
        out = []
        for l in (ch / "german-native.md").read_text().splitlines():
            mm = re.match(r"\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*\?", l)
            if mm and mm.group(2) in pairs: l = "| %s | %s | %s | %s | back | - | - |" % (mm.group(1), mm.group(2), mm.group(3), pairs[mm.group(2)])
            elif l.startswith("Writer:"): l = "Writer: test native pass"
            out.append(l)
        (ch / "german-native.md").write_text("\n".join(out))
        self.run_script(self.STYLE / "check_grammar.py", ch, "--write-audit")
        a = (ch / "grammar-audit.md").read_text().replace("| ? | ? | ? | ? |", "| ok | ok | ok | ok |").replace("Reviewer: ?", "Reviewer: test reviewer")
        (ch / "grammar-audit.md").write_text(a)

    def clean_chapter(self, work, name="ch01-test"):
        self.run_script(self.STYLE / "new_chapter.py", work, name, "--num", "1", "--en", "T", "--de", "T")
        (work / "syllabus.md").write_text("# Syllabus\n| 1 | test |\n")
        ch = work / name
        for f in ("theme.tex", "read.tex", "exercises.tex", f"{name}.md"):
            p = ch / f
            p.write_text("\n".join(l for l in p.read_text().splitlines() if "TEMPLATE-CONTENT" not in l))
        return ch

    def test_read_must_be_two_squeezed_pages_with_a_concept(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work)
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\readmode", "").replace("\\concept{", "\\iffalse\\concept{").replace("{Äpfel}}\n", "{Äpfel}}\\fi\n", 1))
            bad = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertTrue("exactly 2" in bad.stdout or "small pictures" in bad.stdout or "body type" in bad.stdout, bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_lesson_must_build_on_the_previous_chapter(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.clean_chapter(work, "ch01-test")
            self.run_script(self.STYLE / "new_chapter.py", work, "ch02-next", "--num", "2", "--en", "N", "--de", "N")
            ch2 = work / "ch02-next"
            for f in ("theme.tex", "read.tex", "exercises.tex", "ch02-next.md"):
                p = ch2 / f
                p.write_text("\n".join(l for l in p.read_text().splitlines() if "TEMPLATE-CONTENT" not in l))
            self.run_script(self.STYLE / "check_chapter.py", work / "ch01-test")  # builds ch01's read.pdf
            bad = self.run_script(self.STYLE / "check_chapter.py", ch2)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("previous chapter (ch01-test)", bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_wrong_verb_form_in_a_prompt_is_refused(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work); self.finish(ch)
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\W{She} \\V{likes} \\R{bananas}", "\\W{She} \\V{like} \\R{bananas}", 1))
            bad = self.run_script(self.STYLE / "check_grammar.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("SUBJECT-VERB", bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_printed_german_must_be_the_native_pass_german(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work); self.finish(ch)
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\R{Bücher}", "\\R{die Bücher}", 1))
            bad = self.run_script(self.STYLE / "check_grammar.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("native-German pass wrote", bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_word_by_word_german_calque_is_refused(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work); self.finish(ch)
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\W{Ich} \\V{mag} \\R{Bücher}", "\\W{Ich} \\V{bin} \\R{kalt}", 1))
            bad = self.run_script(self.STYLE / "check_grammar.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("Mir ist kalt", bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_grammar_review_goes_stale_when_a_sentence_changes(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work); self.finish(ch)
            self.assertEqual(self.run_script(self.STYLE / "check_grammar.py", ch).returncode, 0)
            a = ch / "grammar-audit.md"
            a.write_text(a.read_text().replace("sentences-hash: ", "sentences-hash: 0", 1))
            bad = self.run_script(self.STYLE / "check_grammar.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("out of date", bad.stdout)
        finally:
            shutil.rmtree(work)

    def test_raw_colour_is_refused(self):
        work = Path(tempfile.mkdtemp())
        try:
            ch = self.clean_chapter(work)
            r = ch / "read.tex"
            r.write_text(r.read_text().replace("\\begin{rows}", "\\textcolor{red}{x}\\begin{rows}", 1))
            bad = self.run_script(self.STYLE / "check_chapter.py", ch)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("FAIL", bad.stdout)
        finally:
            shutil.rmtree(work)


if __name__ == "__main__":
    unittest.main()
