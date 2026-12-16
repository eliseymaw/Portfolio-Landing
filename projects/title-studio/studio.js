"use strict";

const T = window.Timing;
const $ = id => document.getElementById(id);
const video = $("film");
const layer = $("layer");
const ctx = layer.getContext("2d");
const selector = $("cue");
const field = $("copy");
const timeline = $("progress");
const modes = [...document.querySelectorAll("[data-mode]")];
const demo = [
  T.row(0, 48, "Мальдивы\nнад водой и под ней", "hero", 68),
  T.row(48, 96, "С берега её\nне видно.", "line", 68),
  T.row(96, 120, "Черепаха!", "note", 72),
  T.row(120, 168, "Заметите её\nещё раз?", "line", 72),
  T.row(222, 252, "Вот она!", "note", 73),
  T.row(252, 288, "Ещё круг?", "hero", 68),
];
let rows = T.validate(demo, 288);
let duration = 288, current = 0, selected = 0, visible = -1;
let revision = 0;
let dirty = false, mediaUrl = null, lastEdit = "", raf = 0, busy = false, ready = false;
const historyStack = [];

function tell(message, bad = false) {
  $("hint").textContent = message;
  $("hint").classList.toggle("bad", bad);
}
function option(i) {
  return T.display(rows[i].a) + "   " + rows[i].text.replace(/\s+/g, " ").trim().slice(0, 58);
}
function snapshot(kind = "") {
  if (!kind || lastEdit !== kind) {
    historyStack.push({ rows: rows.map(r => ({ ...r })), selected, current, dirty });
    if (historyStack.length > 50) historyStack.shift();
  }
  revision++;
  dirty = true;
  lastEdit = kind;
  $("undo").disabled = false;
}
function clearHistory() {
  revision++;
  historyStack.length = 0;
  lastEdit = "";
  dirty = false;
}
function drawPhrase(g, r) {
  g.clearRect(0, 0, 1080, 1920);
  if (!r || !T.validText(r.text)) return 0;
  const lines = r.text.trim().split("\n").map(x => x.trim());
  const center = 1920 * r.y / 100;
  let smallest = 1;
  for (const [j, s] of lines.entries()) {
    const lead = r.style === "hero" && j === 0;
    const sub = r.style === "hero" && j === 1;
    const note = r.style === "note";
    const text = lead ? s.toLocaleUpperCase("ru") : s;
    const y = lines.length === 1 ? center : center + (j ? 1 : -1) * (r.style === "hero" ? 51 : note ? 49 : 44);
    const font = lead ? "650 128px Oswald" : sub ? "550 55px Onest" : note ? "720 83px Onest" : "630 71px Onest";
    g.save();
    g.font = font + ", Arial, sans-serif";
    g.textAlign = "center";
    g.textBaseline = "alphabetic";
    const scale = Math.min(1, 847 / Math.max(g.measureText(text).width, 1));
    smallest = Math.min(smallest, scale);
    const m = g.measureText("Н");
    g.translate(540, Math.round(y + m.actualBoundingBoxAscent / 2));
    g.scale(scale, 1);
    g.shadowColor = "#052839cc";
    g.shadowBlur = lead ? 19 : 13;
    g.shadowOffsetY = lead ? 6 : 4;
    g.lineJoin = "round";
    g.lineWidth = lead ? 3 : 2;
    g.strokeStyle = "#03212c78";
    g.strokeText(text, 0, 0);
    g.fillStyle = (lead || note) ? "#ffedaa" : "#fff";
    g.fillText(text, 0, 0);
    g.shadowBlur = 5;
    g.shadowOffsetY = 2;
    g.fillText(text, 0, 0);
    g.restore();
  }
  return smallest;
}
function active(index) {
  document.querySelectorAll("#strips span.active").forEach(s => s.classList.remove("active"));
  if (index >= 0) $("strips").children[index].classList.add("active");
}
function editView() {
  const cue = rows[selected];
  const index = T.at(rows, current);
  visible = index;
  const ratio = drawPhrase(ctx, rows[index]);
  selector.options[selected].text = option(selected);
  selector.value = String(selected);
  $("counter").textContent = "Фраза " + (selected + 1) + " из " + rows.length;
  $("limits").textContent = T.display(cue.a) + " – " + T.display(cue.b);
  $("percent").textContent = cue.y + " %";
  $("prev").disabled = selected === 0;
  $("next").disabled = selected === rows.length - 1;
  $("undo").disabled = !historyStack.length;
  $("merge").disabled = selected === rows.length - 1 || !T.validText(cue.text) || !T.validText(rows[selected + 1].text);
  $("splitTitle").textContent = index < 0 ? "Заполнить паузу" : "Разделить здесь";
  $("split").title = index < 0 ? "Добавить фразу в паузу" : "Разделить по текущему кадру";
  $("split").disabled = index >= 0 && current <= cue.a;
  modes.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode === cue.style)));
  const invalid = rows.findIndex(r => !T.validText(r.text));
  $("srt").disabled = invalid !== -1;
  $("bundle").disabled = !ready || invalid !== -1 || busy;
  $("png").disabled = !ready || !T.validText(cue.text);
  active(index);
  if (busy) return;
  if (invalid >= 0) tell("Фраза " + (invalid + 1) + " требует одну или две непустые строки.", true);
  else if (index === -1) tell("Здесь пауза. Можно добавить титр или оставить кадр без текста.");
  else if (ratio < .67) tell("Строка сильно сжата. Добавьте перенос или сократите текст.", true);
  else if (cue.y > 78) tell("Описание ролика может закрыть нижнюю строку.", true);
  else tell("Прозрачный PNG · 1080 × 1920");
}
function select(index) {
  selected = index;
  lastEdit = "";
  field.value = rows[index].text;
  $("height").value = rows[index].y;
}
function position(frame, refresh = false) {
  current = Math.max(0, Math.min(duration - 1, frame));
  timeline.value = current;
  timeline.setAttribute("aria-valuetext", T.display(current));
  $("current").textContent = T.display(current) + " / " + T.display(duration);
  const index = T.at(rows, current);
  if (index >= 0 && index !== selected) select(index);
  if (index !== visible || refresh) editView();
  else $("split").disabled = index >= 0 && current === rows[index].a;
}
function seek(frame) {
  video.pause();
  position(frame, true);
  if (video.readyState >= 1) video.currentTime = current / T.fps + .001;
}
function focusCue(index) {
  if (!rows[index]) return;
  select(index);
  const c = rows[index];
  seek(Math.floor((c.a + c.b - 1) / 2));
}
function redraw(index = 0, frame = rows[index].a) {
  selector.replaceChildren();
  $("strips").replaceChildren();
  timeline.max = duration - 1;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i], segment = document.createElement("span");
    segment.style.left = (r.a * 100 / duration) + "%";
    segment.style.width = ((r.b - r.a) * 100 / duration) + "%";
    $("strips").append(segment);
    selector.add(new Option(option(i), String(i)));
  }
  select(index);
  seek(frame);
}
function ensureVisible() {
  video.pause();
  if (visible !== selected) seek(rows[selected].a);
}
function modify(key, value) {
  ensureVisible();
  snapshot(selected + ":" + key);
  rows[selected][key] = value;
  editView();
}

selector.onchange = () => focusCue(Number(selector.value));
$("prev").onclick = () => focusCue(selected - 1);
$("next").onclick = () => focusCue(selected + 1);
field.onfocus = ensureVisible;
field.oninput = () => modify("text", field.value);
field.onblur = () => { lastEdit = ""; };
$("height").oninput = () => modify("y", Number($("height").value));
$("height").onchange = () => { lastEdit = ""; };
$("guides").onchange = () => { $("grid").hidden = !$("guides").checked; };
modes.forEach(button => { button.onclick = () => modify("style", button.dataset.mode); });
$("undo").onclick = () => {
  video.pause();
  const previous = historyStack.pop();
  if (!previous) return;
  revision++;
  rows = previous.rows;
  dirty = previous.dirty;
  redraw(previous.selected, previous.current);
};
$("limits").onclick = () => {
  video.pause();
  const r = rows[selected];
  $("begin").value = T.numberOfSeconds(r.a).toFixed(2);
  $("end").value = T.numberOfSeconds(r.b).toFixed(2);
  $("timingError").textContent = "";
  $("remove").disabled = rows.length <= 1;
  $("timing").showModal();
};
$("cancelTime").onclick = () => $("timing").close();
$("bounds").onsubmit = e => {
  e.preventDefault();
  const a = T.frames($("begin").valueAsNumber);
  const b = T.frames($("end").valueAsNumber);
  try {
    const next = T.changeBounds(rows, selected, a, b, duration);
    if (a !== rows[selected].a || b !== rows[selected].b) snapshot();
    rows = next;
    $("timing").close();
    redraw(selected, a);
  } catch (error) { $("timingError").textContent = error.message; }
};
$("remove").onclick = () => {
  if (rows.length === 1) return;
  snapshot();
  const frame = rows[selected].a;
  rows.splice(selected, 1);
  $("timing").close();
  redraw(Math.min(selected, rows.length - 1), frame);
};
$("split").onclick = () => {
  video.pause();
  if (!T.validText(rows[selected].text)) return tell("Сначала поправьте текст.", true);
  try {
    const next = visible < 0 ? T.fillGap(rows, current, duration) : T.split(rows, selected, current);
    snapshot();
    rows = next;
    redraw(T.at(next, current), current);
    field.focus();
    field.select();
  } catch (e) { tell(e.message, true); }
};
$("merge").onclick = () => {
  video.pause();
  try {
    const next = T.merge(rows, selected);
    snapshot();
    rows = next;
    redraw(selected, rows[selected].a);
  } catch (e) { tell(e.message, true); }
};
function playback() {
  if (video.paused) return;
  position(Math.floor(video.currentTime * T.fps + .001));
  raf = requestAnimationFrame(playback);
}
function toggle() {
  if (!video.paused) return video.pause();
  if (video.ended || current === duration - 1) seek(0);
  video.play().catch(() => tell("Браузер не смог открыть ролик. Попробуйте MP4 с H.264.", true));
}
function showState(playing) {
  cancelAnimationFrame(raf);
  const title = playing ? "Пауза" : "Смотреть видео";
  $("playPath").setAttribute("d", playing ? "M5 4h5v16H5zM14 4h5v16h-5z" : "M6 3l15 9-15 9Z");
  $("play").setAttribute("aria-label", title);
  $("surface").setAttribute("aria-label", title + " в кадре");
  if (playing) playback();
}
video.onplay = () => showState(true);
video.onpause = () => showState(false);
video.onended = () => position(duration - 1);
video.onerror = () => tell("Видео не открылось. Выберите локальный MP4 с H.264.", true);
$("play").onclick = toggle;
$("surface").onclick = toggle;
$("sound").onclick = () => {
  video.muted = !video.muted;
  $("waves").setAttribute("d", video.muted ? "M16 9l6 6M22 9l-6 6" : "M16 8q5 4 0 8M19 5q8 7 0 14");
  $("sound").setAttribute("aria-label", video.muted ? "Включить звук" : "Выключить звук");
};
timeline.oninput = () => seek(Number(timeline.value));
document.addEventListener("keydown", e => {
  if (e.code === "Space" && !e.repeat && e.target === document.body && !$("replace").open) {
    e.preventDefault();
    toggle();
  }
});


function askReplace() {
  video.pause();
  if (!dirty) return true;
  const dialog = $("replace");
  dialog.returnValue = "";
  return new Promise(resolve => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "accept"), { once: true });
    dialog.showModal();
  });
}
function inspectVideo(url) {
  return new Promise((resolve, reject) => {
    const probe = document.createElement("video");
    const stop = setTimeout(fail, 15000);
    function done() {
      clearTimeout(stop);
      probe.onloadedmetadata = probe.onerror = null;
      probe.removeAttribute("src");
      probe.load();
    }
    function fail() {
      done();
      reject(new Error("Браузер не открыл видео. Попробуйте MP4 с H.264."));
    }
    probe.onloadedmetadata = () => {
      const n = T.frames(probe.duration);
      if (!Number.isSafeInteger(n) || n < 1 || !probe.videoWidth || !probe.videoHeight) return fail();
      const ratio = probe.videoWidth / probe.videoHeight;
      done();
      resolve({ n, ratio });
    };
    probe.onerror = fail;
    probe.preload = "metadata";
    probe.src = url;
  });
}
function resetFilm(url, n, ratio) {
  const old = mediaUrl;
  video.pause();
  mediaUrl = url;
  duration = n;
  rows = url ? [T.row(0, duration, "Новая фраза")] : T.validate(demo, duration);
  video.src = url || "demo.mp4";
  if (old) URL.revokeObjectURL(old);
  clearHistory();
  $("info").textContent = url ? "Ваше видео · сетка 25 кадров в секунду" +
    (Math.abs(ratio - 9 / 16) > .005 ? " · вписано в кадр 9∶16" : "") :
    "Мальдивы · 25 кадров в секунду";
  redraw();
}
let opening = false;
function onFile(button, input, task) {
  $(button).onclick = () => {
    video.pause();
    $(input).click();
  };
  $(input).onchange = async () => {
    const chosen = $(input).files[0];
    $(input).value = "";
    if (!chosen || opening) return;
    opening = true;
    $("fresh").disabled = $("openSource").disabled = $("openCaptions").disabled = true;
    try { await task(chosen); }
    catch (e) { tell(e.message, true); }
    finally {
      opening = false;
      $("fresh").disabled = $("openSource").disabled = $("openCaptions").disabled = false;
    }
  };
}
onFile("openSource", "source", async f => {
  const url = URL.createObjectURL(f);
  try {
    const { n, ratio } = await inspectVideo(url);
    if (await askReplace()) resetFilm(url, n, ratio);
  } finally {
    if (mediaUrl !== url) URL.revokeObjectURL(url);
  }
});
onFile("openCaptions", "subtitle", async f => {
  if (!/\.(srt|json)$/i.test(f.name)) throw new Error("Выберите субтитры SRT или проект JSON.");
  const text = await f.text();
  const next = /\.json$/i.test(f.name) ? T.fromProject(text, duration) : T.fromSrt(text, duration);
  if (!await askReplace()) return;
  rows = next;
  clearHistory();
  redraw();
});
$("fresh").onclick = async () => {
  if (await askReplace()) resetFilm(null, 288, 9 / 16);
};
video.onloadedmetadata = () => {
  if (current) video.currentTime = current / T.fps + .001;
};

function download(name, blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
function getPng(cue) {
  const c = document.createElement("canvas");
  c.width = 1080;
  c.height = 1920;
  drawPhrase(c.getContext("2d"), cue);
  return new Promise((resolve, reject) => {
    c.toBlob(blob => {
      c.width = c.height = 1;
      if (blob) resolve(blob);
      else reject(new Error("Браузер не создал PNG."));
    }, "image/png");
  });
}
$("png").onclick = async () => {
  const i = selected;
  try { download(T.file(i), await getPng(rows[i])); }
  catch (e) { tell(e.message, true); }
};
$("srt").onclick = () => {
  try {
    const valid = T.validate(rows, duration);
    download("titles.srt", new Blob(["\ufeff", T.asSrt(valid)], { type: "application/x-subrip;charset=utf-8" }));
  } catch (e) { tell(e.message, true); }
};
$("bundle").onclick = async () => {
  if (busy) return;
  video.pause();
  const version = revision;
  busy = true;
  $("bundle").disabled = true;
  try {
    const data = T.validate(rows, duration);
    const files = [
      ["edit.json", T.asProject(data)],
      ["titles.srt", "\ufeff" + T.asSrt(data)],
      ["overlay.ffconcat", T.montage(data, duration)],
      ["art/blank.png", new Uint8Array(await (await getPng(null)).arrayBuffer())],
    ];
    for (const [i, cue] of data.entries()) {
      tell("Сохраняю фразу " + (i + 1) + " из " + data.length + "…");
      const blob = await getPng(cue);
      files.push(["art/" + T.file(i), new Uint8Array(await blob.arrayBuffer())]);
    }
    download("titles.zip", T.zip(files));
    if (revision === version) {
      dirty = false;
      lastEdit = "";
      tell("ZIP готов. Для продолжения сохраните edit.json из архива.");
    } else tell("ZIP содержит титры на момент начала экспорта. Есть новые изменения.");
  } catch (e) { tell(e.message, true); }
  finally {
    busy = false;
    $("bundle").disabled = !ready || rows.some(r => !T.validText(r.text));
  }
};
redraw();
Promise.all([document.fonts.load("650 128px Oswald", "Мальдивы"),
  document.fonts.load("630 71px Onest", "Над водой")]).then(sets => {
    if (sets.some(fonts => !fonts.length)) throw new Error();
    ready = true;
    editView();
  }).catch(() => tell("Шрифты не загрузились. Сохраните SRT и обновите страницу.", true));
