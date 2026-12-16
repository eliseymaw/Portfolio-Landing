"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const T = require("./timing.js");
const rows = [T.row(0, 25, "Над водой\nи под ней"), T.row(40, 50, "Черепаха!")];

test("all timestamps round-trip at 25 fps across the first hour", () => {
  for (let frame = 0; frame <= 90001; frame++) {
    assert.equal(T.time(T.stamp(frame)), frame);
    assert.equal(T.frames(T.numberOfSeconds(frame)), frame);
  }
  assert.equal(T.display(288), "00:11.52");
  assert.equal(T.display(90001), "01:00:00.04");
  assert.equal(T.time("00:00:01.019"), 25);
  assert.equal(T.time("00:00:01,020"), 26);
  assert.throws(() => T.time("00:62:00,000"), /время/);
});
test("SRT can contain a BOM, Windows line endings and no numbering", () => {
  const s = "\ufeff" + T.asSrt(rows);
  assert.deepEqual(T.fromSrt(s, 50), rows);
  assert.deepEqual(T.fromSrt(s.slice(1).replace(/^\d+\r\n/gm, ""), 50), rows);
  assert.deepEqual(T.fromSrt(s.replace(/\r/g, ""), 50), rows);
  assert.throws(() => T.fromSrt("00:00:00,000\nБез конца", 99), /интервал/);
});
test("a project round-trip preserves appearance and excludes arbitrary metadata", () => {
  const notes = [{ ...rows[0], style: "hero", y: 76 }, { ...rows[1], style: "note", y: 29 }];
  const raw = T.asProject(notes.map(r => ({ ...r, filename: "film.mp4" })));
  assert(!raw.includes("film.mp4"));
  assert.deepEqual(T.fromProject(raw, 50), notes);
  assert.throws(() => T.fromProject('{"fps":30}', 50), /25 кадров/);
  assert.throws(() => T.fromProject("{", 50), /JSON/);
});
test("only one or two non-empty lines and supported appearances", () => {
  for (const text of ["", "  ", "\n\n", "a\nb\nc", "a --> b", "a\rb", 12]) {
    assert.throws(() => T.validate([T.row(0, 1, text)], 1), /строки/);
  }
  for (const patch of [{ style: "invalid" }, { y: 9 }, { y: 84.4 }, { y: 95 }]) {
    assert.throws(() => T.validate([{ ...rows[0], ...patch }], 100), /стиль/);
  }
  assert.equal(T.validate([T.row(0, 1, "  Готово!  ")], 1)[0].text, "Готово!");
});
test("overlap, order, zero length and video bounds", () => {
  for (const patch of [{ a: -1 }, { b: 0 }, { b: 63.5 }, { a: 12, b: 11 }]) {
    assert.throws(() => T.validate([{ ...rows[0], ...patch }], 100), /кадр/);
  }
  assert.throws(() => T.validate(rows, 49), /за конец/);
  assert.throws(() => T.validate([rows[1], rows[0]], 50), /пересекается/);
  assert.throws(() => T.validate([rows[0], { ...rows[1], a: 24 }], 50), /пересекается/);
  assert.throws(() => T.validate([], 50), /нет титров/);
  assert.throws(() => T.validate(rows, 0), /длительности/);
});
test("the end frame belongs to the next cue or to a gap", () => {
  assert.deepEqual([-1,0,24,25,39,40,49,50].map(i => T.at(rows, i)), [-1,0,0,-1,-1,1,1,-1]);
  assert.equal(T.at(T.split(rows, 0, 1), 1), 1);
});
test("split does not lose either line or rewrite the original", () => {
  const cuts = T.split(rows, 0, 12);
  assert.equal(cuts[0].text, "Над водой");
  assert.equal(cuts[1].text, "и под ней");
  assert.deepEqual(T.merge(cuts, 0), rows);
  assert.deepEqual(T.merge(T.split(rows, 1, 49), 1), rows);
  assert.equal(rows[0].b, 25);
  assert.throws(() => T.split(rows, 0, 0));
  assert.throws(() => T.split(rows, 0, 25));
  assert.throws(() => T.merge(rows, 1));
});
test("cue bounds respect neighbours and the video end", () => {
  const n = T.changeBounds(rows, 1, 25, 30, 50);
  assert.equal(n[1].a, 25);
  assert.equal(n[1].b, 30);
  assert.equal(rows[1].a, 40);
  assert.throws(() => T.changeBounds(rows, 1, 24, 50, 50));
  assert.throws(() => T.changeBounds(rows, 1, 40, 51, 50));
  assert.throws(() => T.changeBounds(rows, 0, 0, 41, 50));
  assert.throws(() => T.changeBounds(rows, 0, 1, 1, 50));
});
test("a new cue fills only the chosen gap", () => {
  assert.deepEqual(T.fillGap(rows, 37, 50)[1], T.row(25, 40, "Новая фраза"));
  assert.equal(T.fillGap(rows, 50, 60)[2].b, 60);
  assert.equal(T.fillGap(rows.slice(1), 1, 50)[0].a, 0);
  assert.throws(() => T.fillGap(rows, 24, 50));
  assert.throws(() => T.fillGap(rows, 50, 50));
});
test("the FFmpeg list includes pauses and a final transparent marker", () => {
  assert.equal(T.montage(rows, 60), [
    "ffconcat version 1.0", "file 'art/title-001.png'", "duration 1.00",
    "file 'art/blank.png'", "duration 0.60", "file 'art/title-002.png'", "duration 0.40",
    "file 'art/blank.png'", "duration 0.40", "file 'art/blank.png'", ""
  ].join("\n"));
  assert.equal(T.montage(rows.slice(1), 50).split("\n")[2], "duration 1.60");
  assert.equal(T.file(999), "title-1000.png");
});
test("ZIP records a UTF-8 name and correct CRC in both directories", async () => {
  const name = "тест.srt", bytes = new TextEncoder().encode("123456789");
  assert.equal(T.crc(bytes), 0xcbf43926);
  const zip = new DataView(await T.zip([[name, bytes]]).arrayBuffer());
  const end = zip.byteLength - 22;
  const offset = zip.getUint32(end + 16, true);
  assert.equal(zip.getUint32(0, true), 0x04034b50);
  assert.equal(zip.getUint16(6, true), 2048);
  assert.equal(zip.getUint32(14, true), 0xcbf43926);
  assert.equal(zip.getUint32(offset, true), 0x02014b50);
  assert.equal(zip.getUint32(offset + 16, true), 0xcbf43926);
  assert.equal(zip.getUint32(end, true), 0x06054b50);
  assert.equal(zip.getUint16(end + 10, true), 1);
});
