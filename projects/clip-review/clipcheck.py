"""Inspect a local video. The report never contains paths, tags, images or voices."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys


class ReviewError(Exception):
    """The input could not be decoded or measured."""


def measure(log):
    """Read FFmpeg filter output without copying input metadata into the report."""
    sizes = set()
    times = []
    video_end = 0.0
    audio_start, audio_end = None, 0.0
    loudness, peak = None, None
    intervals = {"black": [], "freeze": [], "silence": []}
    pending = {}

    def record(kind, start, end):
        intervals[kind].append([round(start, 3), round(max(end, start), 3)])

    for line in log.splitlines():
        if line.startswith("[showinfo@src ") and " pts_time:" in line:
            fields = dict(re.findall(r"\b(pts_time|duration_time|s):\s*(\S+)", line))
            t = float(fields["pts_time"])
            sizes.add(fields["s"])
            times.append(t)
            duration = fields.get("duration_time", "0")
            video_end = t + (0.0 if duration == "N/A" else float(duration))
        elif line.startswith("[ashowinfo@snd ") and " pts_time:" in line:
            fields = dict(re.findall(r"\b(pts_time|rate|nb_samples):\s*(\S+)", line))
            t = float(fields["pts_time"])
            if audio_start is None:
                audio_start = t
            audio_end = t + int(fields["nb_samples"]) / int(fields["rate"])
        elif line.startswith("[") and "black_start:" in line:
            m = re.search(r"black_start:(\S+) black_end:(\S+)", line)
            if m:
                record("black", float(m[1]), float(m[2]))
        elif line.startswith("[") and ("silence_" in line or "freeze_" in line) and (
            "silencedetect" in line or "freezedetect" in line
        ):
            for kind, event, stamp in re.findall(
                r"(silence|freeze)_(start|end):\s*([+\-0-9.eE]+)", line
            ):
                if event == "start":
                    pending[kind] = float(stamp)
                elif kind in pending:
                    record(kind, pending.pop(kind), float(stamp))
        elif line.strip().startswith("I:") and "LUFS" in line:
            loudness = float(line.split()[1])
        elif line.strip().startswith("Peak:") and "dBFS" in line:
            db = float(line.split()[1])
            peak = db if math.isfinite(db) else None

    if not times:
        raise ReviewError("FFmpeg не вернул ни одного видеокадра.")
    if video_end <= times[-1]:
        if len(times) < 2:
            raise ReviewError("Не удалось измерить длительность кадра.")
        video_end = times[-1] + times[-1] - times[-2]
    # At EOF blackdetect reports the timestamp of the last black frame, not
    # its end. Only extend a zero-length report for a single final frame.
    if intervals["black"] and intervals["black"][-1] == [round(times[-1], 3)] * 2:
        intervals["black"][-1][1] = round(video_end, 3)
    for kind, start in pending.items():
        record(kind, start, audio_end if kind == "silence" else video_end)

    audio = None
    if audio_start is not None:
        audio = {
            "start_s": round(audio_start, 3),
            "end_s": round(audio_end, 3),
            "integrated_lufs": loudness,
            "true_peak_dbtp": peak,
        }
    review = []
    if len(sizes) > 1:
        review.append("Размер изображения меняется по ходу видео.")
    if audio and abs(audio_start - times[0]) > 0.1:
        review.append("Разница между началом звука и картинки больше 0,1 с.")
    if audio and abs(video_end - audio_end) > 0.1:
        review.append("Разница между концом звука и картинки больше 0,1 с.")
    if peak is not None and peak >= 0:
        review.append("Проверьте пиковый уровень звука.")
    return {
        "frames": len(times),
        "dimensions": sorted(sizes),
        "video_start_s": round(times[0], 3),
        "video_end_s": round(video_end, 3),
        "duration_s": round(max(audio_end, video_end), 3),
        "audio": audio,
        "review_intervals_s": intervals,
        "review_notes": review,
    }


def decode(source, ffmpeg, filters):
    command = [
        ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-loglevel", "info",
        "-xerror", "-filter_threads", "1", "-threads", "2", "-protocol_whitelist", "file",
        "-i", str(source.resolve()), *filters, "-f", "null", "-",
    ]
    try:
        job = subprocess.run(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, timeout=600, env={**os.environ, "LC_ALL": "C"},
        )
    except FileNotFoundError as e:
        raise ReviewError("Не найден FFmpeg. Укажите путь через --ffmpeg.") from e
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ReviewError("Не удалось завершить запуск FFmpeg.") from e
    if job.returncode:
        raise ReviewError("Проверьте видеофайл и доступность нужных фильтров FFmpeg.")
    return job.stderr.decode("utf-8", errors="replace")


def inspect(source, ffmpeg):
    source = Path(source)
    if not source.is_file():
        raise ReviewError("Укажите существующий локальный видеофайл.")
    # Two passes prevent concurrent FFmpeg filters interleaving partial log lines.
    # Measure the displayed size before scaling down for freeze/black detection.
    video = decode(source, ffmpeg, [
        "-map", "0:v:0", "-vf", "showinfo@src=checksum=0,scale=120:-2:flags=area,"
        "blackdetect=d=0:pix_th=0.10:pic_th=0.98,freezedetect=n=-55dB:d=1.5",
        "-fps_mode", "passthrough",
    ])
    header = video.partition("Stream mapping:")[0]
    has_sound = bool(re.search(r"Stream #0:[^\n]+: Audio:", header))
    audio = ""
    if has_sound:
        audio = decode(source, ffmpeg, [
            "-map", "0:a:0", "-af", "ashowinfo@snd,silencedetect=n=-50dB:d=0.5,"
            "ebur128=peak=true:framelog=verbose",
        ])
    try:
        result = measure(video + "\n" + audio)
        if has_sound and result["audio"] is None:
            raise ReviewError("Аудиодорожка объявлена, но звук не декодирован.")
        return result
    except (ValueError, KeyError, ZeroDivisionError, IndexError) as e:
        raise ReviewError("Не удалось разобрать метки времени FFmpeg.") from e


def deviations(report, size=None, audio="any", max_seconds=None):
    issues = []
    if size and report["dimensions"] != [size]:
        issues.append(f"Ожидался размер {size}.")
    if audio == "required" and report["audio"] is None:
        issues.append("Нет обязательной аудиодорожки.")
    if audio == "absent" and report["audio"] is not None:
        issues.append("В файле есть лишняя аудиодорожка.")
    if max_seconds is not None and report["duration_s"] > max_seconds:
        issues.append(f"Превышена длительность в {max_seconds:g} с.")
    return issues


def main():
    parser = argparse.ArgumentParser(description="Проверка локального видео перед сдачей")
    parser.add_argument("video", type=Path)
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG") or "ffmpeg")
    parser.add_argument("--size", help="Например, 1080x1920")
    parser.add_argument("--audio", choices=("required", "absent", "any"), default="any")
    parser.add_argument("--max-seconds", type=float)
    args = parser.parse_args()
    if args.size and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", args.size):
        parser.error("Размер указывается в формате 1080x1920.")
    maximum = args.max_seconds
    if maximum is not None and (not math.isfinite(maximum) or maximum <= 0):
        parser.error("Укажите положительную длительность.")
    try:
        report = inspect(args.video, args.ffmpeg)
    except ReviewError as e:
        print(str(e), file=sys.stderr)
        return 2
    report["mismatches"] = deviations(report, args.size, args.audio, maximum)
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return int(bool(report["mismatches"]))


if __name__ == "__main__":
    sys.exit(main())
