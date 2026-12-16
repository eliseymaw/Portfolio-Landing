"use strict";

(() => {
  const $ = id => document.getElementById(id);
  const all = selector => [...document.querySelectorAll(selector)];
  const fps = Number(document.body.dataset.fps);
  const videos = all("video");
  const sound = all(".listen");
  const clocks = all(".clock");
  const chapters = all("[data-scene]");
  const captions = JSON.parse($("descriptions").textContent);
  const play = $("run"), line = $("line"), repeat = $("repeat");
  const pad = x => String(x).padStart(2, "0");
  const button = (el, yes) => el.setAttribute("aria-pressed", String(yes));
  const names = ["А", "Б"];
  const canPlay = "play" in videos[0];
  if (!canPlay) return;

  let starts, end, mark, position = 0, selected = 1, animate, version = 0;
  let running = false, first = true, loop = false, lastSync = 0;
  const stamp = frame => {
    const n = Math.round(frame * 100 / fps);
    return Math.floor(n / 6000) + ":" + pad(Math.floor(n / 100) % 60) + "," + pad(n % 100);
  };
  const timeFor = (i, n) => (starts[i] + n + 0.02) / fps;
  const clamp = n => Math.max(0, Math.min(end - 1, Math.round(n)));

  function setSound(i) {
    selected = i;
    for (const film of videos) film.muted = true;
    if (i !== -1) videos[i].muted = false;
    sound.forEach((b, n) => button(b, n === selected));
    $("audio").textContent = i === -1 ? "Без звука" : "Звук · " + names[i];
  }
  function draw() {
    line.value = position;
    line.style.setProperty("--progress", (100 * position / (end - 1)) + "%");
    line.setAttribute("aria-valuetext", (position + 1) + " из " + end);
    $("elapsed").textContent = (position + 1) + " / " + end + " кадр.";
    $("prev").disabled = position === 0;
    $("next").disabled = position === end - 1;
    clocks.forEach((clock, i) => { clock.textContent = stamp(starts[i] + position); });
  }
  function seek(n) {
    first = false;
    position = clamp(n);
    videos.forEach((v, i) => {
      v.preload = "auto";
      v.currentTime = timeFor(i, position);
    });
    draw();
  }
  function pause() {
    ++version;
    cancelAnimationFrame(animate);
    running = false;
    videos.forEach(v => v.pause());
    play.textContent = position === end - 1 ? "Сначала" : "Смотреть";
  }
  function failed() {
    pause();
    $("error").textContent = "Плеер не открыл видео. Проверьте, что оба файла лежат рядом со страницей в своих папках. Можно открыть каждый ролик отдельно.";
  }
  function tick(now) {
    if (!running) return;
    const k = selected < 0 ? 1 : selected;
    const master = videos[k], other = videos[1 - k];
    const raw = master.currentTime * fps - starts[k];
    if (master.ended || raw >= end - 0.05) {
      pause();
      seek(loop ? 0 : end - 1);
      if (loop) start();
      else play.textContent = "Сначала";
      return;
    }
    const n = clamp(Math.floor(raw + 0.003));
    if (position !== n) {
      position = n;
      draw();
    }
    if (now - lastSync > 180 && !master.seeking && !other.seeking && master.readyState > 1 && other.readyState > 1) {
      const expected = (starts[1 - k] + raw) / fps;
      if (expected >= 0 && Math.abs(other.currentTime - expected) > 2.2 / fps) other.currentTime = expected;
      lastSync = now;
    }
    animate = requestAnimationFrame(tick);
  }
  async function start() {
    if (running) return;
    if (position === end - 1 || first) seek(0);
    const id = ++version;
    running = true;
    $("error").textContent = "";
    play.textContent = "Пауза";
    try {
      await Promise.all(videos.map(v => v.play()));
      if (id === version) animate = requestAnimationFrame(tick);
    } catch (e) {
      if (id !== version) return;
      if (e.name === "NotAllowedError" && selected !== -1) {
        pause();
        setSound(-1);
        await start();
      } else failed();
    }
  }
  function stopOn(n) {
    pause();
    seek(n);
    play.textContent = position === end - 1 ? "Сначала" : "Смотреть";
  }
  function toggle() {
    if (running) stopOn(position);
    else start();
  }
  function select(index, playNow) {
    pause();
    const d = chapters[index].dataset;
    mark = +d.pre;
    starts = [+d.a - mark, +d.b - mark];
    end = mark + +d.post;
    line.max = end - 1;
    document.querySelector(".bar").style.setProperty("--mark", (100 * mark / (end - 1)) + "%");
    $("cue").textContent = mark === 0 ? "К началу" : "К моменту";
    $("body").textContent = captions[index];
    $("count").textContent = pad(index + 1) + " / " + pad(chapters.length);
    chapters.forEach((b, i) => button(b, i === index));
    position = 0;
    if (playNow) {
      seek(0);
      start();
      const bounds = document.querySelector(".viewer").getBoundingClientRect();
      if (bounds.top < 0 || bounds.bottom > innerHeight) {
        document.querySelector(".viewer").scrollIntoView({block: "nearest"});
      }
    } else draw();
  }

  chapters.forEach((el, i) => el.addEventListener("click", () => select(i, true)));
  videos.forEach(v => {
    v.addEventListener("click", toggle);
    v.addEventListener("error", failed);
  });
  sound.forEach((b, i) => b.addEventListener("click", () => setSound(i === selected ? -1 : i)));
  play.addEventListener("click", toggle);
  $("prev").addEventListener("click", () => stopOn(position - 1));
  $("next").addEventListener("click", () => stopOn(position + 1));
  $("cue").addEventListener("click", () => stopOn(mark));
  line.addEventListener("input", () => stopOn(Number(line.value)));
  repeat.addEventListener("click", () => {
    loop = !loop;
    button(repeat, loop);
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && running) stopOn(position);
  });
  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
    if (event.target === line || event.target.closest("a")) return;
    if (event.code === "Space" && !event.target.closest("button")) {
      event.preventDefault();
      toggle();
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      stopOn(position + (event.key === "ArrowRight" ? 1 : -1));
    }
  });
  $("transport").hidden = false;
  document.querySelector(".guide").hidden = false;
  setSound(1);
  select(0, false);
})();
