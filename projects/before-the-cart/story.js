"use strict";

const film = document.getElementById("film");
const play = document.getElementById("play");
const statusLine = document.getElementById("status");
const chapters = document.querySelector(".chapters");
const buttons = [...chapters.querySelectorAll("button")];
const fps = 25;
const offsets = buttons.map(b => Number(b.dataset.frame) / fps);

function cover(visible) {
  film.controls = !visible;
  film.classList.toggle("cover", visible);
  play.hidden = !visible;
}
function index() {
  const pos = film.currentTime;
  const active = film.ended ? -1 : offsets.findLastIndex(time => time <= pos + .001);
  buttons.forEach((b, n) => {
    if (n === active) b.setAttribute("aria-current", "true");
    else b.removeAttribute("aria-current");
  });
}
function fallback() {
  cover(true);
  statusLine.textContent = "If the player is unavailable, open the MP4 below.";
}
function watch(seconds) {
  const keyboard = play.matches(":focus-visible");
  statusLine.textContent = "";
  cover(false);
  if (keyboard) film.focus({preventScroll: true});
  if (film.ended || typeof seconds === "number") film.currentTime = seconds || 0;
  film.play().catch(e => { if (e.name !== "AbortError") fallback(); });
}
play.addEventListener("click", () => watch(0));
film.addEventListener("click", () => { if (!play.hidden) watch(0); });
film.addEventListener("play", () => { cover(false); index(); });
film.addEventListener("ended", () => {
  document.getElementById("verb").textContent = "Watch again";
  play.setAttribute("aria-label", "Watch Before the cart again");
  cover(true);
  index();
});
film.addEventListener("error", fallback);
film.addEventListener("timeupdate", index);
film.addEventListener("seeked", index);
buttons.forEach((button, n) => button.addEventListener("click", () => {
  watch(offsets[n]);
  if (film.getBoundingClientRect().top < 0) film.scrollIntoView({block: "nearest"});
}));
chapters.hidden = false;
cover(true);
