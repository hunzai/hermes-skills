"""Offline tests for prediction_ledger: a fake Replicate client, no API calls.

Run: python3 -m unittest discover -s tests -t .
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "illustrator" / "scripts"))
import prediction_ledger as L  # noqa: E402


class FakePred:
    def __init__(self, pid, script):
        self.id, self._script, self.error, self.output = pid, list(script), None, None
        self.status = self._script.pop(0)

    def reload(self):
        if self._script:
            self.status = self._script.pop(0)
        if self.status == "succeeded":
            self.output = f"https://example/{self.id}.mp4"


class FakePredictions:
    def __init__(self):
        self.created, self.store, self.next_script = 0, {}, ["starting", "succeeded"]

    def create(self, model, input):
        self.created += 1
        p = FakePred(f"p{self.created}", self.next_script)
        self.store[p.id] = p
        return p

    def get(self, pid):
        return self.store[pid]


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakePredictions()
        L.replicate.predictions = self.fake
        L.POLL_S = 0
        self.dir = Path(tempfile.mkdtemp())

    def test_success_creates_once_and_clears(self):
        out, pid, resumed = L.run_once("m", {}, self.dir, "a.mp4|m", "fp")
        self.assertEqual((pid, resumed, self.fake.created), ("p1", False, 1))
        self.assertIsNotNone(L.pending_for(self.dir, "a.mp4|m"))  # kept until saved
        L.done(self.dir, "a.mp4|m")
        self.assertFalse((self.dir / L.LEDGER_NAME).exists())

    def test_timeout_then_rerun_resumes_without_paying(self):
        self.fake.next_script = ["processing"] * 50 + ["succeeded"]
        with self.assertRaises(L.StillRunning):
            L.run_once("m", {}, self.dir, "a.mp4|m", "fp", max_wait_s=-1)
        self.assertEqual(L.pending_for(self.dir, "a.mp4|m")["id"], "p1")
        out, pid, resumed = L.run_once("m", {}, self.dir, "a.mp4|m", "fp")
        self.assertEqual((pid, resumed, self.fake.created), ("p1", True, 1))

    def test_failed_download_resumes_same_prediction(self):
        L.run_once("m", {}, self.dir, "a.mp4|m", "fp")  # caller never calls done()
        out, pid, resumed = L.run_once("m", {}, self.dir, "a.mp4|m", "fp")
        self.assertEqual((pid, resumed, self.fake.created), ("p1", True, 1))

    def test_failed_prediction_allows_fresh_run(self):
        self.fake.next_script = ["starting", "failed"]
        with self.assertRaises(RuntimeError):
            L.run_once("m", {}, self.dir, "a.mp4|m", "fp")
        self.assertIsNone(L.pending_for(self.dir, "a.mp4|m"))
        self.fake.next_script = ["starting", "succeeded"]
        L.run_once("m", {}, self.dir, "a.mp4|m", "fp")
        self.assertEqual(self.fake.created, 2)

    def test_changed_prompt_is_a_new_job(self):
        self.fake.next_script = ["processing"] * 50
        with self.assertRaises(L.StillRunning):
            L.run_once("m", {}, self.dir, "a.mp4|m", "fp1", max_wait_s=-1)
        self.fake.next_script = ["starting", "succeeded"]
        out, pid, resumed = L.run_once("m", {}, self.dir, "a.mp4|m", "fp2")
        self.assertEqual((pid, resumed, self.fake.created), ("p2", False, 2))

    def test_fingerprint_tracks_local_media(self):
        img = self.dir / "still.jpg"
        img.write_bytes(b"x")
        a = L.fingerprint({"image": "still.jpg"}, self.dir, ("image",))
        img.write_bytes(b"xy")
        b = L.fingerprint({"image": "still.jpg"}, self.dir, ("image",))
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main(verbosity=1)
