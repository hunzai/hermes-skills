"""motion-studio engine: imports, CLI, script check, and the Hermes-specific changes (no env reads,
no built-in brand, ElevenLabs through the SDK, hand models as files)."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "motion-studio"
ENGINE = SKILL / "engine"
FIX = Path(__file__).resolve().parent / "fixtures" / "seed-and-pebble.md"
sys.path.insert(0, str(ENGINE))


def motion(*args, cwd=None):
    return subprocess.run([sys.executable, str(ENGINE / "motion.py"), *args], capture_output=True, text=True, cwd=cwd)


class Engine(unittest.TestCase):
    def test_help(self):
        r = motion("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("music", r.stdout)

    def test_check_fixture_script(self):
        r = motion("check", str(FIX))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotRegex(r.stdout, r"(?i)\berror")

    def test_no_environ_access(self):
        for p in (ENGINE / "motion").glob("*.py"):
            self.assertNotRegex(p.read_text(), r"os\.environ\b", p.name)
            self.assertNotRegex(p.read_text(), r"os\.getenv\([^)]*(KEY|TOKEN|SECRET)", p.name)

    def test_no_bundled_brand(self):
        from motion import brand
        self.assertIsNone(brand.DEFAULT_NAME)
        tmp = Path(tempfile.mkdtemp())
        try:
            self.assertIsNone(brand.find(str(tmp), {}))
        finally:
            shutil.rmtree(tmp)
        for p in ENGINE.rglob("*"):
            if p.is_file() and p.suffix in (".py", ".ts", ".tsx", ".mjs", ".json", ".md"):
                self.assertNotRegex(p.read_text(errors="replace"), r"(?i)ibex", str(p))

    def test_hand_models_are_files(self):
        for side in ("left", "right"):
            data = (ENGINE / "remotion" / "assets" / "hands" / f"{side}.glb").read_bytes()
            self.assertEqual(data[:4], b"glTF")
        self.assertFalse((ENGINE / "remotion" / "lib" / "looks" / "hands-data.ts").exists())
        self.assertIn("asset/inline", (ENGINE / "remotion" / "driver.mjs").read_text())

    def test_tts_uses_sdk(self):
        src = (ENGINE / "motion" / "tts.py").read_text()
        self.assertNotIn("urllib", src)
        self.assertIn("convert_with_timestamps", src)


if __name__ == "__main__":
    unittest.main()
