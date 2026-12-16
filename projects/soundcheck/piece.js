"use strict";

const byId = name => document.getElementById(name);
const mobile = window.matchMedia("(max-width: 880px)");
const version = document.querySelector(".switch");
const moments = document.querySelector(".moments");
const picks = Array.from(version.querySelectorAll("button"));
const cues = Array.from(moments.querySelectorAll("button"));
const status = byId("status");
const intro = status.textContent;
const clips = ["wide", "shorts"].map(id => ({
  id, movie: byId(id).querySelector("video"), button: byId(id).querySelector(".listen")
}));
const fps = 24;
// Corresponding edit points, in output frames. Both use the same source pose for "turn".
const marks = {
  turn:   [76, 65, "Одна поза в двух ракурсах. В вертикальном кадре камера ближе к голове. При повороте вся челюсть остаётся в кадре."],
  shock:  [90, 80, "В момент перегрузки я переключаюсь на робота. В обеих версиях рёв продолжается за кадром."],
  answer: [207, 186, "В короткой версии я раньше возвращаюсь к динозавру. Перед ответом он успевает посмотреть на зрителя."]
};
let chosen = "";
let lastActive = "";
let currentVersion = location.hash === "#wide" ? "wide" : "shorts";

function selectMoment(name) {
  chosen = name;
  cues.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.cue === name)));
  status.textContent = name ? marks[name][2] : intro;
}
function state(clip, covered) {
  clip.button.hidden = !covered;
  clip.movie.controls = !covered;
  if (!covered) return;
  const { button, movie } = clip;
  const secs = clip.id === "wide" ? 10 : 9;
  const isFrame = Boolean(chosen) && !movie.ended;
  const verb = movie.ended ? "Ещё раз" : isFrame ? "Досмотреть" : "Смотреть";
  const left = isFrame ? Math.ceil(secs - movie.currentTime) : secs;
  button.querySelector("span").textContent = "0:" + String(Math.max(left, 1)).padStart(2, "0");
  button.querySelector("svg").nextSibling.textContent = verb;
  const format = clip.id === "wide" ? "горизонтальную" : "вертикальную";
  button.setAttribute("aria-label", (movie.ended ? "Повторить" : verb) + " " + format + " версию со звуком");
}
function pauseAll() {
  for (const clip of clips) clip.movie.pause();
}
function error(clip) {
  state(clip, true);
  status.textContent = "Плеер не запустился. Откройте MP4 под нужным кадром.";
}
function start(clip) {
  for (const other of clips) if (other !== clip) other.movie.pause();
  const v = clip.movie;
  if (v.ended) v.currentTime = 0;
  const keyboard = clip.button.matches(":focus-visible");
  state(clip, false);
  if (keyboard) v.focus({ preventScroll: true });
  v.play().catch(e => {
    if (e.name !== "AbortError") error(clip);
  });
}
function frame(clip, number) {
  const v = clip.movie;
  if (v.readyState === 0) {
    v.preload = "auto";
    if (v.networkState === HTMLMediaElement.NETWORK_EMPTY) v.load();
  }
  v.currentTime = (number + .30) / fps;
  state(clip, true);
}
function display(id) {
  currentVersion = id;
  document.body.dataset.current = id;
  picks.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.version === id)));
}
for (const clip of clips) {
  const v = clip.movie;
  clip.button.addEventListener("click", () => start(clip));
  v.addEventListener("click", () => { if (!clip.button.hidden) start(clip); });
  v.addEventListener("play", () => {
    for (const other of clips) if (other !== clip) other.movie.pause();
    lastActive = clip.id;
    state(clip, false);
    if (chosen) selectMoment("");
  });
  v.addEventListener("ended", () => state(clip, true));
  v.addEventListener("error", () => error(clip));
  state(clip, true);
}
for (const b of cues) {
  b.addEventListener("click", () => {
    pauseAll();
    const name = b.dataset.cue;
    selectMoment(name);
    clips.forEach((c, i) => frame(c, marks[name][i]));
    if (mobile.matches && version.getBoundingClientRect().top < 0) {
      version.scrollIntoView({ block: "start" });
    }
  });
}
for (const b of picks) {
  b.addEventListener("click", () => {
    if (currentVersion === b.dataset.version) return;
    pauseAll();
    display(b.dataset.version);
  });
}
mobile.addEventListener("change", () => {
  if (mobile.matches && lastActive && clips.some(c => !c.movie.paused)) display(lastActive);
});
window.addEventListener("hashchange", () => {
  const target = location.hash.slice(1);
  if (clips.some(c => c.id === target)) {
    pauseAll();
    display(target);
  }
});
display(currentVersion);
document.body.classList.add("js");
version.hidden = false;
moments.hidden = false;
