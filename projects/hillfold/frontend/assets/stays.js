/* Hillfold. Local sample data only. */
"use strict";
const $ = (s) => document.querySelector(s);
const properties = {
  pine: {
    name: "Pine Hollow",
    place: "Mukteshwar",
    kind: "Private cottage",
    meals: "Breakfast included",
    view: "Valley view",
    checked: "12 Dec",
    desc: "A slate-roofed timber cottage above a forested valley.",
  },
  cedar: {
    name: "Cedar Courtyard",
    place: "Binsar",
    kind: "Guesthouse room",
    meals: "Room only",
    view: "Private balcony",
    checked: "09 Dec",
    desc: "A traditional white guesthouse with a teal timber balcony.",
  },
};
const paths = {
  dates: "M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M7 3v4M17 3v4M3 10h18",
  arrow: "M4 12h16M14 6l6 6-6 6",
  yes: "M4 12l5 5L20 6",
  badge: "M12 2l8.5 3.3v6C20.5 16 17 20 12 22c-5-2-8.5-6-8.5-10.7v-6ZM8 12l2.7 2.7 5.3-6",
  meal: "M3 5h14v8a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6ZM17 7h1a4 4 0 0 1 0 8h-1M2 21h17",
  bed: "M3 6v14m18-6v6M3 17h18v-5a3 3 0 0 0-3-3h-6v5H3M6 9h3v2H6Z",
  adults: "M9 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21c0-4 3-6 7-6s7 2 7 6M16 5a4 4 0 0 1 0 7m2 3a6 6 0 0 1 4 6",
  info: "M12 11v5m0-9v.4M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0",
  close: "M5 5l14 14m0-14L5 19",
  chevron: "M9 5l7 7-7 7",
  sun: "M6 13a6 6 0 0 1 12 0M3 16h18M6 20h12M12 3v1M4 5l1 1m14 0 1-1M2 12h1m18 0h1",
  back: "M20 12H4M10 6l-6 6 6 6",
  pin: "M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 0 1 14 0ZM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  reload: "M5 8a8 8 0 1 1-.2 8M3 3v6h6",
};
const icon = (k) =>
  '<svg class="ic" aria-hidden="true" viewBox="0 0 24 24"><path d="' + paths[k] + '"/></svg>';
const esc = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[x],
  );
const money = (n) => "₹" + Number(n).toLocaleString("en-IN");
const fmt = (s, yr = false) =>
  new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: yr ? "numeric" : undefined,
    timeZone: "UTC",
  }).format(new Date(s + "T00:00:00Z"));
const nights = (n) => n + " night" + (n === 1 ? "" : "s");
let page = "explore",
  selected = "pine",
  guest,
  host,
  busy = false,
  alertPrice = null,
  lastSubmit = null,
  lastNew = null,
  hostStatus = "",
  changedDate = false;
const app = $("#app");
const dialog = $("#dialog");
const dates = (q) => ({ arrival: q.arrival, departure: q.departure });
const selectOffer = (q) => q.offers.find((x) => x.hotelId === selected);
const amountChanged = (old, next) => old.quoteId !== next.quoteId;
const small = () => matchMedia("(max-width: 930px)").matches;
function notify(msg) {
  $("#updates").textContent = msg;
}
function error(msg, scroll = true) {
  const e = $("#error");
  e.hidden = !msg;
  e.textContent = msg || "";
  if (msg && scroll) e.scrollIntoView({ block: "nearest" });
}
async function call(route, body) {
  const res = await fetch(
    "/api/" + route,
    body
      ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
      : { cache: "no-store" },
  );
  const a = await res.json();
  if (!a.state || !Array.isArray(a.state.offers)) throw Error("Missing local state");
  return a;
}
async function fetchState(params) {
  return call("state" + (params ? "?" + new URLSearchParams(params) : ""));
}
async function transact(fn) {
  if (busy) return;
  busy = true;
  error("");
  app.setAttribute("aria-busy", "true");
  try {
    await fn();
  } catch (e) {
    if (!guest) app.innerHTML = '<button data-go="retry" class="btn">Retry</button>';
    error("The local demo could not respond. Check the server and try again.");
    console.error(e);
  } finally {
    busy = false;
    app.removeAttribute("aria-busy");
  }
}
function card(o) {
  const id = o.hotelId,
    prop = properties[id],
    picked = selected === id;
  const label = o.available ? o.available + " room" + (o.available === 1 ? "" : "s") + " left" : "Sold out";
  return (
    '<article class="property ' +
    (picked ? "chosen" : "") +
    '" data-stay="' +
    id +
    '">' +
    '<div class="photo"><img alt="' +
    prop.desc +
    '" src="/assets/' +
    id +
    '.webp" width="1536" height="1024"><span class="avail">' +
    label +
    "</span></div>" +
    '<div class="desc"><div class="topline"><span>' +
    prop.place +
    '</span><button class="verify" data-go="checks" data-id="' +
    id +
    '">' +
    icon("badge") +
    " Checks " +
    icon("chevron") +
    "</button></div>" +
    "<h2>" +
    prop.name +
    '</h2><p class="meta">' +
    prop.kind +
    " &nbsp;·&nbsp; " +
    prop.view +
    "</p>" +
    '<p class="meal">' +
    icon(id === "pine" ? "meal" : "bed") +
    prop.meals +
    "</p>" +
    '<div class="price-row"><div><strong>' +
    money(o.total) +
    "</strong><small>" +
    nights(guest.nights) +
    ", all fees included</small></div>" +
    '<button class="choose" data-go="pick" data-id="' +
    id +
    '" aria-pressed="' +
    picked +
    '" aria-label="Review ' +
    prop.name +
    '" ' +
    (!o.available ? "disabled" : "") +
    ">" +
    (picked ? (small() ? "Review " + icon("arrow") : icon("yes") + "Selected") : "Select " + icon("arrow")) +
    "</button></div></div></article>"
  );
}
function dateForm(q) {
  return (
    '<form id="calendar">' +
    [
      ["arrival", "Check-in"],
      ["departure", "Check-out"],
    ]
      .map(
        ([key, label]) =>
          "<label><span><small>" +
          label +
          '</small><input type="date" name="' +
          key +
          '" value="' +
          q[key] +
          '" min="' +
          q.today +
          '" max="2027-12-31" required aria-label="' +
          label +
          '"></span></label>',
      )
      .join("") +
    '<button type="submit" class="btn" aria-label="Check dates">Check dates</button></form>'
  );
}
function breakdown(o) {
  const n = o.nights || guest.nights;
  return (
    '<dl class="breakdown"><div><dt>' +
    money(o.rate) +
    " × " +
    nights(n) +
    "</dt><dd>" +
    money(o.subtotal) +
    "</dd></div><div><dt>Taxes · " +
    money(o.taxPerNight) +
    " per night</dt><dd>" +
    money(o.tax) +
    "</dd></div><div><dt>Booking fee</dt><dd>" +
    money(o.fee) +
    "</dd></div></dl>" +
    '<div class="total"><b>Trip total</b><strong>' +
    money(o.total) +
    "</strong></div>"
  );
}
function quote() {
  const offer = selectOffer(guest),
    prop = properties[selected];
  const warning = alertPrice
    ? '<div role="alert" class="change"><strong>Rate changed</strong><p>The total went from ' +
      money(alertPrice.total) +
      " to " +
      money(offer.total) +
      ". Review the new price to continue.</p></div>"
    : "";
  const consent =
    '<form id="send"><label class="agree"><input type="checkbox" id="consent" required><span>I agree to the ' +
    money(offer.total) +
    ' total, including taxes and fees.</span></label><button class="btn wide" type="submit" disabled>Request this stay ' +
    icon("arrow") +
    '</button><p class="fine">The host confirms your request. Nothing is charged.</p></form>';
  return (
    '<div class="quote-title"><h2>Your stay</h2><span>' +
    nights(guest.nights) +
    "</span></div>" +
    warning +
    '<div class="selected"><b>' +
    prop.name +
    "</b><span>" +
    fmt(guest.arrival) +
    " – " +
    fmt(guest.departure, true) +
    "</span><span>1 room &nbsp;·&nbsp; 2 guests</span></div>" +
    breakdown(offer) +
    (offer.available
      ? consent
      : '<div class="change">No rooms left on these dates. Choose another stay or change your dates.</div>')
  );
}
function explore() {
  return (
    '<div class="intro"><div class="heading"><span class="eyebrow">' +
    icon("pin") +
    " Uttarakhand, India</span><h1>Stays in Kumaon</h1></div>" +
    dateForm(guest) +
    "</div>" +
    '<div class="stage"><div class="results">' +
    guest.offers.map(card).join("") +
    '</div><aside class="summary" tabindex="-1" aria-label="Review price">' +
    quote() +
    "</aside></div>"
  );
}
function requestRow(r, managing) {
  const active = ["pending", "confirmed"].includes(r.status),
    prop = properties[r.hotelId];
  const action = (a, txt, cls = "line") =>
    '<button class="btn ' +
    cls +
    '" data-go="decision" data-decision="' +
    a +
    '" data-id="' +
    r.id +
    '">' +
    txt +
    "</button>";
  let actions = "";
  if (active)
    actions =
      managing && r.status === "pending"
        ? action("reject", "Decline") + action("confirm", "Confirm", "")
        : action("cancel", managing ? "Cancel booking" : "Cancel request");
  const status = {
    pending: "Awaiting host",
    confirmed: "Confirmed",
    cancelled: "Cancelled",
    rejected: "Declined",
  }[r.status];
  return (
    '<article class="record"><img alt="" width="127" height="108" src="/assets/' +
    r.hotelId +
    '.webp"><div><small>' +
    esc(r.id) +
    " &nbsp;·&nbsp; " +
    nights(r.nights) +
    "</small><h3>" +
    prop.name +
    "</h3><span>" +
    fmt(r.arrival) +
    " – " +
    fmt(r.departure, true) +
    "</span></div>" +
    '<div class="held"><small class="status ' +
    r.status +
    '">' +
    status +
    "</small><strong>" +
    money(r.total) +
    '</strong></div><div class="actions">' +
    actions +
    "</div></article>"
  );
}
function allRequests(q, managing) {
  if (!q.requests.length)
    return (
      '<p class="none">No requests yet. ' +
      (managing
        ? "Guest requests will appear here."
        : '<button data-page="explore" class="link">Find a stay</button>') +
      "</p>"
    );
  return '<div class="records">' + q.requests.map((r) => requestRow(r, managing)).join("") + "</div>";
}
function requests() {
  const fresh = lastNew && guest.requests.find((r) => r.id === lastNew && r.status === "pending");
  return (
    '<div class="intro"><div><span class="eyebrow">' +
    icon("dates") +
    ' Guest view</span><h1>My requests</h1></div><button class="btn line" data-page="explore">' +
    icon("back") +
    " Find a stay</button></div>" +
    (fresh
      ? '<div class="success">' +
        icon("yes") +
        "<div><b>Request sent to the demo host</b><p>" +
        esc(fresh.id) +
        " holds one room at " +
        money(fresh.total) +
        " while you wait for confirmation.</p></div></div>"
      : "") +
    allRequests(guest, false)
  );
}
function manager() {
  return (
    '<div class="intro"><div><span class="eyebrow">' +
    icon("sun") +
    ' Host tools</span><h1>Host desk</h1></div><div class="manageractions"><button class="link" data-go="reset">Reset demo</button><button class="btn line" data-go="refresh">' +
    icon("reload") +
    " Refresh</button></div></div>" +
    '<div class="hostintro"><h2>Nightly rates</h2><span>Availability for ' +
    fmt(host.arrival) +
    " – " +
    fmt(host.departure, true) +
    "</span></div>" +
    '<div class="hostgroup">' +
    host.offers
      .map(
        (o) =>
          '<form class="rate-form" data-id="' +
          o.hotelId +
          '"><div class="row"><img alt="" src="/assets/' +
          o.hotelId +
          '.webp"><div><h3>' +
          properties[o.hotelId].name +
          "</h3><span>" +
          o.available +
          " of " +
          o.capacity +
          ' rooms available</span></div></div><div class="edit"><label>Nightly rate in INR<input type="number" step="1" min="1" max="9999999" required aria-label="' +
          properties[o.hotelId].name +
          ' nightly rate" value="' +
          o.rate +
          '" name="rate"></label><button class="btn">Save rate</button></div></form>',
      )
      .join("") +
    "</div>" +
    '<div class="notice" role="status">' +
    esc(hostStatus || "Rate changes apply to new requests. Existing requests keep the agreed total.") +
    "</div>" +
    '<div class="hostintro"><h2>Booking requests</h2><span>All demo dates</span></div>' +
    allRequests(host, true)
  );
}
function draw() {
  const src = page === "host" ? host : guest;
  const count = src.requests.filter((r) => r.status === "pending").length;
  $("#count").textContent = count ? " (" + count + ")" : "";
  document.querySelectorAll("nav .nav").forEach((el) => {
    if (el.dataset.page === page) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
  app.innerHTML = page === "explore" ? explore() : page === "requests" ? requests() : manager();
  changedDate = false;
}
function modal(markup) {
  $("#modal").innerHTML =
    '<button type="button" class="close" aria-label="Close dialog" data-go="close">' +
    icon("close") +
    "</button>" +
    markup;
  dialog.showModal();
}
function checks(id) {
  const prop = properties[id];
  modal(
    '<span class="eyebrow">' +
      icon("badge") +
      ' Sample checks</span><h2 id="modalHeading">' +
      prop.name +
      "</h2><p>These entries illustrate a two-step review for a fictional stay.</p>" +
      "<ul><li><b>Host update · " +
      prop.checked +
      " 2026</b><p>Room type and meal plan supplied by the sample host.</p></li><li><b>Local review · 15 Dec 2026</b><p>A field reviewer would compare access, outlook and room photos with the listing.</p></li></ul>" +
      '<div class="notice">No property was visited. This preview uses an AI illustration.</div>',
  );
}
function inspect() {
  if (small())
    $(".summary")?.scrollIntoView({
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
      block: "start",
    });
}
async function navigate(target) {
  alertPrice = null;
  hostStatus = "";
  lastNew = null;
  if (target === "host") {
    const response = await fetchState(dates(guest));
    host = response.state;
  } else {
    const old = selectOffer(guest);
    guest = (await fetchState(dates(guest))).state;
    if (target === "explore" && amountChanged(old, selectOffer(guest)) && old.total !== selectOffer(guest).total)
      alertPrice = old;
    lastSubmit = null;
  }
  page = target;
  draw();
  window.scrollTo(0, 0);
}
function acceptNewDates() {
  changedDate = true;
  if ($("#consent")) $("#consent").checked = false;
  const submit = $("#send .btn");
  if (submit) submit.disabled = true;
}
async function updateDates(form) {
  const d = Object.fromEntries(new FormData(form));
  const reply = await fetchState(d);
  if (!reply.ok) {
    error("Choose a stay of 1–30 nights within the demo calendar.");
    return;
  }
  const old = selectOffer(guest);
  alertPrice =
    d.arrival === guest.arrival &&
    d.departure === guest.departure &&
    amountChanged(old, selectOffer(reply.state))
      ? old
      : null;
  guest = reply.state;
  lastSubmit = null;
  draw();
  notify("Availability updated for " + nights(guest.nights));
}
async function send() {
  if (changedDate) {
    error("Check the new dates to refresh the total first.");
    return;
  }
  if (!$("#consent")?.checked) return;
  const o = selectOffer(guest);
  if (!lastSubmit)
    lastSubmit = {
      hotelId: selected,
      ...dates(guest),
      quoteId: o.quoteId,
      expectedTotal: o.total,
      consent: true,
      requestId: crypto.randomUUID(),
    };
  const result = await call("requests", lastSubmit);
  lastSubmit = null;
  alertPrice = null;
  guest = result.state;
  if (!result.ok) {
    if (result.error.code === "price_changed") alertPrice = o;
    else error(result.error.message);
    draw();
    inspect();
    return;
  }
  page = "requests";
  lastNew = result.request.id;
  draw();
  window.scrollTo(0, 0);
  notify("Saved request " + lastNew);
}
async function changeRate(form) {
  const id = form.dataset.id;
  const result = await call("admin/rate", {
    hotelId: id,
    rate: Number(form.elements.rate.value),
    ...dates(host),
  });
  if (!result.ok) {
    error(result.error.message);
    return;
  }
  host = result.state;
  const updated = host.offers.find((o) => o.hotelId === id);
  hostStatus =
    properties[id].name +
    " updated to " +
    money(updated.rate) +
    " a night. Guests must approve a changed price.";
  draw();
  notify(hostStatus);
}
async function decision(id, action) {
  const result = await call("admin/decision", { id, action, ...dates(page === "host" ? host : guest) });
  lastNew = null;
  hostStatus = "";
  if (page === "host") host = result.state;
  else guest = result.state;
  if (!result.ok) error(result.error.message);
  draw();
  notify("Booking list updated");
}
async function reset() {
  guest = host = (await call("reset", {})).state;
  alertPrice = null;
  lastSubmit = null;
  selected = "pine";
  lastNew = null;
  hostStatus = "Demo data restored.";
  draw();
}
async function boot() {
  guest = (await fetchState()).state;
  draw();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || busy) return;
  const { page: target, go, id, decision: act } = b.dataset;
  if (target) return void transact(() => navigate(target));
  switch (go) {
    case "pick":
      if (changedDate) {
        error("Check the new dates before choosing a stay.");
        return;
      }
      error("");
      if (selected !== id) {
        selected = id;
        lastSubmit = null;
        alertPrice = null;
        draw();
        document.querySelector('[data-id="' + id + '"][data-go="pick"]').focus({ preventScroll: true });
      }
      inspect();
      notify(properties[id].name + " selected, " + money(selectOffer(guest).total));
      break;
    case "retry":
      transact(boot);
      break;
    case "checks":
      checks(id);
      break;
    case "close":
      dialog.close();
      break;
    case "refresh":
      transact(() => navigate("host"));
      break;
    case "reset":
      modal(
        '<h2 id="modalHeading">Reset the demo?</h2><p>Sample rates and dates return to their starting values. All test requests will be cleared.</p><button class="btn" data-go="really-reset">Reset demo</button>',
      );
      break;
    case "really-reset":
      dialog.close();
      transact(reset);
      break;
    case "decision":
      if (act === "confirm") {
        transact(() => decision(id, act));
        break;
      }
      modal(
        '<h2 id="modalHeading">' +
          (act === "reject" ? "Decline" : "Cancel") +
          " " +
          esc(id) +
          '?</h2><p>This releases the held room for those dates.</p><button class="btn" data-go="really-decision" data-id="' +
          esc(id) +
          '" data-decision="' +
          act +
          '">' +
          (act === "reject" ? "Decline request" : "Cancel request") +
          "</button>",
      );
      break;
    case "really-decision":
      dialog.close();
      transact(() => decision(id, act));
      break;
  }
});
document.addEventListener("input", (e) => {
  if (e.target.type === "date") acceptNewDates();
  if (e.target.id === "consent") {
    $("#send .btn").disabled = changedDate || !e.target.checked;
    if (changedDate) error("Check the new dates to refresh the price.");
  }
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const form = e.target;
  if (form.id === "calendar") transact(() => updateDates(form));
  if (form.id === "send") transact(send);
  if (form.classList.contains("rate-form")) transact(() => changeRate(form));
});
transact(boot);
