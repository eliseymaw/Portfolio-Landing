"""Assemble the 96 original frames as a silent, web-ready H.264 loop."""

import argparse
import os
import shutil
import statistics
import struct
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--frames", type=Path, default=here / "build" / "frames")
parser.add_argument("--out", type=Path, default=here / "Cassis.mp4")
parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG") or "ffmpeg")
args = parser.parse_args()
if shutil.which(args.ffmpeg) is None:
    raise SystemExit("Install FFmpeg or provide --ffmpeg with its full executable path.")
for i in range(1, 97):
    p = args.frames / f"food-{i:04}.png"
    with p.open("rb") as f:
        header = f.read(24)
        f.seek(-8, 2)
        if (
            header[:8] != b"\x89PNG\r\n\x1a\n"
            or struct.unpack(">2I", header[16:24]) != (1152, 720)
            or f.read(4) != b"IEND"
        ):
            raise SystemExit(f"Missing, damaged or wrong-sized frame: {p.name}")
args.out.parent.mkdir(parents=True, exist_ok=True)
run = [args.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror"]
with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
    path = Path(tmp) / "Cassis.mp4"
    subprocess.run(
        [
            *run,
            "-framerate",
            "24",
            "-start_number",
            "1",
            "-i",
            str(args.frames / "food-%04d.png"),
            "-frames:v",
            "96",
            "-map_metadata",
            "-1",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-threads",
            "4",
            "-crf",
            "17",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "48",
            "-movflags",
            "+faststart",
            str(path),
        ],
        check=True,
    )
    data = path.read_bytes()
    assert data.find(b"moov") > 0 and data.find(b"moov") < data.find(b"mdat")
    assert b"file:///" not in data and b"mailto:" not in data
    sample = subprocess.run(
        [
            *run,
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-vf",
            "scale=160:100:flags=area",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    assert len(sample) == 96 * 16000
    frames = [sample[i : i + 16000] for i in range(0, len(sample), 16000)]

    def mad(a, b):
        return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

    motion = [mad(a, b) for a, b in zip(frames, frames[1:] + frames[:1])]
    assert min(motion) > 0
    assert motion[-1] < (max(motion[:-1]) * 1.15)
    assert min(max(x) - min(x) for x in frames) > 100
    print(
        f"Cassis | 96 frames | 4 s | {len(data)} bytes | min/median/max MAD "
        f"{min(motion):.3f}/{statistics.median(motion):.3f}/{max(motion):.3f} | seam {motion[-1]:.3f}"
    )
    os.replace(path, args.out)
