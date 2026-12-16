/* Original Shell 07 art direction. Flame, Jet and Cobalt were rendered with Blender. */
const { createCanvas, loadImage, GlobalFonts, Path2D } = require("@napi-rs/canvas");
const fs = require("node:fs"),
  path = require("node:path");
const { join } = path;
const { spawn } = require("node:child_process"),
  { once } = require("node:events");
const here = __dirname,
  build = join(here, "build");
const theme = {
  paper: "#efefe6",
  black: "#121414",
  red: "#ff501b",
  steel: "#cfd1ce",
  blue: "#2555d7",
  yellow: "#d9ff44",
};
const { paper, black, red, blue, steel, yellow } = theme;
const names = ["Flame", "Cobalt", "Jet"];
const colors = [red, blue, black];
const W = 1080,
  H = 1920,
  FPS = 30;
const canvas = createCanvas(W, H),
  c = canvas.getContext("2d");
const assets = {};
const cap = (t) => Math.max(0, Math.min(1, t));
const ease = (t) => 1 - (1 - cap(t)) ** 3;
const s = (t) => cap(t) ** 2 * (3 - 2 * cap(t));
const mix = (a, b, t) => a + (b - a) * t;
const rad = (a) => (a * Math.PI) / 180;
const on = (a, b, t) => mix(a, b, ease(t));
const pad = (n, w = 2) => String(n).padStart(w, "0");
const textStyle = [
  ["impact.ttf", "Head"],
  ["arialbd.ttf", "Mark"],
  ["consolab.ttf", "Tech"],
];
for (const [file, face] of textStyle) {
  const dir = process.env.TYPE_DIR || "C:/Windows/Fonts";
  if (!GlobalFonts.registerFromPath(join(dir, file), face)) throw Error("Provide " + file + " in TYPE_DIR");
}
function rect(x, y, w, h, ink) {
  c.fillStyle = ink;
  c.fillRect(x, y, w, h);
}
function clip(x, y, w, h, draw) {
  c.save();
  c.beginPath();
  c.rect(x, y, w, h);
  c.clip();
  draw();
  c.restore();
}
function tag(t, x, y, size, ink = black, align = "left", face = "Tech") {
  c.save();
  c.fillStyle = ink;
  c.font = size + "px " + face;
  c.textAlign = align;
  c.textBaseline = "middle";
  c.fillText(t, x, y);
  c.restore();
}
function head(t, x, y, w, h, ink, outline = 0) {
  c.save();
  c.font = "260px Head";
  c.textAlign = "left";
  c.textBaseline = "alphabetic";
  const b = c.measureText(t);
  const sx = w / (b.actualBoundingBoxLeft + b.actualBoundingBoxRight),
    sy = h / (b.actualBoundingBoxAscent + b.actualBoundingBoxDescent);
  c.translate(x, y);
  c.scale(sx, sy);
  if (outline) {
    c.strokeStyle = ink;
    c.lineWidth = outline / sx;
    c.strokeText(t, b.actualBoundingBoxLeft, b.actualBoundingBoxAscent);
  } else {
    c.fillStyle = ink;
    c.fillText(t, b.actualBoundingBoxLeft, b.actualBoundingBoxAscent);
  }
  c.restore();
}
function seg(x, y, X, Y, ink, w = 3) {
  c.beginPath();
  c.moveTo(x, y);
  c.lineTo(X, Y);
  c.strokeStyle = ink;
  c.lineWidth = w;
  c.stroke();
}
const logo1 = new Path2D("M1 26 15 1h8L9 26Zm12 0L27 1l14 25h-9l-5-10-6 10Z");
function logo(x, y, w = 98, ink = black, dot = red) {
  c.save();
  c.translate(x, y);
  c.scale(w / 42, w / 42);
  c.fillStyle = ink;
  c.fill(logo1);
  rect(35, 0, 6, 6, dot);
  c.restore();
}
function mast(ink = black, dot = red, right = "OUTERWEAR  /  07") {
  logo(65, 148, 69, ink, dot);
  tag("FIELD STUDIES", 157, 171, 39, ink, "left", "Mark");
  tag(right, 1014, 172, 32, ink, "right");
}
function jacket(key, x, y, w, rot = 0, a = 1) {
  const im = assets[key];
  if (!im) throw Error("Missing " + key);
  c.save();
  c.globalAlpha = a;
  c.translate(x, y);
  c.rotate(rad(rot));
  c.drawImage(im, -w / 2, -w / 2, w, w);
  c.restore();
}
function shadow(x, y, w, alpha = 0.26) {
  c.save();
  c.translate(x, y);
  c.scale(w, 0.14 * w);
  const g = c.createRadialGradient(0, 0, 0, 0, 0, 0.5);
  g.addColorStop(0, "rgba(17,19,18," + alpha + ")");
  g.addColorStop(1, "rgba(17,19,18,0)");
  rect(-0.5, -0.5, 1, 1, g);
  c.restore();
}
function chevron(x, y, sz, ink, dir = 1) {
  c.save();
  c.translate(x, y);
  c.scale((sz / 50) * dir, sz / 50);
  c.strokeStyle = ink;
  c.lineWidth = 6;
  c.beginPath();
  c.moveTo(-26, 0);
  c.lineTo(22, 0);
  c.moveTo(2, -20);
  c.lineTo(22, 0);
  c.lineTo(2, 20);
  c.stroke();
  c.restore();
}
function opener(f) {
  const t = ease(f / 12);
  rect(0, 0, W, H, paper);
  mast();
  head("SHELL", 62, 261, 956, 418, black);
  head("07", 675, 1335, 330, 325, black);
  const a = on(-430, 69, f / 8);
  for (let i = 0; i < 5; i++) {
    c.save();
    c.translate(a + 88 * i, 1480);
    c.transform(1, 0, -0.52, 1, 0, 0);
    rect(56, 0, 60, 103, i === 4 ? red : black);
    c.restore();
  }
  tag("COLOUR STUDY", a, 1637, 39, black);
  shadow(508, 1410, 625, 0.15 * t);
  jacket("Flame-front", 542, on(1000, 955, f / 15), on(1690, 1117, f / 10), on(-15, -4, f / 15));
}
function detail(f) {
  const i = f - 15;
  const bg = i < 15 ? black : blue;
  rect(0, 0, W, H, bg);
  const d = on(1990, 2230, i / 43);
  jacket("Jet-detail", 535 + 75 * s(i / 30), 1000, d, -3);
  const h = on(-540, 2070, (i - 5) / 25);
  clip(0, 0, W, Math.max(0, h), () => {
    rect(0, 0, W, H, blue);
    jacket("Cobalt-detail", 535 + 75 * s(i / 30), 1000, d, -3);
  });
  if (h > 0 && h < H) rect(0, h - 4, W, 8, yellow);
  mast(paper, yellow, "SHELL 07");
  const t = on(1240, 66, (i - 1) / 7);
  const u = on(-1325, 69, (i - 4) / 8);
  head("ZIP", t, 1040, 480, 257, yellow);
  head("SWITCH", u, 1313, 939, 308, paper);
  if (i > 22) {
    const edge = mix(2110, -235, s((i - 22) / 8));
    c.save();
    c.transform(1, -0.15, 0, 1, 0, 0);
    rect(0, edge, W, 2450, paper);
    c.restore();
  }
}
function ring(x, y, r, ink, alpha, da, db) {
  c.save();
  c.globalAlpha = alpha;
  c.strokeStyle = ink;
  c.lineWidth = 3;
  c.beginPath();
  c.ellipse(x, y, r, r * 0.18, -0.21, rad(da), rad(db));
  c.stroke();
  c.restore();
}
function orbit(f) {
  const i = f - 45,
    t = i / 44;
  rect(0, 0, W, H, paper);
  mast(black, red, "01  /  FLAME");
  head("360°", 64, on(411, 280, i / 9), 949, 397, black);
  const z = 1110 - 83 * Math.sin(t * Math.PI) ** 2;
  const y = 990 - 55 * Math.sin(t * Math.PI);
  ring(540, y + 14, 480, black, 0.66, 180, 360);
  shadow(524, 1453, 740, 0.2);
  jacket("turn" + i, 540, y, z);
  ring(540, y + 14, 480, black, 0.95, 0, 180);
  const a = rad(20 + 135 * t);
  c.save();
  c.translate(540, y + 14);
  c.rotate(-0.21);
  c.beginPath();
  c.arc(480 * Math.cos(a), 86.4 * Math.sin(a), 12, 0, Math.PI * 2);
  c.fillStyle = yellow;
  c.fill();
  c.strokeStyle = black;
  c.lineWidth = 2;
  c.stroke();
  c.restore();
  for (let j = 0; j <= 60; j++) {
    const x = 75 + j * 15.46;
    const h = j % 5 === 0 ? 66 : 34;
    rect(x, 1542 - h, 3, h, j > 60 * t ? "#a1a39e" : black);
  }
  const progress = 345 * (t * t * (3 - 2 * t)) + 33 * t;
  const x = 75 + (927.6 * Math.min(360, progress)) / 360;
  rect(x - 4, 1458, 9, 92, red);
  tag("SHELL 07", 72, 1613, 43, black, "left", "Mark");
  tag(pad(Math.min(360, Math.round(progress)), 3) + "°", 1005, 1611, 62, black, "right");
}
function colorPage(n, i) {
  const name = names[n],
    ink = n == 2 ? paper : black;
  const bg = [paper, "#c7d9ff", black][n],
    accent = [red, blue, yellow][n];
  rect(0, 0, W, H, bg);
  mast(ink, accent, "SHELL 07");
  head(name.toUpperCase(), 64, 285, 952, 399, n == 2 ? paper : accent);
  shadow(540, 1420, 824, 0.26);
  jacket(name + "-front", 540, 971, 1120 + 10 * Math.sin((i / 15) * Math.PI));
  for (let j = 0; j < 3; j++) {
    rect(65 + j * 135, 1494, 118, 97, j === 2 && n === 2 ? "#383c40" : colors[j]);
    if (j === n) rect(65 + j * 135, 1606, 118, 10, ink);
  }
  tag("0" + (n + 1) + " / 03", 1017, 1557, 56, ink, "right");
}
function switchColor(f) {
  const n = Math.floor((f - 90) / 15),
    i = f % 15;
  if (i >= 6) return colorPage(n, i);
  if (!n) orbit(89);
  else colorPage(n - 1, 15);
  const y = mix(0, H, s((i + 1) / 6));
  clip(0, 0, W, y, () => colorPage(n, i));
  rect(0, y - 3, W, 6, n === 1 ? paper : yellow);
}
function triptych(f) {
  const i = f - 135;
  const keys = ["Flame-detail", "Cobalt-side", "Jet-detail"];
  const y = [0, 630, 1260];
  rect(0, 0, W, H, paper);
  for (let k = 0; k < 3; k++) {
    const n = i - k * 3,
      move = k % 2 ? -1 : 1;
    const cy = y[k] + 315;
    clip(0, y[k], W, k === 2 ? 660 : 623, () => {
      rect(0, y[k], W, 660, [red, blue, black][k]);
      const offset = move * (on(535, 72, n / 11) - 155 * cap(n / 30));
      jacket(keys[k], 540 + offset, [cy + 150, cy + 100, cy - 125][k], [1530, 1840, 1490][k], [4, -9, 4][k]);
      const q = k === 1 ? 1008 : 72;
      tag(
        "0" + (k + 1) + "   " + names[k].toUpperCase(),
        q,
        cy + 130,
        39,
        paper,
        k === 1 ? "right" : "left",
        "Mark",
      );
      seg(q, cy + 170, q + move * 85, cy + 170, yellow, 7);
    });
  }
}
function typeHit(f) {
  const i = f - 165;
  rect(0, 0, W, H, yellow);
  mast(black, black, "SHELL 07");
  head("1 CUT", on(-795, 62, i / 6), 309, 956, 453, black);
  head("3", on(1200, 66, (i - 2) / 6), 806, 383, 449, black);
  for (let k = 0; k < 3; k++) {
    c.save();
    c.translate(on(1430, 629 + k * 145, (i - 2 - k) / 5), 828);
    c.transform(1, 0, -0.37, 1, 0, 0);
    rect(0, 0, 113, 407, colors[k]);
    c.restore();
  }
  head("COLOURS", on(-1270, 62, (i - 4) / 5), 1300, 956, 341, black);
}
function end(f) {
  const i = f - 180,
    t = i / 59;
  rect(0, 0, W, H, paper);
  mast(black, red, "COLOUR STUDY");
  const exit = s((i - 46) / 14);
  head("SHELL", 62, 261, 956, 418, black);
  head("07", mix(635, 675, exit), mix(1370, 1335, exit), mix(377, 330, exit), mix(292, 325, exit), black);
  const rr = (1 - exit) * ease(i / 14);
  const xc = on(540, 313, i / 17),
    xj = on(540, 772, i / 17);
  shadow(528, 1414, 911, 0.28 * (1 - exit));
  jacket("Jet-front", mix(xj, 540, exit), 944 - 84 * rr, 968, 9 * rr, 1 - exit);
  jacket("Cobalt-front", mix(xc, 540, exit), 948 - 38 * rr, 1005, -12 * rr, 1 - exit);
  jacket(
    "Flame-front",
    540,
    mix(1055, 1000, exit) - 32 * s(t / 0.78) * (1 - exit),
    on(1350, 910, i / 18) + 780 * exit,
    -15 * exit,
  );
  const x = on(-635, 67, (i - 4) / 11) - 514 * exit;
  logo(x, 1430, 143, black, red);
  tag("FIELD STUDIES", x + 2, 1572, 47, black, "left", "Mark");
  tag("FLAME  /  COBALT  /  JET", x + 2, 1630, 32, black);
}
function draw(f) {
  if (f < 15) opener(f);
  else if (f < 45) detail(f);
  else if (f < 90) orbit(f);
  else if (f < 135) switchColor(f);
  else if (f < 165) triptych(f);
  else if (f < 180) typeHit(f);
  else end(f);
}
async function main() {
  const a = process.argv.slice(2);
  for (const n of names)
    for (const v of ["front", "detail", "side"]) {
      const k = n + "-" + v;
      assets[k] = await loadImage(join(build, k + ".png"));
    }
  for (let j = 0; j < 45; j++)
    assets["turn" + j] = await loadImage(join(build, "turn", "angle-" + pad(j, 3) + ".png"));
  if (a[0] === "board") {
    const frames = [0, 12, 22, 32, 48, 57, 67, 86, 99, 116, 132, 147, 160, 176, 184, 199, 223, 236];
    const sheet = createCanvas(6 * 234, 3 * 416),
      ctx = sheet.getContext("2d");
    frames.forEach((f, j) => {
      draw(f);
      ctx.drawImage(canvas, (j % 6) * 234, Math.floor(j / 6) * 416, 234, 416);
    });
    fs.writeFileSync(join(here, "board.png"), sheet.toBuffer("image/png"));
    return;
  }
  const out = a[0] || join(here, "Shell-07.mp4");
  const cmd = process.env.FFMPEG || "ffmpeg";
  const p = spawn(
    cmd,
    [
      "-y",
      "-loglevel",
      "error",
      "-f",
      "rawvideo",
      "-pix_fmt",
      "rgba",
      "-s",
      W + "x" + H,
      "-r",
      "30",
      "-i",
      "-",
      "-i",
      join(here, "Switch.wav"),
      "-c:v",
      "libx264",
      "-preset",
      "medium",
      "-threads",
      "3",
      "-crf",
      "16",
      "-pix_fmt",
      "yuv420p",
      "-vf",
      "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
      "-colorspace",
      "bt709",
      "-color_primaries",
      "bt709",
      "-color_trc",
      "bt709",
      "-c:a",
      "aac",
      "-b:a",
      "192k",
      "-movflags",
      "+faststart",
      out,
    ],
    { windowsHide: true, stdio: ["pipe", "ignore", "inherit"] },
  );
  const result = once(p, "close");
  for (let f = 0; f < 240; f++) {
    draw(f);
    if (f === 207) fs.writeFileSync(join(here, "poster.png"), canvas.toBuffer("image/png"));
    if (!p.stdin.write(Buffer.from(canvas.data()))) await once(p.stdin, "drain");
  }
  p.stdin.end();
  if ((await result)[0]) throw Error("ffmpeg failed");
  console.log("Finished", out);
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
