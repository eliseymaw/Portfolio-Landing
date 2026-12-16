"""Make a local mono voice edit and captions from a list of selected takes."""

import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

RATE = 48000
WIDTH = 3  # signed 24-bit little endian
BLOCK = 65536


class EditError(ValueError):
    """Invalid source, timing or subtitle data."""


def samples(value):
    """Round a timestamp in seconds to the nearest audio sample."""
    if type(value) not in (int, float) or not 0 <= value <= 86400:
        raise EditError("Время должно быть числом от 0 до 86 400 секунд.")
    return round(value * RATE)


@dataclass(frozen=True)
class Take:
    left: int
    right: int
    start: int
    end: int

    def timing(self):
        return {
            "sourceIn": self.left / RATE,
            "sourceOut": self.right / RATE,
            "start": self.start / RATE,
            "end": self.end / RATE,
        }


def plan(rows, source_frames, fade):
    """Keep the supplied edit order. Intervals are left-inclusive, right-exclusive."""
    if not isinstance(rows, list) or not rows:
        raise EditError("Нужен непустой список фрагментов.")
    if type(fade) is not int or not 0 <= fade <= RATE:
        raise EditError("Длина перехода должна быть от 0 до 1 секунды.")
    result = []
    pos = 0
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise EditError(f"Фрагмент {i} должен быть объектом.")
        left, right = samples(row.get("sourceIn")), samples(row.get("sourceOut"))
        if left >= right or right > source_frames:
            raise EditError(f"Фрагмент {i} пуст или выходит за границы записи.")
        if right - left < 2 * fade:
            raise EditError(f"Фрагмент {i} слишком короткий для двух плавных краёв.")
        end = pos + right - left
        if end * WIDTH > (1 << 32) - 44:
            raise EditError("Результат не помещается в обычный файл WAV.")
        result.append(Take(left, right, pos, end))
        pos = end - fade
    return result


def read_block(stream, frames):
    data = stream.read(frames * WIDTH)
    if len(data) != frames * WIDTH:
        raise EditError("Аудиозапись закончилась раньше ожидаемого.")
    return data


def crossfade(left, right):
    """Linear complementary gains. Equal, in-phase samples keep their level."""
    if len(left) != len(right) or len(left) % WIDTH:
        raise EditError("Не совпадают размеры участков склейки.")
    result = bytearray()
    last = len(left) // WIDTH - 1
    for i, offset in enumerate(range(0, len(left), WIDTH)):
        a = int.from_bytes(left[offset:offset + WIDTH], "little", signed=True)
        b = int.from_bytes(right[offset:offset + WIDTH], "little", signed=True)
        y = round((a * (last - i) + b * i) / last) if last else round((a + b) / 2)
        result.extend(y.to_bytes(WIDTH, "little", signed=True))
    return result


def render(pcm, dest, takes, fade):
    """Only keep the two edges and a small sample block in memory."""
    zero = bytes(fade * WIDTH)
    tail = zero
    with wave.open(str(dest), "wb") as target:
        target.setparams((1, WIDTH, RATE, takes[-1].end, "NONE", "not compressed"))
        for take in takes:
            pcm.seek(take.left * WIDTH)
            head = read_block(pcm, fade)
            target.writeframesraw(crossfade(tail, head))
            remaining = take.right - take.left - 2 * fade
            while remaining:
                n = min(remaining, BLOCK)
                target.writeframesraw(read_block(pcm, n))
                remaining -= n
            tail = read_block(pcm, fade)
        target.writeframesraw(crossfade(tail, zero))
        if target.tell() != takes[-1].end:
            raise EditError("Длина дорожки расходится с монтажным листом.")


def srt_stamp(ms):
    minutes, short = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    secs, sub = divmod(short, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{sub:03}"


def as_srt(rows, takes):
    """Split overlaps between adjacent takes in half to avoid overlapping text."""
    if not any("text" in row for row in rows):
        return ""
    out = []
    start = 0
    for i, (row, take) in enumerate(zip(rows, takes)):
        text = row.get("text", "")
        if not isinstance(text, str) or "-->" in text:
            raise EditError(f"Неверный текст в строке {i + 1}.")
        lines = [line.strip() for line in text.strip().splitlines()]
        if any(not line for line in lines):
            raise EditError(f"Пустая строка внутри титра {i + 1}.")
        stop = take.end
        if i + 1 < len(takes):
            stop = (take.end + takes[i + 1].start) // 2
        end = round(stop * 1000 / RATE)
        if lines:
            if end <= start:
                raise EditError("Слишком короткий титр для формата SRT.")
            times = f"{srt_stamp(start)} --> {srt_stamp(end)}"
            out.append("\n".join([str(len(out) + 1), times, *lines, ""]))
        start = end
    return "\n".join(out)


def decode(source, dest, ffmpeg):
    command = [
        ffmpeg, "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file,pipe",
        "-i", str(source.resolve()), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE),
        "-f", "s24le", "-c:a", "pcm_s24le", str(dest),
    ]
    try:
        job = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError as e:
        raise EditError("Не найден FFmpeg. Укажите путь через --ffmpeg.") from e
    if job.returncode or not dest.is_file() or dest.stat().st_size < WIDTH:
        raise EditError("Не удалось прочитать первую звуковую дорожку через FFmpeg.")


def build(source, edit, output, fade_ms=20, ffmpeg="ffmpeg"):
    if not source.is_file() or not edit.is_file():
        raise EditError("Проверьте пути к записи и монтажному листу.")
    if output.exists() or output.is_symlink():
        raise EditError("Папка результата уже существует. Выберите новое имя.")
    if not math.isfinite(fade_ms) or not 0 <= fade_ms <= 1000:
        raise EditError("Переход должен занимать от 0 до 1000 мс.")
    fade = round(fade_ms * RATE / 1000)
    rows = json.loads(edit.read_text(encoding="utf-8-sig"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        raw = Path(tmp) / "raw.pcm"
        decode(source, raw, ffmpeg)
        takes = plan(rows, raw.stat().st_size // WIDTH, fade)
        subtitles = as_srt(rows, takes)
        bundle = Path(tmp) / "result"
        bundle.mkdir()
        with raw.open("rb") as pcm:
            render(pcm, bundle / "voice.wav", takes, fade)
        report = {"sampleRate": RATE, "fadeSamples": fade, "samples": takes[-1].end,
                  "duration": takes[-1].end / RATE, "takes": [t.timing() for t in takes]}
        (bundle / "timing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if subtitles:
            (bundle / "voice.srt").write_text(subtitles, encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise EditError("Путь к результату уже занят.")
        bundle.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description="Склейка реплик и пересчёт субтитров")
    parser.add_argument("source", type=Path, help="локальная запись со звуком")
    parser.add_argument("edit", type=Path, help="фрагменты в JSON")
    parser.add_argument("output", type=Path, help="новая папка для результата")
    parser.add_argument("--fade-ms", type=float, default=20, help="переход в мс, по умолчанию 20")
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG") or "ffmpeg")
    args = parser.parse_args()
    try:
        info = build(**vars(args))
    except (ValueError, OSError, wave.Error) as e:
        print(f"Ошибка монтажа. {e}", file=sys.stderr)
        return 2
    print(f"Фрагментов {len(info['takes'])}, длительность {info['duration']:.3f} с.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
