// Palate main app. State, catalog load, picking, API calls, rendering.
// The card rendering function renderCard() is duplicated by copy in
// card.js (see the note there), a deliberate no build step tradeoff.
"use strict";

function esc(s) {
  return String(s).replace(/[&<>"']/g, function (c) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
  });
}

var SEAL_SVG = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#FFFCF7" stroke-width="1.5" stroke-linecap="round" aria-hidden="true">'
  + '<line x1="12" y1="3" x2="12" y2="21"></line><line x1="3" y1="12" x2="21" y2="12"></line>'
  + '<line x1="5.6" y1="5.6" x2="18.4" y2="18.4"></line><line x1="18.4" y1="5.6" x2="5.6" y2="18.4"></line>'
  + '<circle cx="12" cy="12" r="1.5" fill="#FFFCF7" stroke="none"></circle></svg>';
var SEAL_SVG_ACCENT = SEAL_SVG.replace(/#FFFCF7/g, "#7A2230");

var state = {
  catalog: [],
  exhibit: {},   // id -> exhibit number (full catalog order, never renumbered)
  picks: [],     // ordered loved ids
  filter: "all",
  query: "",
  profile: null,
  recs: null,
  card: null
};

var CAT_LABEL = {movies: "Movies", albums: "Albums", books: "Books", restaurants: "Restaurants"};

function $(id) { return document.getElementById(id); }

function isLoved(id) { return state.picks.indexOf(id) !== -1; }

function exhibitLabel(id) {
  var n = state.exhibit[id];
  return "Nº " + String(n).padStart(2, "0");
}

function cardHTML(item) {
  var loved = isLoved(item.id);
  var tags = item.tags.slice(0, 3).map(function (t) {
    return '<span class="tag">' + esc(t.replace(/-/g, " ")) + "</span>";
  }).join("");
  var year = item.year ? esc(item.year) : "Undated";
  var seal = loved ? '<span class="seal">' + SEAL_SVG + "</span>" : "";
  var loveInner = loved
    ? '<span class="seal seal-sm">' + SEAL_SVG + "</span><span>Loved</span>"
    : '<span class="hollow" aria-hidden="true"></span><span>Love it</span>';
  var ariaName = loved ? ("Remove " + item.title + " from loved") : ("Love " + item.title);
  return '<article class="item-card' + (loved ? " is-loved" : "") + '" data-id="' + esc(item.id) + '">'
    + '<div class="color-field"><span class="cat-tick tick-' + esc(item.category) + '"></span>'
    + '<span class="ghost-numeral" aria-hidden="true">' + String(state.exhibit[item.id]).padStart(2, "0") + "</span>" + seal + "</div>"
    + '<div class="label-row"><span class="mono-sm exhibit-num">' + esc(exhibitLabel(item.id)) + "</span>"
    + '<span><span class="cat-label cat-label-' + esc(item.category) + '">' + esc(CAT_LABEL[item.category]) + '</span>'
    + ' <span class="mono-sm year-label">· ' + year + "</span></span></div>"
    + '<h3 class="item-title">' + esc(item.title) + "</h3>"
    + '<p class="item-creator">' + esc(item.creator) + "</p>"
    + '<p class="item-desc">' + esc(item.description) + "</p>"
    + '<div class="tag-row">' + tags + "</div>"
    + '<div class="action-row"><button type="button" class="love-btn' + (loved ? " is-loved" : "")
    + '" data-love="' + esc(item.id) + '" aria-pressed="' + (loved ? "true" : "false") + '" aria-label="' + esc(ariaName) + '">'
    + loveInner + "</button>"
    + (loved ? '<span class="mono-sm in-palate">In your palate</span>' : "") + "</div></article>";
}

function visibleItems() {
  var q = state.query.trim().toLowerCase();
  return state.catalog.filter(function (item) {
    if (state.filter !== "all" && item.category !== state.filter) return false;
    if (!q) return true;
    return item.title.toLowerCase().indexOf(q) !== -1
      || item.creator.toLowerCase().indexOf(q) !== -1
      || item.description.toLowerCase().indexOf(q) !== -1;
  });
}

function renderGrid() {
  var items = visibleItems();
  $("catalog-grid").innerHTML = items.map(cardHTML).join("");
  $("catalog-empty").hidden = items.length !== 0;
  $("count-line").textContent = items.length + " PIECES · " + state.picks.length + " LOVED";
}

function renderTray() {
  var n = state.picks.length;
  var fill = Math.min(100, (n / 5) * 100);
  $("progress-fill").style.width = fill + "%";
  $("progress-label").textContent = n < 5 ? (n + " OF 5 TO BEGIN") : ("READY · " + n + " LOVED");
  var line;
  if (n < 5) line = "You have loved " + n + " pieces. Pick " + (5 - n) + " more to build your profile.";
  else if (n >= 15) line = "You have loved 15 pieces. That is the full palate for one reading.";
  else line = "You have loved " + n + " pieces. That is enough to read your palate.";
  $("tray-line").textContent = line;
  var btn = $("build-btn");
  btn.disabled = n < 5 || n > 15;
  btn.textContent = n < 5 ? ("Pick " + (5 - n) + " more") : "Read my palate";
  var cats = {};
  state.picks.forEach(function (id) {
    var item = state.catalog.find(function (x) { return x.id === id; });
    if (item) cats[item.category] = true;
  });
  $("nudge-line").textContent = (n >= 2 && Object.keys(cats).length < 2)
    ? "Your profile gets sharper when it crosses categories." : "";
  $("tray-chips").innerHTML = state.picks.map(function (id) {
    var item = state.catalog.find(function (x) { return x.id === id; });
    return item ? '<span class="tag tag-signal">' + esc(item.title) + "</span>" : "";
  }).join("");
  $("count-line").textContent = visibleItems().length + " PIECES · " + n + " LOVED";
}

function toggleLove(id) {
  var idx = state.picks.indexOf(id);
  if (idx !== -1) state.picks.splice(idx, 1);
  else {
    if (state.picks.length >= 15) return;
    state.picks.push(id);
  }
  renderGrid();
  renderTray();
}

function showView(id) {
  ["view-pick", "view-recs", "view-card"].forEach(function (v) {
    $(v).hidden = v !== id;
  });
  window.scrollTo(0, 0);
}

function topKey(obj) {
  var best = null, bestVal = -1;
  Object.keys(obj || {}).forEach(function (k) {
    if (obj[k] > bestVal || (obj[k] === bestVal && (best === null || k < best))) { best = k; bestVal = obj[k]; }
  });
  return best;
}

function recHTML(rec, num, lovedCount) {
  var item = rec.item;
  var exp = rec.explanation || {text: "", reasons: {themes: [], tags: []}};
  var chips = [];
  (exp.reasons.themes || []).forEach(function (t) {
    chips.push('<span class="tag tag-signal">' + esc((DISPLAY_NAMES[t] || t)) + "</span>");
  });
  (exp.reasons.tags || []).forEach(function (t) {
    chips.push('<span class="tag">' + esc((DISPLAY_NAMES[t] || t)) + "</span>");
  });
  var deeper = rec.kind === "stretch" ? '<span class="tag tag-signal deeper-cut">Deeper cut</span>' : "";
  var chipsHTML = exp.weak ? "" : '<div class="chip-row">' + chips.join("") + "</div>";
  return '<div class="rec-row reveal">'
    + '<div class="rec-num">' + String(num).padStart(2, "0") + "</div>"
    + '<div><p class="mono-sm muted">Pick Nº ' + String(num).padStart(2, "0") + " · " + esc(CAT_LABEL[item.category]) + (item.year ? " · " + esc(item.year) : "") + "</p>"
    + '<h4 class="rec-title">' + esc(item.title) + deeper + "</h4>"
    + '<p class="rec-meta">' + esc(item.creator) + "</p>"
    + '<p class="rec-desc">' + esc(item.description) + "</p>"
    + '<div class="curator-note"><p class="note-eyebrow">Why this, for you</p>'
    + '<p class="note-text">' + esc(exp.text) + "</p>"
    + '<p class="note-attrib mono-sm">Palate, from your ' + lovedCount + " loves</p></div>"
    + chipsHTML + "</div></div>";
}

function renderRecs() {
  var profile = state.profile;
  var theme = topKey(profile.theme_affinity);
  var themePhrase = theme ? (DISPLAY_NAMES[theme] || theme) : "several threads";
  $("recs-summary").textContent = "Built from " + profile.pick_count + " picks. Strongest thread: " + themePhrase + ".";
  var num = 0;
  var html = "";
  state.recs.recommendations.forEach(function (group) {
    html += '<div class="recs-group"><div class="recs-group-head"><h3>' + esc(CAT_LABEL[group.category]) + "</h3>"
      + '<span class="cat-tick tick-' + esc(group.category) + '" style="position:static"></span></div>';
    group.picks.forEach(function (rec) {
      num += 1;
      html += recHTML(rec, num, profile.pick_count);
    });
    html += "</div>";
  });
  $("recs-groups").innerHTML = html;
}

// renderCard(card, sharePath): builds the taste card markup.
// Duplicated by copy in card.js; keep the two in sync by hand.
function renderCard(card) {
  var monthNames = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  var now = new Date();
  var dateLabel = monthNames[now.getMonth()] + " " + now.getFullYear();
  var maxScore = Math.max.apply(null, card.fingerprint.map(function (e) { return e.score; }));
  var fpRows = card.fingerprint.map(function (e) {
    var top = e.score === maxScore ? " fp-fill-top" : "";
    return '<div class="fp-row"><div class="fp-label-row"><span class="fp-label">'
      + esc(e.label) + ' <small>' + esc(e.low_label) + " · " + esc(e.high_label) + '</small></span>'
      + '<span class="fp-value">' + e.score + '</span></div>'
      + '<div class="fp-track"><div class="fp-fill' + top + '" style="width:' + e.score + '%"></div></div></div>';
  }).join("");
  var signalRows = card.signals.slice(0, 6).map(function (s, i) {
    return '<div class="signal-row"><span class="signal-num">' + String(i + 1).padStart(2, "0") + '</span>'
      + '<div><p class="signal-title">' + esc(s.label) + '</p>'
      + '<p class="signal-line">' + esc(s.kind) + " · strength " + esc(s.score) + "</p></div></div>";
  }).join("");
  var cats = Object.keys(card.pick_summary.categories).filter(function (k) {
    return card.pick_summary.categories[k] > 0;
  }).length;
  var titles = card.pick_summary.titles.map(esc).join(" · ");
  return '<div class="taste-card"><div class="taste-card-inner">'
    + '<div class="card-head"><p class="eyebrow">Palate · Taste Card</p><span class="mono-sm card-date">' + dateLabel + "</span></div>"
    + '<div class="card-rule"></div>'
    + '<p class="arch-eyebrow">Your archetype</p>'
    + '<h2 class="arch-name">' + esc(card.archetype.name) + "</h2>"
    + '<div class="arch-rule"></div>'
    + '<p class="arch-tagline">' + esc(card.archetype.tagline) + "</p>"
    + '<p class="arch-desc body-md">' + esc(card.archetype.description) + "</p>"
    + '<p class="arch-count mono-sm">Read from ' + card.pick_summary.count + " loves · " + cats + " categories</p>"
    + '<div class="divider-ornament"><span class="line"></span>' + SEAL_SVG_ACCENT + '<span class="line"></span></div>'
    + '<div class="card-cols"><div><h3 class="col-head">Top signals</h3>' + signalRows
    + '<p class="picked-titles body-sm">From: ' + titles + "</p></div>"
    + '<div><h3 class="col-head">Taste fingerprint</h3>' + fpRows
    + '<p class="fp-caption caption">Scores show how strongly each signal runs through your loves, out of 100.</p></div></div>'
    + '<div class="card-foot"><span class="mono-sm">Palate · A taste engine</span><span class="seal seal-sm">' + SEAL_SVG + "</span></div>"
    + "</div></div>";
}

function postJSON(path, picks) {
  return fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({picks: picks})
  }).then(function (res) {
    return res.json().then(function (data) {
      if (!res.ok) throw new Error((data.error && data.error.message) || "Request failed");
      return data;
    });
  });
}

function buildProfile() {
  var picks = state.picks.slice();
  postJSON("/api/profile", picks).then(function (profile) {
    state.profile = profile;
    return postJSON("/api/recommendations", picks);
  }).then(function (recs) {
    state.recs = recs;
    try {
      localStorage.setItem("palate.picks", JSON.stringify(picks));
      localStorage.setItem("palate.profile", JSON.stringify(state.profile));
      localStorage.setItem("palate.recs", JSON.stringify(recs));
    } catch (e) { /* storage may be unavailable */ }
    renderRecs();
    showView("view-recs");
  }).catch(function (err) {
    $("tray-line").textContent = "Something went wrong: " + err.message;
  });
}

function showCard() {
  postJSON("/api/card", state.picks).then(function (card) {
    state.card = card;
    $("card-slot").innerHTML = renderCard(card);
    $("share-field").value = window.location.origin + card.share_path;
    showView("view-card");
  }).catch(function (err) {
    window.alert("Something went wrong: " + err.message);
  });
}

function startOver() {
  state.picks = [];
  state.profile = null;
  state.recs = null;
  try {
    localStorage.removeItem("palate.picks");
    localStorage.removeItem("palate.profile");
    localStorage.removeItem("palate.recs");
  } catch (e) { /* ignore */ }
  renderGrid();
  renderTray();
  showView("view-pick");
}

function init() {
  fetch("/api/catalog").then(function (res) { return res.json(); }).then(function (data) {
    state.catalog = data.items;
    state.catalog.forEach(function (item, i) { state.exhibit[item.id] = i + 1; });
    // Restore a previous session if one exists.
    try {
      var saved = JSON.parse(localStorage.getItem("palate.picks") || "null");
      if (saved && saved.length) {
        state.picks = saved.filter(function (id) { return state.exhibit[id]; });
        if (state.picks.length) {
          $("resume-line").hidden = false;
          $("resume-line").textContent = "Welcome back. Continuing with your " + state.picks.length + " picks from last time.";
        }
      }
    } catch (e) { /* ignore */ }
    renderGrid();
    renderTray();
  });

  document.addEventListener("click", function (ev) {
    var btn = ev.target.closest("[data-love]");
    if (btn) toggleLove(btn.getAttribute("data-love"));
  });
  $("search-input").addEventListener("input", function (ev) {
    state.query = ev.target.value;
    $("search-clear").hidden = !state.query;
    renderGrid();
  });
  $("search-clear").addEventListener("click", function () {
    state.query = "";
    $("search-input").value = "";
    $("search-clear").hidden = true;
    renderGrid();
  });
  document.querySelectorAll(".filter").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.querySelectorAll(".filter").forEach(function (b) { b.classList.remove("is-active"); });
      btn.classList.add("is-active");
      state.filter = btn.getAttribute("data-filter");
      renderGrid();
    });
  });
  $("clear-filters").addEventListener("click", function () {
    state.query = "";
    state.filter = "all";
    $("search-input").value = "";
    document.querySelectorAll(".filter").forEach(function (b) {
      b.classList.toggle("is-active", b.getAttribute("data-filter") === "all");
    });
    renderGrid();
  });
  $("build-btn").addEventListener("click", buildProfile);
  $("see-card-btn").addEventListener("click", showCard);
  $("start-over-btn").addEventListener("click", startOver);
  $("start-over-btn-2").addEventListener("click", startOver);
  $("print-btn").addEventListener("click", function () { window.print(); });
  $("copy-link-btn").addEventListener("click", function () {
    var field = $("share-field");
    var done = function () { $("copy-confirm").hidden = false; };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(field.value).then(done, function () {
        field.select();
        document.execCommand("copy");
        done();
      });
    } else {
      field.select();
      document.execCommand("copy");
      done();
    }
  });
}

document.addEventListener("DOMContentLoaded", init);
