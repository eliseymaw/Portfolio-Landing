"""Self-contained checks with generated signals. No footage or Internet needed."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from clipcheck import ReviewError, deviations, inspect, measure


FFMPEG = os.environ.get("FFMPEG") or "ffmpeg"


class LogTests(unittest.TestCase):
    def test_no_decoded_frames(self):
        with self.assertRaises(ReviewError):
            measure("")

    def test_trailing_freeze_without_end_and_older_duration_format(self):
        lines = [
            f"[showinfo@src @ 0] n: {i} pts_time:{i / 2} s:640x360"
            for i in range(6)
        ]
        lines.append("[freezedetect @ 0] lavfi.freezedetect.freeze_start: 1.5")
        report = measure("\n".join(lines))
        self.assertEqual(report["frames"], 6)
        self.assertEqual(report["review_intervals_s"]["freeze"], [[1.5, 3.0]])

    def test_paths_are_local(self):
        with self.assertRaises(ReviewError):
            inspect("https://example.invalid/demo.mp4", FFMPEG)


@unittest.skipUnless(shutil.which(FFMPEG), "Set FFMPEG or add it to PATH.")
class DecodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name)
        cls.normal = cls.make_clip(
            "example", "testsrc2=s=90x160:r=25:d=2", "sine=frequency=440:sample_rate=48000:d=2"
        )
        cls.motion = inspect(cls.normal, FFMPEG)
        cls.hold = inspect(cls.make_clip(
            "pause", "color=c=black:s=160x90:r=25:d=2", "anullsrc=r=48000:cl=stereo:d=2"
        ), FFMPEG)

    @classmethod
    def make_clip(cls, stem, image, sound=None):
        target = cls.folder / (stem + ".mkv")
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", image]
        if sound:
            cmd.extend(["-f", "lavfi", "-i", sound, "-c:a", "pcm_s16le"])
        subprocess.run([*cmd, "-c:v", "ffv1", str(target)], check=True, timeout=30)
        return target

    def test_measurement(self):
        self.assertEqual(self.motion["frames"], 50)
        self.assertEqual(self.motion["duration_s"], 2.0)
        self.assertEqual(self.motion["dimensions"], ["90x160"])
        self.assertIsNotNone(self.motion["audio"]["true_peak_dbtp"])
        self.assertIsNotNone(self.motion["audio"]["integrated_lufs"])
        self.assertFalse(any(self.motion["review_intervals_s"].values()))
        self.assertFalse(deviations(self.motion, size="90x160", audio="required", max_seconds=2.0))

    def test_silence_freeze_black_are_review_markers(self):
        for kind in ("black", "freeze", "silence"):
            with self.subTest(kind=kind):
                intervals = self.hold["review_intervals_s"][kind]
                self.assertEqual(len(intervals), 1)
                self.assertLess(intervals[0][0], 0.05)
                self.assertGreater(intervals[0][1], 1.90)
        self.assertEqual(deviations(self.hold), [])
        json.dumps(self.hold, allow_nan=False)

    def test_audio_optional(self):
        clip = self.make_clip("without-sound", "testsrc2=s=160x90:r=25:d=2")
        report = inspect(clip, FFMPEG)
        self.assertIsNone(report["audio"])
        self.assertFalse(deviations(report, audio="absent"))
        self.assertEqual(len(deviations(report, audio="required")), 1)

    def test_single_black_frames(self):
        clip = self.make_clip(
            "blink", "color=blue:s=160x90:r=25:d=2,"
            "drawbox=0:0:iw:ih:black:t=fill:enable='eq(n,0)+eq(n,25)+eq(n,49)'"
        )
        report = inspect(clip, FFMPEG)
        self.assertEqual(report["review_intervals_s"]["black"], [
            [0.0, 0.04], [1.0, 1.04], [1.96, 2.0],
        ])

    def test_explicit_specs_only(self):
        mismatches = deviations(self.motion, size="160x90", audio="absent", max_seconds=1.99)
        self.assertEqual(len(mismatches), 3)
        self.assertEqual(deviations(self.motion), [])

    def test_audio_shorter_than_image(self):
        clip = self.make_clip(
            "short-audio", "testsrc2=s=160x90:r=25:d=2", "sine=frequency=440:d=1"
        )
        report = inspect(clip, FFMPEG)
        self.assertAlmostEqual(report["audio"]["end_s"], 1.0, places=2)
        self.assertAlmostEqual(report["video_end_s"], 2.0, places=2)
        self.assertTrue(report["review_notes"])

    def test_broken_file(self):
        broken = self.folder / "empty.mp4"
        broken.touch()
        with self.assertRaises(ReviewError) as ctx:
            inspect(broken, FFMPEG)
        self.assertNotIn(str(broken), str(ctx.exception))

    def test_report_contains_no_path(self):
        data = json.dumps(self.motion, allow_nan=False)
        self.assertNotIn(self.normal.name, data)
        self.assertNotIn(str(self.folder), data)


if __name__ == "__main__":
    unittest.main()
