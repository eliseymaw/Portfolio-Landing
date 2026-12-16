from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import wave

from voicecut import RATE, WIDTH, EditError, as_srt, build, crossfade, plan, render, srt_stamp


def pack(values):
    return b"".join(v.to_bytes(WIDTH, "little", signed=True) for v in values)


def take(start, end, text=None):
    row = {"sourceIn": start, "sourceOut": end}
    if text is not None:
        row["text"] = text
    return row


class TimingTests(unittest.TestCase):
    def test_overlap_once_per_join(self):
        rows = [take(0, 1.5), take(4, 5), take(9, 10.1)]
        cuts = plan(rows, 11 * RATE, 960)
        self.assertEqual([c.start for c in cuts], [0, 71040, 118080])
        self.assertEqual(cuts[-1].end, 170880)

    def test_source_can_be_reordered(self):
        cuts = plan([take(3, 4), take(0, 1), take(3, 4)], 4 * RATE, 0)
        self.assertEqual([c.left for c in cuts], [3 * RATE, 0, 3 * RATE])
        self.assertEqual(cuts[-1].end, 3 * RATE)

    def test_invalid_times(self):
        for bad in (-1, float("nan"), float("inf"), "0.5", None, True, 90000):
            with self.subTest(bad=bad), self.assertRaises(EditError):
                plan([take(bad, 1)], 2 * RATE, 0)

    def test_empty_or_invalid_order(self):
        for rows in ([], {}, [1], [{}], [take(1, 0)], [take(0, 0)], [take(0, 1.01)]):
            with self.subTest(rows=rows), self.assertRaises(EditError):
                plan(rows, RATE, 0)

    def test_too_little_material(self):
        with self.assertRaises(EditError):
            plan([take(0, 0.039)], RATE, 960)

    def test_edge_length(self):
        cuts = plan([take(0, .04), take(.04, .08)], RATE, 960)
        self.assertEqual(cuts[-1].end, 2880)

    def test_fade_bounds(self):
        for length in (-1, RATE + 1):
            with self.subTest(length=length), self.assertRaises(EditError):
                plan([take(0, 1)], RATE, length)

    def test_srt_boundary(self):
        rows = [take(1, 2, "Один\nдубль"), take(4, 5, "Ещё один")]
        block = as_srt(rows, plan(rows, 5 * RATE, 960))
        self.assertIn("00:00:00,000 --> 00:00:00,990\nОдин\nдубль", block)
        self.assertIn("\n\n2\n00:00:00,990 --> 00:00:01,980\nЕщё один", block)

    def test_optional_text_and_gap(self):
        rows = [take(0, .5), take(1, 2, "Звук"), take(2, 4)]
        self.assertEqual(as_srt(rows, plan(rows, 4 * RATE, 0)),
                         "1\n00:00:00,500 --> 00:00:01,500\nЗвук\n")
        self.assertEqual(as_srt(rows[:1], plan(rows[:1], RATE, 0)), "")

    def test_bad_caption(self):
        for value in (12, "До --> После", "Один\n\nДва"):
            rows = [take(0, .5, value)]
            with self.subTest(value=value), self.assertRaises(EditError):
                as_srt(rows, plan(rows, RATE, 0))

    def test_timestamp_rollover(self):
        self.assertEqual(srt_stamp(3600000 + 62005), "01:01:02,005")


class AudioTests(unittest.TestCase):
    def test_opposite_signs(self):
        self.assertEqual(crossfade(pack([-20] * 5), pack([20] * 5)), pack([-20, -10, 0, 10, 20]))

    def test_in_phase(self):
        data = pack([-8388608, -123, 0, 42, 8388607])
        self.assertEqual(crossfade(data, data), data)
        self.assertEqual(crossfade(b"", b""), b"")
        self.assertEqual(crossfade(pack([8]), pack([4])), pack([6]))

    def test_invalid_block(self):
        with self.assertRaises(EditError):
            crossfade(pack([1]), b"")

    def test_render_samples(self):
        # 12 samples per take with a three-sample join
        cuts = plan([take(0, 12 / RATE), take(12 / RATE, 24 / RATE)], 24, 3)
        source = BytesIO(pack([100] * 12 + [200] * 12))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "test.wav"
            render(source, out, cuts, 3)
            with wave.open(str(out), "rb") as wav:
                self.assertEqual(wav.getnframes(), 21)
                expected = [0, 50] + [100] * 8 + [150] + [200] * 8 + [100, 0]
                self.assertEqual(wav.readframes(21), pack(expected))

    def test_truncated_source(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(EditError):
            render(BytesIO(b""), Path(tmp) / "short.wav", plan([take(0, 1)], RATE, 0), 0)


FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg")


@unittest.skipUnless(FFMPEG, "requires local FFmpeg")
class FileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.audio = self.root / "пробный дубль.wav"
        self.order = self.root / "план.json"
        self.output = self.root / "вариант 1"
        with wave.open(str(self.audio), "wb") as wav:
            wav.setparams((2, 2, 24000, 24000, "NONE", "not compressed"))
            wav.writeframes((b"\x20\x01\x20\x01" * 24000))
        self.order.write_text(json.dumps([take(0, .4, "А"), take(.5, 1, "Б")]), encoding="utf-8-sig")

    def test_full_export(self):
        info = build(self.audio, self.order, self.output, ffmpeg=FFMPEG)
        self.assertEqual(info["samples"], 42240)
        self.assertEqual(info["duration"], .88)
        report = (self.output / "timing.json").read_text(encoding="utf-8")
        self.assertEqual(info, json.loads(report))
        self.assertNotIn(self.audio.stem, report)
        self.assertNotIn("text", report)
        self.assertIn("Б", (self.output / "voice.srt").read_text(encoding="utf-8"))
        with wave.open(str(self.output / "voice.wav"), "rb") as wav:
            self.assertEqual(wav.getparams()[:4], (1, 3, 48000, 42240))

    def test_preserve_existing(self):
        before = self.audio.read_bytes()
        with self.assertRaises(EditError):
            build(self.audio, self.order, self.audio, ffmpeg=FFMPEG)
        self.assertEqual(before, self.audio.read_bytes())

    def test_failure_leaves_no_folder(self):
        self.order.write_text('[{"sourceIn": 0, "sourceOut": 2}]', encoding="utf-8")
        with self.assertRaises(EditError):
            build(self.audio, self.order, self.output, ffmpeg=FFMPEG)
        self.assertEqual({self.audio, self.order}, set(self.root.iterdir()))

    def test_broken_audio(self):
        self.audio.write_bytes(b"broken")
        with self.assertRaises(EditError):
            build(self.audio, self.order, self.output, ffmpeg=FFMPEG)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
