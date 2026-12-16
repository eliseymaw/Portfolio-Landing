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
