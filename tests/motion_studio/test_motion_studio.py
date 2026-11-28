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


def motion(*args, cwd=None, env=None):
    import os
    return subprocess.run([sys.executable, str(ENGINE / "motion.py"), *args], capture_output=True, text=True, cwd=cwd,
                          env=dict(os.environ, **env) if env else None)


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


class SilentFilm(unittest.TestCase):
    """The skill does not depend on ElevenLabs: a silent film has no voice, no key and no narration files."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.env = {"HERMES_HOME": str(self.tmp / "home"), "MOTION_FILMS_DIR": str(self.tmp / "films")}
        self.film = self.tmp / "films" / "demo" / "motion-studio"
        self.film.mkdir(parents=True)
        shutil.copy(FIX, self.film / "script.md")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def init(self, *extra):
        r = motion("init", str(self.film / "script.md"), *extra, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_init_silent_writes_the_mode_and_no_voice(self):
        import json
        r = self.init("--silent")
        cfg = json.loads((self.film / "film.json").read_text())
        self.assertTrue(cfg["silent"])
        self.assertIsNone(cfg["voice"])
        self.assertIn("silent film", r.stdout)
        self.assertNotIn("no narration voice yet", r.stdout)

    def test_narrate_voice_and_translate_refuse(self):
        self.init("--silent")
        for cmd in (["narrate"], ["voice", "list"], ["translate", "init", "de"]):
            r = motion(*cmd, cwd=self.film, env=self.env)
            self.assertNotEqual(r.returncode, 0, cmd)
            self.assertIn("silent", r.stdout + r.stderr, cmd)

    def test_voiced_init_is_unchanged(self):
        import json
        self.init()
        self.assertNotIn("silent", json.loads((self.film / "film.json").read_text()))

    def test_clock_ignores_narration_and_follows_wpm(self):
        import json
        self.init("--silent")
        from motion import clock
        scene = sorted(p for p in self.film.iterdir() if (p / "spec.json").exists())[1]
        base = clock.scene_clock(str(scene))
        self.assertFalse(base["has_audio"])
        self.assertTrue(base["silent"])
        cfg = json.loads((self.film / "film.json").read_text())
        cfg["timing"]["wpm"] = 40                      # a very slow read: the chapter must get longer
        (self.film / "film.json").write_text(json.dumps(cfg))
        self.assertGreater(clock.scene_clock(str(scene))["dur"], base["dur"])
        (self.film / "narration.json").write_text(json.dumps({"scenes": {scene.name: {"text_hash": "x", "dur": 1, "lead": 0, "speech_end": 1, "sentences": [], "start": 0}}}))
        self.assertFalse(clock.scene_clock(str(scene))["has_audio"])      # a stray narration file is never used

    def test_verify_fails_on_narration_in_a_silent_film(self):
        self.init("--silent")
        r = motion("verify", cwd=self.film, env=self.env)
        self.assertIn("silent film: no narration, no voice", r.stdout)
        (self.film / "narration.json").write_text("{}")
        r = motion("verify", cwd=self.film, env=self.env)
        self.assertIn("narration or a voice is present", r.stdout)
        self.assertIn("NOT VERIFIED", r.stdout)

    def test_wrapper_runs_without_the_voice_venv(self):
        r = subprocess.run(["bash", str(SKILL / "scripts" / "motion"), "--help"], capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "HERMES_HOME": str(self.tmp / "none")})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_setup_voice_is_opt_in(self):
        setup = (SKILL / "scripts" / "setup.sh").read_text()
        self.assertIn("--with-voice", setup)
        self.assertRegex(setup, r'if \[ "\$with_voice" = 1 \]; then\s+\[ -x "\$venv')       # the venv is made only inside the flag
        r = subprocess.run(["bash", str(SKILL / "scripts" / "setup.sh"), "--bogus"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_skill_key_is_optional(self):
        head = (SKILL / "SKILL.md").read_text().split("---")[1]
        self.assertRegex(head, r"name: ELEVENLABS_API_KEY[\s\S]*?optional: true")
        self.assertNotRegex(head.split("required_environment_variables")[0], r"(?i)elevenlabs[^\n]*\n[^\n]*\n[^\n]*narrated")


if __name__ == "__main__":
    unittest.main()
