"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const T = require("../title-studio/timing.js");
const facts = require("./source/cue.json");
const read = file => fs.readFileSync(path.join(__dirname, file), "utf8").replace(/\r\n/g, "\n");

test("FY 2026 receipt and rate annotations match the filing", () => {
  assert.equal(facts.fy, 2026);
  assert.equal(facts.fees, 5907);
  assert.equal(facts.revenue, 297247 + facts.fees);
  assert.equal(facts.renewal, 89.8);
  const movie = read("source/paper.cjs");
  const page = read("index.html");
  for (const n of [297247, facts.fees, facts.revenue]) {
    assert.ok(movie.includes(n.toLocaleString("en-US")));
  }
  for (const n of [facts.fees, facts.revenue]) assert.ok(page.includes((n / 1000).toFixed(3)));
  assert.ok(page.includes((100 * facts.fees / facts.revenue).toFixed(2) + "%"));
  assert.ok(page.includes(facts.renewal + "%"));
});

test("WebVTT, SRT and the five voice entries share the same 25 fps clock", () => {
  assert.equal(facts.fps, T.fps);
  assert.equal(facts.frames, 450);
  const captions = T.fromSrt(read("captions.srt"), facts.frames);
  const vtt = T.fromSrt(read("captions.vtt").replace(/^WEBVTT\s+/, ""), facts.frames);
  assert.deepEqual(vtt, captions);
  assert.equal(captions.length, 9);
  for (const entry of facts.voice) assert.ok(captions.some(c => c.a === entry));
  const jumps = [...read("index.html").matchAll(/data-frame="(\d+)"/g)].map(m => +m[1]);
  assert.deepEqual(jumps, [0,111,265,329]);
});

test("narration contains five verified PCM takes", () => {
  const sums = read("source/voice/SHA256SUMS").trim().split("\n");
  assert.equal(sums.length, facts.voice.length);
  for (const [i, line] of sums.entries()) {
    const name = "0" + (i + 1) + ".wav";
    const pcm = fs.readFileSync(path.join(__dirname, "source/narration", name));
    assert.equal(pcm.toString("ascii",0,4),"RIFF");
    assert.equal(pcm.readUInt32LE(24),48000);
    assert.equal(pcm.readUInt16LE(22),1);
    assert.equal(pcm.readUInt16LE(34),16);
    assert.equal(crypto.createHash("sha256").update(pcm).digest("hex"),line.split("  ")[0]);
  }
});

test("all spoken words in the portrait cut follow the caption timing and transcript", () => {
  const cues = JSON.parse(read("source/words.json"));
  const captions = T.fromSrt(read("captions.srt"), facts.frames);
  const words = cues.flatMap(cue => cue.words);
  const text = words.map(pair => pair[1]).join(" ");
  assert.equal(text, captions.map(c => c.text).join(" ").replace(/\s+/g," "));
  assert.ok(read("index.html").includes(text));
  let end = 0;
  for (const cue of cues) {
    assert.ok(cue.words[0][0] >= end);
    assert.ok(Number.isInteger(cue.end) && cue.end <= facts.frames);
    let at = cue.words[0][0] - 1;
    for (const [frame, word] of cue.words) {
      assert.ok(Number.isInteger(frame) && frame > at && frame < cue.end);
      const caption = captions.find(c => frame >= c.a && frame < c.b);
      assert.ok(caption && caption.text.split(/\s+/).includes(word), word);
      at = frame;
    }
    end = cue.end;
  }
  assert.equal(end, captions.at(-1).b);
});

test("portrait graphics use the same reported values and labels as the wide version", () => {
  const portrait = read("source/portrait.cjs");
  const page = read("index.html");
  assert.ok(portrait.includes("C.fees/C.revenue"));
  assert.ok(portrait.includes("C.renewal.toFixed(1)"));
  for (const n of [facts.fees, facts.revenue]) {
    const label = "$" + (n / 1000).toFixed(3);
    assert.ok(portrait.includes(label) && page.includes(label));
  }
  for (const file of ["Before-the-cart.mp4", "Before-the-cart-Shorts.mp4", "opening.jpg", "vertical.jpg"]) {
    assert.ok(read("story.js").includes(file));
    assert.ok(fs.statSync(path.join(__dirname, file)).size > 0);
  }
});
