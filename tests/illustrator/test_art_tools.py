"""art_tools: trim keeps the subject with a margin, crop refuses a box outside the picture, style-ref embeds."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "illustrator" / "scripts"))
import art_tools  # noqa: E402


class ArtTools(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        im = Image.new("RGB", (400, 300), (250, 244, 228))            # cream paper
        ImageDraw.Draw(im).rectangle((100, 80, 200, 160), fill=(60, 120, 60))
        self.src = self.dir / "a.jpg"
        im.save(self.src, quality=95)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_trim_keeps_subject_with_margin(self):
        box = art_tools.trim(self.src, self.dir / "t.jpg", pad=0.1)
        self.assertLessEqual(box[0], 100 - 9)
        self.assertGreaterEqual(box[2], 200 + 9)
        self.assertEqual(Image.open(self.dir / "t.jpg").size, (box[2] - box[0], box[3] - box[1]))

    def test_trim_blank_picture_fails(self):
        Image.new("RGB", (50, 50), "white").save(self.dir / "blank.jpg")
        with self.assertRaises(SystemExit):
            art_tools.trim(self.dir / "blank.jpg", self.dir / "x.jpg")

    def test_crop_bounds(self):
        art_tools.crop(self.src, self.dir / "c.jpg", (10, 10, 110, 60))
        self.assertEqual(Image.open(self.dir / "c.jpg").size, (100, 50))
        with self.assertRaises(SystemExit):
            art_tools.crop(self.src, self.dir / "c.jpg", (0, 0, 500, 10))

    def test_style_ref(self):
        p = self.dir / "p.json"
        p.write_text(json.dumps({"prompt": "a bird", "image_input": ["old"]}))
        art_tools.style_ref(self.src, [p], max_side=64)
        d = json.loads(p.read_text())
        self.assertEqual(len(d["image_input"]), 1)
        self.assertTrue(d["image_input"][0].startswith("data:image/jpeg;base64,"))
        self.assertEqual(d["prompt"], "a bird")


if __name__ == "__main__":
    unittest.main()
