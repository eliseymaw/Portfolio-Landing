from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest

import compare


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.settings = json.loads((compare.HERE / "cuts.json").read_text(encoding="utf-8"))

    def render(self, inline):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / "films"
            project.mkdir()
            out = project / "notes.html"
            for film in self.settings["files"]:
                p = project / film["path"]
                p.parent.mkdir(parents=True, exist_ok=True)
                p.touch()
            calls = []

            def preview(request):
                calls.append(request)
                return "data:image/jpeg;base64,YnVpbGQ="

            compare.build(self.settings, out, standalone=inline, preview=preview)
            self.assertEqual(len(calls), 2 + len(self.settings["chapters"]))
            result = out.read_text(encoding="utf-8")
            self.assertNotIn(str(project), result)
            return result

    def test_chapter_limits(self):
        data = compare.validate(self.settings)
        self.assertNotIn("src", self.settings["files"][0])
        for item in data["chapters"]:
            before, after = item["before"], item["after"]
            for i, frame in enumerate(item["at"]):
                self.assertGreaterEqual(frame - before, 0)
                self.assertLessEqual(frame + after, data["files"][i]["frames"])
        self.assertEqual(data["chapters"][0]["after"], 288)

    def test_distinct_clocks(self):
        self.settings["files"][0]["frames"] = 512
        self.settings["chapters"][3]["at"][0] = 334
        page = self.render(True)
        self.assertIn('data-a="334" data-b="168"', page)
        self.assertIn('0:13,36 <span class="arr">→</span> 0:06,72', page)
        self.assertIn("<style>", page)
        self.assertNotIn('<script src=', page)
        self.assertNotIn('rel="stylesheet"', page)

    def test_static_page(self):
        page = self.render(False)
        self.assertEqual(page.count("<video "), 2)
        self.assertEqual(page.count("data-scene="), 6)
        self.assertIn('<script src="player.js">', page)
        self.assertIn('<link rel="stylesheet"', page)
        self.assertNotIn("autoplay", page)

    def test_paths_and_filenames(self):
        self.assertEqual(compare.local("Еще/Тест #1.mp4"), "%D0%95%D1%89%D0%B5/%D0%A2%D0%B5%D1%81%D1%82%20%231.mp4")
        self.assertEqual(compare.local("../film/test.mp4"), "../film/test.mp4")
        for value in ["/clip.mp4", "//example.com/test.mp4", "https://example.com/v.mp4",
                      "a:b.mp4", "film\n.mp4", "sample.avi", "clip\\movie.mp4", ""]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                compare.local(value)

    def test_scene_out_of_bounds(self):
        for key, bad in [
            ("before", 1), ("after", 289), ("after", 0), ("after", 1.5),
            ("at", [0]), ("at", [0, -1]), ("thumb", 288)
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                data = compare.validate(self.settings)
                data["chapters"][0][key] = bad
                compare.validate(data)

    def test_fps(self):
        for fps in [True, 0, 29.97, -25, 121]:
            with self.subTest(fps=fps), self.assertRaises(ValueError):
                compare.validate({**self.settings, "fps": fps})
        self.assertEqual(compare.stamp(1501, 25), "1:00,04")
        self.assertEqual(compare.stamp(10, 30), "0:00,33")

    def test_html_text(self):
        self.settings["title"] = "One < Two & Three"
        self.settings["chapters"][0]["body"] = "</script> & follow-up"
        page = self.render(False)
        self.assertIn("One &lt; Two &amp; Three", page)
        self.assertIn(r"\u003c/script> & follow-up", page)

    def test_missing_video(self):
        with TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            compare.build(self.settings, Path(tmp) / "sample.html")

    def test_links(self):
        for link in ["//example.com", "local", "http://example.com", "https:///nowhere"]:
            with self.subTest(link=link), self.assertRaises(ValueError):
                compare.link(link)


if __name__ == "__main__":
    unittest.main()
