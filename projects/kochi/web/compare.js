"use strict";
const $ = (s) => document.querySelector(s);
const embedded = /*EMBED*/ null;
const image = (k) => (embedded ? embedded[k] : "unit-" + k + ".webp");
const stays = [
  ["Jetty House", "Marine Drive", 0, 2, "Breakfast", "Shared"],
  ["Ochre Lane", "Fort Kochi", 1, 2, "Wi-Fi", "In unit"],
  ["Blue Fig", "Kakkanad", 2, 4, "Desk", "In unit"],
  ["Pepper Court", "Kakkanad", 3, 6, "2 desks", "Shared"],
  ["Willow Rooms", "Vyttila", 0, 2, "Desk", "Shared"],
  ["Rain Loft", "Edappally", 2, 4, "Desk", "In unit"],
  ["Woven House", "Vyttila", 1, 2, "Wi-Fi", "In unit"],
  ["Lagoon Place", "Marine Drive", 3, 6, "2 desks", "In unit"],
  ["Old Wharf", "Fort Kochi", 2, 4, "Desk", "Shared"],
].map(([name, area, bhk, capacity, extra, wash], id) => ({ name, area, bhk, capacity, extra, wash, id }));
const label = (s) => (s.bhk ? s.bhk + " BHK apartment" : "Hotel room");
const pretty = (d) =>
  new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(d + "T00:00:00Z"));
const parts = (d) => (d === 1 ? "1 guest" : d + " guests");
const nightWord = (d) => (d === 1 ? "1 night" : d + " nights");
for (let n of [...new Set(stays.map((s) => s.area))].sort()) $("#area").add(new Option(n, n));
const nights = () => ($("#dep").valueAsNumber - $("#arr").valueAsNumber) / 86400000;
const ok = () =>
  Number.isInteger(nights()) && nights() > 0 && $("#arr").validity.valid && $("#dep").validity.valid;
const guests = () => Number($("#guests").value);
let ids = [],
  current = [];
const glyph = (d) =>
  '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
  d +
  '"/></svg>';
const hotel = glyph("M3 19V6M3 15H21M21 19V12Q21 10 19 10H12V15M3 11H10M5 8H8V11H5Z");
const house = glyph("M2 11L12 3L22 11M5 9V21H19V9M10 21V14H14V21");
const check = glyph("M5 12L10 17L19 7");
function dates() {
  const valid = ok();
  $("#issue").hidden = valid;
  $("#issue").textContent = valid
    ? ""
    : "Choose a later check-out date. Demo stays run from 16 Dec 2026 to 31 Dec 2027.";
  $("#nights").textContent = valid ? nightWord(nights()) + " · " + parts(guests()) : "Check dates";
  document.querySelectorAll("[data-ask]").forEach((b) => (b.disabled = !valid));
}
function filter() {
  const area = $("#area").value,
    kind = $("#kind").value;
  current = stays.filter(
    (s) =>
      (!area || area === s.area) &&
      s.capacity >= guests() &&
      (!kind || (kind === "a" ? s.bhk > 0 : s.bhk === Number(kind))),
  );
  const supported = ids.filter((id) => current.some((s) => s.id === id));
  ids = [...new Set([...supported, ...current.map((x) => x.id)])].slice(0, 2);
  render();
}
function render() {
  $("#hits").textContent = current.length === 1 ? "1 stay" : current.length + " stays";
  $("#hint").textContent =
    current.length > 2
      ? "Pick a stay to compare it with your last choice."
      : current.length
        ? "Showing stays that fit your group."
        : "Try a different area or stay type.";
  $("#options").innerHTML = current
    .map((s) => {
      const picked = ids.includes(s.id);
      return (
        '<button class="choice" data-id="' +
        s.id +
        '" aria-pressed="' +
        picked +
        '"><span class="icon">' +
        (s.bhk ? house : hotel) +
        '</span><span class="choice-text"><b>' +
        s.name +
        "</b><small>" +
        s.area +
        " · " +
        (s.bhk ? s.bhk + " BHK" : "Hotel room") +
        '</small></span><span class="toggle">' +
        (picked ? check : '<span aria-hidden="true">+</span>') +
        "</span></button>"
      );
    })
    .join("");
  $("#plans").classList.toggle("single", ids.length === 1);
  $("#plans").innerHTML = ids.length
    ? ids
        .map((id) => {
          const s = stays[id];
          return (
            '<article><div class="picture k' +
            s.bhk +
            '"><img width="940" height="800" src="' +
            image(s.bhk) +
            '" alt="Illustrative layout of ' +
            (s.bhk ? s.bhk + " bedroom apartment" : "hotel room") +
            '"></div><div class="details"><div class="loc">' +
            s.area +
            "</div><h3>" +
            s.name +
            '</h3><span class="kind">' +
            label(s) +
            "</span><dl>" +
            [
              ["Guests", "Up to " + s.capacity],
              ["Bedrooms", s.bhk || "1"],
              ["Kitchen", s.bhk ? "Private" : "None"],
              ["Laundry", s.wash],
              ["Extra", s.extra],
            ]
              .map(([k, v]) => "<div><dt>" + k + "</dt><dd>" + v + "</dd></div>")
              .join("") +
            '</dl><button class="solid" data-ask="' +
            s.id +
            '" aria-label="Enquire about ' +
            s.name +
            '">Enquire <span aria-hidden="true">→</span></button></div></article>'
          );
        })
        .join("")
    : current.length
      ? '<div class="zero"><h3>Select a stay</h3><p>Choose a place from the list to see its layout and details.</p></div>'
      : '<div class="zero"><h3>No matching stays</h3><p>Try a different neighbourhood or include more stay types.</p><button class="line" id="more">Show all areas and types</button></div>';
  dates();
  $("#notice").textContent =
    $("#hits").textContent +
    ". " +
    (ids.length ? "Comparing " + ids.map((id) => stays[id].name).join(" and ") : "No stays selected.");
}
function select(id) {
  if (!current.some((s) => s.id === id)) return;
  ids = ids.includes(id) ? ids.filter((i) => i !== id) : [...ids, id].slice(-2);
  const y = $("#options").scrollTop;
  render();
  $("#options").scrollTop = y;
  $('[data-id="' + id + '"]').focus({ preventScroll: true });
}
function enquiry(s) {
  if (!ok() || !ids.includes(s.id)) return;
  $("#staytext").textContent = s.name + " · " + nightWord(nights()) + " · " + parts(guests());
  const long = nights() >= 14 ? " Do you have a rate for longer stays?" : "";
  $("#message").value =
    "Hello, is the " +
    (s.bhk ? s.bhk + " BHK apartment" : "hotel room") +
    " at " +
    s.name +
    " in " +
    s.area +
    ", Kochi available for " +
    parts(guests()) +
    " from " +
    pretty($("#arr").value) +
    " to " +
    pretty($("#dep").value) +
    " (" +
    nightWord(nights()) +
    ")?" +
    long +
    "\n\nCould you share the full price including taxes and any deposit, along with the cancellation terms?";
  $("#status").textContent = "This draft stays on your device. Nothing has been sent.";
  $("#draft").showModal();
}
$("#copy").addEventListener("click", async () => {
  const txt = $("#message").value;
  if (!txt.trim()) {
    $("#status").textContent = "Write a message before copying.";
    $("#message").focus();
    return;
  }
  try {
    await navigator.clipboard.writeText(txt);
    $("#status").textContent = "Copied. Nothing has been sent.";
  } catch {
    $("#message").focus();
    $("#message").select();
    $("#status").textContent = "Text selected. Choose Copy on your device.";
  }
});
$("#close").onclick = $("#amend").onclick = () => $("#draft").close();
$("#options").onclick = (e) => {
  const b = e.target.closest("[data-id]");
  if (b) select(Number(b.dataset.id));
};
$("#plans").onclick = (e) => {
  const b = e.target.closest("[data-ask]");
  if (b) enquiry(stays[Number(b.dataset.ask)]);
  if (e.target.id === "more") {
    $("#area").value = $("#kind").value = "";
    filter();
    $("#area").focus();
  }
};
$("#reset").onclick = () => {
  $("#guests").value = "2";
  $("#area").value = $("#kind").value = "";
  $("#arr").value = $("#arr").defaultValue;
  $("#dep").value = $("#dep").defaultValue;
  ids = [];
  filter();
  $("#options").scrollTop = 0;
};
for (const id of ["#arr", "#dep"]) $(id).addEventListener("input", dates);
for (const id of ["#kind", "#area", "#guests"])
  $(id).addEventListener("change", () => {
    filter();
    $("#options").scrollTop = 0;
  });
filter();
