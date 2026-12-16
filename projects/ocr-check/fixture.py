"""Generate a small, intentionally difficult order table and run local OCR."""

import csv
import json
import os
import platform
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from replay import ROW_HEIGHT, HEADER, WIDTH, SPLIT

ROOT = Path(__file__).parent.resolve()
ROWS = [
    ("LP-O214", "Amber lamp"),
    ("LP-0214", "Blue lamp"),
    ("DR-I075", "Outdoor driver"),
    ("DR-1075", "Indoor driver"),
    ("SW-S219", "Wall switch"),
    ("SW-5219", "Floor switch"),
    ("CB-B319", "Copper cable"),
    ("CB-8319", "Steel cable"),
    ("BX-Z614", "Metal box"),
    ("BX-2614", "Plastic box"),
    ("PL-G451", "Red plate"),
    ("PL-6451", "White plate"),
    ("KD-3274", "Tall frame"),
    ("FT-7463", "Track mount"),
    ("HR-4923", "Corner bracket"),
    ("MN-3487", "Cable clip"),
]


def generate():
    with (ROOT / "items.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["sku", "name"])
        writer.writerows(ROWS)
    canvas = Image.new("RGB", (WIDTH, HEADER + len(ROWS) * ROW_HEIGHT + 8), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", 23)
    bold = ImageFont.truetype("arialbd.ttf", 20)
    draw.rectangle((0, 0, WIDTH, HEADER-1), fill="#e1ebfa")
    draw.text((22, 30), "Item code", font=bold, fill="#23374a", anchor="lm")
    draw.text((SPLIT + 20, 30), "Description", font=bold, fill="#23374a", anchor="lm")
    for i, (sku, name) in enumerate(ROWS):
        y = HEADER + i * ROW_HEIGHT
        draw.line((0, y, WIDTH, y), fill="#d3d9e1")
        for x, text in [(22, sku), (SPLIT + 20, name)]:
            draw.text((x, y + ROW_HEIGHT // 2), text, font=font, fill="#172333", anchor="lm")
    canvas.save(ROOT / "items.png")


def recognize():
    windows = Path(os.environ["SystemRoot"])
    framework = windows / "Microsoft.NET/Framework64/v4.0.30319"
    metadata = windows / "System32/WinMetadata"
    assemblies = ["System.Runtime", "System.Runtime.WindowsRuntime",
                  "System.Runtime.InteropServices.WindowsRuntime", "System.Web.Extensions"]
    refs = [framework / f"{name}.dll" for name in assemblies]
    refs += [metadata / f"Windows.{name}.winmd"
             for name in ("Foundation", "Storage", "Graphics", "Media", "Globalization")]
    with TemporaryDirectory(dir=ROOT) as folder:
        exe = Path(folder) / "Recognize.exe"
        subprocess.run(
            [framework / "csc.exe", "/nologo", f"/out:{exe}",
             *(f"/r:{ref}" for ref in refs), ROOT / "Recognize.cs"],
            check=True, cwd=ROOT, timeout=30,
        )
        data = json.loads(subprocess.check_output([exe, ROOT / "items.png"], cwd=ROOT, timeout=45))
    data["os"] = platform.version()
    (ROOT / "words.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
    recognize()
