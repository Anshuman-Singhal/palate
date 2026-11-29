// Palate standalone card page. Parses the p query parameter, calls
// POST /api/card, and renders the taste card. No local storage writes.
// The card rendering function renderCard() is duplicated by copy from
// app.js (see the note there), a deliberate no build step tradeoff.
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

// renderCard(card, sharePath): builds the taste card markup.
// Duplicated by copy from app.js; keep the two in sync by hand.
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

function init() {
  var slot = document.getElementById("card-slot");
  var status = document.getElementById("card-status");
  var params = new URLSearchParams(window.location.search);
  var p = params.get("p");
  if (!p) {
    status.textContent = "This card link is missing its picks. Start from the catalog and love a few pieces first.";
    return;
  }
  var picks = p.split(",").map(function (s) { return s.trim(); }).filter(Boolean);
  fetch("/api/card", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({picks: picks})
  }).then(function (res) {
    return res.json().then(function (data) {
      if (!res.ok) throw new Error((data.error && data.error.message) || "Request failed");
      return data;
    });
  }).then(function (card) {
    slot.innerHTML = renderCard(card);
    status.textContent = "";
  }).catch(function (err) {
    status.textContent = "This card could not be read: " + err.message;
  });
}

document.addEventListener("DOMContentLoaded", init);
