/* Frame clock and interchange formats shared by the editor and its tests. */
(function (scope) {
  "use strict";
  const fps = 25;
  const pad = (n, width = 2) => String(n).padStart(width, "0");
  const frames = seconds => Math.round(seconds * fps);
  const numberOfSeconds = f => f / fps;
  const stamp = f => {
    const ms = f * 40;
    return pad(Math.floor(ms / 3600000)) + ":" + pad(Math.floor(ms / 60000) % 60) +
      ":" + pad(Math.floor(ms / 1000) % 60) + "," + pad(ms % 1000, 3);
  };
  function display(f) {
    return stamp(f).replace(/^00:/, "").replace(",", ".").slice(0, -1);
  }
  function time(s) {
    const found = /^(\d{1,3}):([0-5]\d):([0-5]\d)[.,](\d{3})$/.exec(s);
    if (!found) throw new Error("Проверьте время в SRT. Нужен формат 00:00:02,400.");
    const [, h, m, sec, ms] = found.map(Number);
    return Math.round((h * 3600000 + m * 60000 + sec * 1000 + ms) / 40);
  }
  const styles = ["hero", "line", "note"];
  function row(a, b, text, style = "line", y = 66) {
    return { a, b, text, style, y };
  }
  function validate(rows, duration) {
    if (!Number.isSafeInteger(duration) || duration <= 0) throw new Error("Нет длительности видео.");
    if (!Array.isArray(rows) || !rows.length) throw new Error("В файле нет титров.");
    let end = 0;
    return rows.map((r, i) => {
      const prefix = "Титр " + (i + 1);
      if (!r || !Number.isSafeInteger(r.a) || !Number.isSafeInteger(r.b) || r.a < 0 ||
          r.a >= r.b) throw new Error(prefix + " должен длиться хотя бы один кадр.");
      if (r.a < end) throw new Error(prefix + " пересекается с предыдущим. Исправьте время.");
      if (r.b > duration) throw new Error(prefix + " выходит за конец видео. Сначала откройте нужный ролик.");
      if (typeof r.text !== "string" || !validText(r.text)) {
        throw new Error(prefix + " должен содержать одну или две непустые строки без стрелки времени.");
      }
      if (!styles.includes(r.style) || !Number.isInteger(r.y) || r.y < 10 || r.y > 84) {
        throw new Error(prefix + " содержит неизвестный стиль или неверную высоту.");
      }
      end = r.b;
      return row(r.a, r.b, r.text.trim(), r.style, r.y);
    });
  }
  function validText(t) {
    if (typeof t !== "string" || t.includes("\r")) return false;
    const lines = t.trim().split("\n");
    return lines.length <= 2 && lines.every(x => x.trim()) && !t.includes("-->");
  }
  function fromSrt(raw, duration) {
    const blocks = raw.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").trim().split(/\n[ \t]*\n+/);
    const parsed = blocks.map((block, i) => {
      const lines = block.split("\n");
      if (/^\d+$/.test(lines[0].trim())) lines.shift();
      const bounds = (lines.shift() || "").trim().split(/\s*-->\s*/);
      if (bounds.length !== 2) throw new Error("В блоке " + (i + 1) + " не указан интервал SRT.");
      return row(time(bounds[0]), time(bounds[1]), lines.map(t => t.trim()).join("\n"));
    });
    return validate(parsed, duration);
  }
  function asSrt(rows) {
    return rows.map((r, i) => [i + 1, stamp(r.a) + " --> " + stamp(r.b),
      r.text.trim().replace(/\r?\n/g, "\r\n")].join("\r\n")).join("\r\n\r\n") + "\r\n";
  }
  function asProject(rows) {
    return JSON.stringify({ fps, rows: rows.map(r => row(r.a, r.b, r.text, r.style, r.y)) }, null, 2);
  }
  function fromProject(raw, duration) {
    let project;
    try { project = JSON.parse(raw.replace(/^\uFEFF/, "")); }
    catch { throw new Error("Не удалось прочитать файл проекта JSON."); }
    if (!project || project.fps !== fps) throw new Error("Для проекта нужны 25 кадров в секунду.");
    return validate(project.rows, duration);
  }
  function at(rows, frame) {
    let lo = 0, hi = rows.length;
    while (lo < hi) {
      const m = (lo + hi) >>> 1;
      if (rows[m].b <= frame) lo = m + 1;
      else hi = m;
    }
    return lo < rows.length && rows[lo].a <= frame ? lo : -1;
  }
  function changeBounds(rows, i, start, end, duration) {
    if (!rows[i] || !Number.isSafeInteger(start) || !Number.isSafeInteger(end) || end <= start) {
      throw new Error("Оставьте хотя бы один кадр между началом и концом.");
    }
    const min = i > 0 ? rows[i - 1].b : 0;
    const max = i + 1 < rows.length ? rows[i + 1].a : duration;
    if (start < min || end > max) {
      throw new Error("Доступный интервал от " + display(min) + " до " + display(max) + ".");
    }
    return rows.map((r, j) => i === j ? { ...r, a: start, b: end } : r);
  }
  function fillGap(rows, frame, duration) {
    if (!Number.isSafeInteger(frame) || frame < 0 || frame >= duration || at(rows, frame) !== -1) {
      throw new Error("Поставьте курсор на свободный участок.");
    }
    let i = 0;
    while (i < rows.length && rows[i].b <= frame) i++;
    const a = i ? rows[i - 1].b : 0;
    const b = i < rows.length ? rows[i].a : duration;
    return [...rows.slice(0, i), row(a, b, "Новая фраза"), ...rows.slice(i)];
  }
  function split(rows, index, frame) {
    const r = rows[index];
    if (!r || frame <= r.a || frame >= r.b || !Number.isSafeInteger(frame)) {
      throw new Error("Поставьте курсор внутри фразы.");
    }
    const parts = r.text.trim().split("\n");
    return [...rows.slice(0, index), { ...r, text: parts[0], b: frame },
      { ...r, text: parts[1] || r.text, a: frame }, ...rows.slice(index + 1)];
  }
  function merge(rows, index) {
    const left = rows[index], right = rows[index + 1];
    if (!left || !right) throw new Error("Следующей фразы нет.");
    const text = left.text === right.text ? left.text :
      left.text.replace(/\s+/g, " ").trim() + "\n" + right.text.replace(/\s+/g, " ").trim();
    return [...rows.slice(0, index), { ...left, b: right.b, text }, ...rows.slice(index + 2)];
  }
  const file = i => "title-" + pad(i + 1, 3) + ".png";
  function montage(rows, duration) {
    const data = ["ffconcat version 1.0"];
    function interval(name, n) {
      if (n > 0) data.push("file 'art/" + name + "'", "duration " + (n / fps).toFixed(2));
    }
    let end = 0;
    for (const [i, cue] of validate(rows, duration).entries()) {
      interval("blank.png", cue.a - end);
      interval(file(i), cue.b - cue.a);
      end = cue.b;
    }
    interval("blank.png", duration - end);
    // The last timestamp closes the preceding interval, including a final gap.
    data.push("file 'art/blank.png'");
    return data.join("\n") + "\n";
  }

  // PNG data is compressed already. Store the files without another encoding pass.
  const table = Uint32Array.from({ length: 256 }, (_, x) => {
    for (let b = 0; b < 8; b++) x = x & 1 ? 0xedb88320 ^ (x >>> 1) : x >>> 1;
    return x >>> 0;
  });
  function crc(bytes) {
    let x = 0xffffffff;
    for (const byte of bytes) x = table[(x ^ byte) & 255] ^ (x >>> 8);
    return (x ^ 0xffffffff) >>> 0;
  }
  function zip(files) {
    const enc = new TextEncoder();
    const local = [], central = [];
    let offset = 0, size = 0;
    function header(n) {
      const data = new Uint8Array(n), view = new DataView(data.buffer);
      return { data, u16: (p, v) => view.setUint16(p, v, true), u32: (p, v) => view.setUint32(p, v, true) };
    }
    if (files.length >= 65535) throw new Error("Слишком много файлов для обычного ZIP. Сохраните SRT.");
    for (const [name, content] of files) {
      const path = enc.encode(name), bytes = typeof content === "string" ? enc.encode(content) : content;
      const n = bytes.length;
      if (offset + n + 30 + path.length >= 0xffffffff) throw new Error("Архив превышает 4 ГБ. Сохраните SRT.");
      const h = header(30), c = header(46);
      h.u32(0, 0x04034b50); h.u16(4, 20); h.u16(6, 2048);
      h.u16(12, 33); h.u32(14, crc(bytes)); h.u32(18, n); h.u32(22, n); h.u16(26, path.length);
      c.u32(0, 0x02014b50); c.u16(4, 20); c.data.set(h.data.subarray(4), 6); c.u32(42, offset);
      local.push(h.data, path, bytes);
      central.push(c.data, path);
      offset += 30 + path.length + n;
      size += 46 + path.length;
    }
    if (offset + size >= 0xffffffff) throw new Error("Архив превышает 4 ГБ. Сохраните SRT.");
    const end = header(22);
    end.u32(0, 0x06054b50); end.u16(8, files.length); end.u16(10, files.length);
    end.u32(12, size); end.u32(16, offset);
    return new Blob([...local, ...central, end.data], { type: "application/zip" });
  }
  const api = { fps, frames, numberOfSeconds, display, stamp, time, row, validate, validText,
    fromSrt, asSrt, asProject, fromProject, at, split, merge, changeBounds, fillGap, file, montage, zip, crc };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else scope.Timing = api;
})(typeof window !== "undefined" ? window : null);
