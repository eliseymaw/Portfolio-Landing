"use strict";

const film = document.getElementById("film");
const play = document.getElementById("play");
const statusLine = document.getElementById("status");
const chapters = document.querySelector(".chapters");
const buttons = [...chapters.querySelectorAll("button")];
const formats = document.getElementById("format");
const versions = [...formats.querySelectorAll("button")];
const spread = document.querySelector(".spread");
const direct = document.getElementById("direct");
const verb = document.getElementById("verb");
const fps = 25;
const offsets = buttons.map(b => Number(b.dataset.frame) / fps);

function cover(visible) {
  film.controls = !visible;
  film.classList.toggle("cover", visible);
  play.hidden = !visible;
}
function index() {
  const pos = film.currentTime;
  const active = film.ended || !play.hidden ? -1 : offsets.findLastIndex(time => time <= pos + .001);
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
  verb.textContent = "Watch again";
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
function switchFormat(tall) {
  if (spread.classList.contains("portrait") === tall) return;
  const showingCover = !play.hidden;
  const position = showingCover ? 0 : film.currentTime;
  const playing = !film.paused && !film.ended;
  const speed = film.playbackRate;
  const src = tall ? "Before-the-cart-Shorts.mp4" : "Before-the-cart.mp4";
  const version = tall ? "shorts" : "wide";
  statusLine.textContent = "";
  spread.classList.toggle("portrait", tall);
  for (const button of versions) button.setAttribute("aria-pressed", String(button.dataset.version === version));
  direct.setAttribute("href", src);
  verb.textContent = "Play film";
  play.setAttribute("aria-label", "Play Before the cart with sound");
  film.poster = tall ? "vertical.jpg" : "opening.jpg";
  film.width = tall ? 1080 : 1600;
  film.height = tall ? 1920 : 900;
  film.preload = showingCover ? "none" : "auto";
  film.src = src;
  film.load();
  film.playbackRate = speed;
  if (!showingCover) film.currentTime = position;
  if (playing) watch(position);
  else cover(showingCover);
  index();
}

versions.forEach(button => button.addEventListener("click", () => {
  const tall = button.dataset.version === "shorts";
  const url = new URL(location.href);
  url.hash = tall ? "shorts" : "";
  history.replaceState(null, "", url);
  switchFormat(tall);
}));
window.addEventListener("hashchange", () => switchFormat(location.hash === "#shorts"));
chapters.hidden = formats.hidden = false;
cover(true);
switchFormat(location.hash === "#shorts");
