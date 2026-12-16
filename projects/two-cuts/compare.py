"""Build a static two-film review page. Python 3.10+ and FFmpeg."""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from html import escape
import json
import os
from pathlib import Path, PureWindowsPath
import subprocess
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parent


def need(test, message):
    if not test:
        raise ValueError(message)


def text(value):
    need(isinstance(value, str) and value.strip(), "Expected nonempty text")
    return escape(value.strip())


def frames(n, low=0, high=8640000):
    need(type(n) is int and low <= n <= high, f"Frame {n!r} is out of range {low}–{high}")
    return n


def local(name):
    """Keep local paths relative. Encode each file name for an HTML attribute."""
    need(isinstance(name, str) and name and name == name.strip(), "Expected a relative MP4 name")
    need(not PureWindowsPath(name).anchor and ":" not in name and "\\" not in name,
         "Use a relative path with forward slashes")
    need(not any(ord(c) < 32 for c in name) and name.lower().endswith(".mp4"), "Expected MP4")
    return quote(name, safe="/")


def link(url):
    u = urlsplit(url)
    need(u.scheme == "https" and u.hostname and not (u.username or u.password)
         and "\\" not in url and not any(c.isspace() for c in url), "Expected an HTTPS link")
    return escape(url, quote=True)


def validate(settings):
    s = deepcopy(settings)
    rate = frames(s["fps"], 1, 120)
    need(s.get("accent") in {"amber", "mint"}, "Choose amber or mint")
    for key in ("title", "label", "deck", "noteTitle", "footer"):
        text(s[key])
    need(len(s["files"]) == 2, "Two cuts required")
    counts = []
    for film in s["files"]:
        text(film["name"])
        film["src"] = local(film["path"])
        end = frames(film["frames"], 1)
        counts.append(end)
        frames(film["poster"], 0, end - 1)
    need(1 <= len(s["chapters"]) <= 16, "Expected 1 to 16 chapters")
    for item in s["chapters"]:
        text(item["name"])
        text(item["body"])
        pre = frames(item["before"])
        post = frames(item["after"], 1)
        need(pre + post >= 2, "Each interval needs at least two frames")
        need(len(item["at"]) == 2, "Two cue frames required")
        for i, at in enumerate(item["at"]):
            frames(at, pre, counts[i] - post)
        frames(item["thumb"], item["at"][1] - pre, item["at"][1] + post - 1)
    for ref in s["references"]:
        text(ref["name"])
        text(ref["body"])
        link(ref["href"])
    if "extra" in s:
        text(s["extra"]["name"])
        link(s["extra"]["href"])
    return s


def thumb(spec):
    path, frame, rate, size = spec
    kind = f"scale={size}:-2:flags=lanczos"
    if size < 200:
        kind += f",crop={size}:{size}"
    command = [os.environ.get("FFMPEG", "ffmpeg"), "-nostdin", "-v", "error", "-ss",
               f"{frame / rate:.8f}", "-threads", "2", "-i", str(path.resolve()), "-an",
               "-filter_threads", "1", "-vf", kind, "-frames:v", "1", "-q:v", "3",
               "-f", "image2pipe", "-vcodec", "mjpeg", "-"]
    image = subprocess.check_output(command, timeout=60)
    need(image.startswith(b"\xff\xd8"), f"No image at frame {frame} of {path.name}")
    return "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")


def stamp(frame, rate):
    minutes, rest = divmod(round(frame * 100 / rate), 6000)
    seconds, digits = divmod(rest, 100)
    return f"{minutes}:{seconds:02},{digits:02}"


def build(settings, output, *, preview=thumb, standalone=True):
    s = validate(settings)
    need(output.suffix.lower() == ".html", "The output should be an HTML file")
    fps = s["fps"]
    files = s["files"]
    paths = [output.parent / f["path"] for f in files]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    requests = [(p, f["poster"], fps, 486) for p, f in zip(paths, files)]
    for item in s["chapters"]:
        requests.append((paths[1], item["thumb"], fps, 104))
    with ThreadPoolExecutor(max_workers=2) as pool:
        art = list(pool.map(preview, requests))

    players, scenes, refs = [], [], []
    for i, film in enumerate(files):
        name = text(film["name"])
        href = film["src"]
        mark = "АБ"[i]
        players.append(f'''<figure>
        <figcaption><span>{mark}</span> {name} <time>{stamp(film["frames"], fps)}</time></figcaption>
        <div class="picture">
          <video width="1080" height="1920" playsinline muted preload="none" src="{href}" poster="{art[i]}" aria-label="{name}"></video>
          <button type="button" class="listen" aria-label="Звук дорожки {mark}" aria-pressed="false">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3Z"/><path class="on" d="M16 8Q20 12 16 16M19 5Q26 12 19 19"/><path class="off" d="m16 10 5 5m0-5-5 5"/></svg>
          </button>
        </div>
        <div class="rail"><span class="clock">0:00,00</span><a href="{href}" target="_blank" rel="noopener" aria-label="Открыть полностью, {name}">Весь ролик ↗</a></div>
      </figure>''')
    for n, chapter in enumerate(s["chapters"]):
        a, b = chapter["at"]
        t = f'{stamp(a, fps)} <span class="arr">→</span> {stamp(b, fps)}' if a != b else stamp(a, fps)
        scenes.append(f'''<button type="button" data-scene="{n}" data-a="{a}" data-b="{b}" data-pre="{chapter["before"]}" data-post="{chapter["after"]}">
          <img width="42" height="42" src="{art[2+n]}" alt="">
          <span>{text(chapter["name"])}</span><span class="times">{t}</span>
        </button>''')
    for row in s["references"]:
        refs.append(f'''<div><a href="{link(row["href"])}" rel="noopener noreferrer" target="_blank">{text(row["name"])} ↗</a><p>{text(row["body"])}</p></div>''')
    data = json.dumps([c["body"] for c in s["chapters"]], ensure_ascii=False).replace("<", r"\u003c")
    css = '<link rel="stylesheet" href="compare.css">'
    js = '<script src="player.js"></script>'
    if standalone:
        css = "<style>\n" + (HERE / "compare.css").read_text(encoding="utf-8") + "</style>"
        js = "<script>\n" + (HERE / "player.js").read_text(encoding="utf-8") + "</script>"
    extra = ""
    if "extra" in s:
        ex = s["extra"]
        extra = f'<a href="{link(ex["href"])}">{text(ex["name"])} ↗</a>'
    title = text(s["title"])
    label = text(s["label"])
    html = f'''<!doctype html>
<html lang="ru" data-theme="{s["accent"]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <meta name="referrer" content="no-referrer">
  <link rel="icon" href="data:,">
  <title>{title} · {label}</title>
  {css}
</head>
<body data-fps="{fps}">
  <header><span class="mark" aria-hidden="true"></span>{label}
    <span class="rate">{fps} кадр/с</span>
  </header>
  <main>
    <div class="spread">
      <section class="intro">
        <h1>{title}</h1>
        <p>{text(s["deck"])}</p>
      </section>
      <section class="viewer" aria-label="Сравнить два видео">
        <div class="pair">{"".join(players)}</div>
        <div id="transport" hidden>
          <div class="buttons">
            <button type="button" id="run">Смотреть</button>
            <button type="button" class="step" id="prev" title="Кадр назад" aria-label="Кадр назад">−1</button>
            <button type="button" class="step" id="next" title="Кадр вперёд" aria-label="Кадр вперёд">+1</button>
            <button type="button" id="cue">К моменту</button>
            <button type="button" id="repeat" aria-pressed="false" aria-label="Повторять отрывок" title="Повторять отрывок">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12V9q0-4 4-4h13m-4-3 4 3-4 3M21 12v3q0 4-4 4H4m4-3-4 3 4 3"/></svg>
            </button>
          </div>
          <div class="bar"><input id="line" type="range" min="0" max="1" value="0" step="1" aria-label="Кадр в отрывке"></div>
          <div class="info"><span id="audio"></span><span id="elapsed"></span></div>
        </div>
        <p id="error" role="alert"></p>
        <noscript>Для сравнения включите JavaScript или откройте ролики по отдельности.</noscript>
      </section>
      <section class="guide" hidden>
        <div class="listTitle"><h2>Выберите момент</h2><span id="count"></span></div>
        <div class="scenes">{"".join(scenes)}</div>
        <p role="status" id="body"></p>
      </section>
    </div>
    <section class="notes"><h2>{text(s["noteTitle"])}</h2><div class="sources">{"".join(refs)}</div></section>
  </main>
  <footer><span>{text(s["footer"])}</span>{extra}</footer>
  <script type="application/json" id="descriptions">{data}</script>
  {js}
</body>
</html>
'''
    output.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("settings", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--linked", action="store_true", help="Link to the CSS and JS beside the HTML")
    args = cli.parse_args()
    conf = json.loads(args.settings.read_text(encoding="utf-8-sig"))
    build(conf, args.output, standalone=not args.linked)
