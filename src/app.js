"use strict";
const el = (id) => document.getElementById(id);
const escapeText = (value) =>
  value == null
    ? "Unavailable"
    : String(value).replace(
        /[&<>"']/g,
        (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
      );
const code = (t) => (t === "NYA" ? "NYY" : "BOS");
const short = (t) => (t === "NYA" ? "Yankees" : "Red Sox");
const views = { box: "Box score", lineups: "Lineups", form: "Prior form", sources: "Sources" };
const positions = ["", "P", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF", "DH"];
const revision = document.querySelector('meta[name="revision"]').content;
const latest = archive.events.at(-1);
const day = (d, long = false) =>
  new Date(d + "T12:00:00Z").toLocaleDateString("en-US", {
    timeZone: "UTC",
    day: "numeric",
    month: long ? "long" : "short",
    ...(long ? { year: "numeric" } : {}),
  });
const href = (e, view) => "#" + e.id + "/" + view;
const selected = (yes) => (yes ? ' aria-current="page"' : "");
const pair = (e) => e.observed.teams;
const result = (e) =>
  pair(e)
    .map((t) => code(t.team) + " " + t.runs)
    .join(" at ");
const label = (e) => day(e.day, true) + ", " + result(e);
const description = (e) => label(e) + ", final";
const format = (n) => (n == null ? "Unavailable" : n.toLocaleString("en-US"));
const stat = (key, val) => "<div><dt>" + key + "</dt><dd>" + val + "</dd></div>";
const join = (rows) => rows.join("");
const h2 = (title, extra = "") => '<div class="heading"><h2>' + title + "</h2>" + extra + "</div>";
const note = (s) => '<p class="note">' + s + "</p>";
const anchor = (url, title) => '<a href="' + url + '">' + title + "</a>";
function schedule(e, view) {
  const games = archive.events.filter((g) => g.season === e.season).reverse();
  const idx = games.indexOf(e);
  const counts = { BOS: 0, NYA: 0 };
  for (const g of games) {
    const [a, b] = pair(g);
    counts[a.runs > b.runs ? a.team : b.team]++;
  }
  const series = counts.BOS > counts.NYA ? "Boston" : "New York";
  const wins = Math.max(counts.BOS, counts.NYA);
  const summary = series + " won " + wins + "–" + (games.length - wins);
  el("years").innerHTML = join(
    Object.keys(archive.sources).map((y) => {
      const g = archive.events.findLast((v) => String(v.season) === y);
      return (
        '<a data-focus="year-' +
        y +
        '" href="' +
        href(g, view) +
        '"' +
        selected(g.season === e.season) +
        ">" +
        y +
        "</a>"
      );
    }),
  );
  el("log").innerHTML =
    '<div class="series"><h2>Full season</h2><span>' +
    summary +
    "</span></div>" +
    '<div class="cols labels"><span>Date</span><span>Road</span><span>Home</span></div>' +
    join(
      games.map((g) => {
        const [a, b] = pair(g);
        const cell = (t, other) =>
          '<span class="' +
          (t.runs > other.runs ? "won" : "") +
          '">' +
          code(t.team) +
          " <b>" +
          t.runs +
          "</b></span>";
        return (
          '<a class="cols meet" data-focus="game-' +
          g.id +
          '" href="' +
          href(g, view) +
          '" aria-label="' +
          description(g) +
          '"' +
          selected(g === e) +
          '><time datetime="' +
          g.day +
          '">' +
          day(g.day) +
          "</time>" +
          cell(a, b) +
          cell(b, a) +
          "</a>"
        );
      }),
    );
  const move = (target, name, icon) =>
    target
      ? '<a href="' +
        href(target, view) +
        '" aria-label="' +
        name +
        ' game" data-focus="' +
        name +
        '">' +
        icon +
        "</a>"
      : '<span aria-hidden="true">' + icon + "</span>";
  el("picker").innerHTML =
    '<div class="series"><h2>Full season</h2><span>' +
    summary +
    '</span></div><div class="selector">' +
    move(games[idx + 1], "Earlier", "‹") +
    '<select id="choose" data-focus="choose" aria-label="Select a game">' +
    join(
      games.map(
        (g) =>
          '<option value="' +
          href(g, view) +
          '"' +
          (g === e ? " selected" : "") +
          ">" +
          day(g.day) +
          " · " +
          result(g) +
          "</option>",
      ),
    ) +
    "</select>" +
    move(games[idx - 1], "Later", "›") +
    "</div>";
  el("choose").addEventListener("change", (event) => {
    location.hash = event.target.value;
  });
}
function scoreboard(e, view) {
  const o = e.observed;
  const [a, b] = pair(e);
  const club = (t, where) =>
    '<div class="club"><span>' +
    where +
    "</span><b>" +
    short(t.team) +
    "</b><small>" +
    archive.clubs[t.team] +
    "</small></div>";
  const n = a.line.length;
  el("score").innerHTML =
    '<div class="mast"><p>' +
    day(e.day, true) +
    " &nbsp; · &nbsp; " +
    escapeText(o.gameType) +
    ' game</p><div class="sides">' +
    club(a, "Away") +
    '<div class="tally"><div><b>' +
    a.runs +
    "</b><i>–</i><b>" +
    b.runs +
    "</b></div><span>Final" +
    (n !== 9 ? " / " + n : "") +
    "</span></div>" +
    club(b, "Home") +
    "</div>" +
    '<p class="park">' +
    archive.venues[o.park].replace(" II", "") +
    " &nbsp; · &nbsp; " +
    (o.minutes == null
      ? "Duration unavailable"
      : Math.floor(o.minutes / 60) + "h " + String(o.minutes % 60).padStart(2, "0") + "m") +
    "</p></div>";
  el("views").innerHTML = join(
    Object.entries(views).map(
      ([k, v]) =>
        '<a data-focus="' +
        k +
        '" href="' +
        href(e, k) +
        '"' +
        selected(view === k) +
        ">" +
        v +
        "</a>",
    ),
  );
}
function teamPair(e, fn) {
  return (
    '<div class="twins">' +
    join(
      pair(e).map(
        (t, i) => "<section><h3>" + archive.clubs[t.team] + "</h3>" + fn(t, i) + "</section>",
      ),
    ) +
    "</div>"
  );
}
function box(e) {
  const o = e.observed;
  const [a, b] = pair(e);
  const cell = (t) =>
    '<tr><th scope="row">' +
    code(t.team) +
    "</th>" +
    join(t.line.map((x) => "<td" + (x ? ' class="scored"' : "") + ">" + (x ?? "x") + "</td>")) +
    '<td class="runs">' +
    t.runs +
    "</td><td>" +
    format(t.hits) +
    "</td><td>" +
    format(t.errors) +
    "</td></tr>";
  const headers = a.line.map((_, i) => i + 1).concat(["R", "H", "E"]);
  return (
    h2("Line score", '<span class="dim">' + a.line.length + " innings</span>") +
    '<table class="innings"><caption class="sr">Runs by inning, final runs, hits and errors</caption><thead><tr><th scope="col">Club</th>' +
    join(headers.map((h) => '<th scope="col">' + h + "</th>")) +
    "</tr></thead><tbody>" +
    cell(a) +
    cell(b) +
    "</tbody></table>" +
    '<p class="key">R · Runs &nbsp; H · Hits &nbsp; E · Errors' +
    (b.line.includes(null) ? " &nbsp; x · Did not bat" : "") +
    "</p>" +
    h2("Game details") +
    teamPair(
      e,
      (t) =>
        "<dl>" +
        stat("Starter", escapeText(t.starter[1])) +
        stat("Manager", escapeText(t.manager[1])) +
        stat("Home runs", format(t.homers)) +
        stat("Walks", format(t.walks)) +
        stat("Strikeouts", format(t.strikeouts)) +
        "</dl>",
    ) +
    '<dl class="facts">' +
    stat("Plate umpire", escapeText(o.plate[1])) +
    stat("Attendance", format(o.attendance)) +
    stat("First pitch", "Time unavailable") +
    "</dl>"
  );
}
function lineups(e) {
  return (
    h2("Starting lineups") +
    note(
      "These are the recorded batting orders. The logs do not say when the teams announced them.",
    ) +
    teamPair(
      e,
      (t) =>
        "<ol>" +
        join(
          t.order.map(
            (p, i) =>
              '<li><span aria-hidden="true">' +
              (i + 1) +
              "</span><b>" +
              escapeText(p[1]) +
              "</b><span>" +
              escapeText(positions[p[2]]) +
              "</span></li>",
          ),
        ) +
        "</ol><dl>" +
        stat("Starter", escapeText(t.starter[1])) +
        stat("Manager", escapeText(t.manager[1])) +
        "</dl>",
    )
  );
}
function form(e) {
  return (
    h2("Prior form") +
    '<p class="cutoff">Results through ' +
    day(e.cutoff, true) +
    "</p>" +
    note(
      "This reconstruction uses completed games through two calendar days before the matchup. It excludes the previous day, the game shown above and every game on its date.",
    ) +
    teamPair(e, (_, i) => {
      const h = e.history[i];
      const met = h.vsWins + h.vsLosses > 0;
      return (
        "<dl>" +
        stat("Season W–L", h.wins + "–" + h.losses) +
        stat("Against rival", met ? h.vsWins + "–" + h.vsLosses : "No meetings") +
        stat("Prior lineup overlap", h.shared == null ? "Unavailable" : h.shared + " of 9") +
        "</dl>" +
        '<p class="recent">Last ' +
        h.form.length +
        ' · oldest first</p><div class="streak">' +
        join([...h.form].map((v) => '<span class="' + v + '">' + v + "</span>")) +
        "</div>"
      );
    }) +
    note(
      "W means win and L means loss. Lineup overlap counts players in both of the two most recent eligible starting orders, regardless of batting slot. A suspended game enters the record only after completion.",
    ) +
    note(
      "These are same-season historical summaries. The source lacks original publication times, so they cannot certify what was known before first pitch. No win probabilities are issued.",
    )
  );
}
function sources(e) {
  const o = e.observed;
  const s = archive.sources[e.season];
  return (
    h2("Source record") +
    note(
      "All 13 regular-season meetings in each of 2024 and 2025 come from the Retrosheet game logs. Box scores, starters, managers, umpires and lineups describe observed games. Exact start times, weather forecasts, injuries and pregame announcements are unavailable.",
    ) +
    '<dl class="source">' +
    stat("Game ID", e.id) +
    stat(
      "Game log",
      anchor(s.url, "Retrosheet " + e.season + " ZIP") + " · " + format(s.bytes) + " bytes",
    ) +
    stat("Park", o.park + " · " + archive.venues[o.park]) +
    stat("Retrieved UTC", s.retrieved.replace("T", " ").split(".")[0]) +
    stat("Last modified", s.modified) +
    stat("ZIP SHA-256", s.sha256) +
    stat("Archive version", archive.version) +
    stat("Archive fingerprint", revision) +
    "</dl>" +
    note(
      "NYY displays Retrosheet club NYA. The ID retains competition, season, regular-season phase, original date, home and visiting clubs, and game number. Later source corrections may change results.",
    ) +
    '<p class="references">' +
    anchor("https://www.retrosheet.org/gamelogs/index.html", "Game logs") +
    anchor("https://www.retrosheet.org/gamelogs/glfields.txt", "Field guide") +
    anchor(
      o.park === "BOS07"
        ? "https://www.retrosheet.org/boxesetc/B/PK_BOS07.htm"
        : "https://www.retrosheet.org/boxesetc/N/PK_NYC21.htm",
      "Ballpark",
    ) +
    anchor("https://www.retrosheet.org/notice.txt", "Usage terms") +
    "</p>"
  );
}
function render() {
  const previous = document.activeElement;
  const focus = previous.dataset.focus;
  // History can remove an outbound source link or replace the active detail link.
  const restoreDetail =
    el("detail").contains(previous) ||
    el("views").contains(previous) ||
    el("error").contains(previous);

  const path =
    (["#notice", "#content", "#views"].includes(location.hash) ? "" : location.hash.slice(1)) ||
    href(latest, "box").slice(1);
  const [id, view] = path.split("/");
  const e = archive.events.find((g) => g.id === id);
  const valid = !!e && Object.hasOwn(views, view) && path === id + "/" + view;
  el("error").hidden = valid;
  document.querySelectorAll(".skip").forEach((link) => {
    link.hidden = !valid;
  });
  el("layout").hidden = !valid;
  if (!valid) {
    el("years").replaceChildren();
    document.title = "Game unavailable · Diamond";
    el("status").textContent = "Game or view unavailable";
    for (const id of ["score", "detail", "log", "picker", "views"]) el(id).replaceChildren();
    el("error").querySelector("a").focus();
    return;
  }
  schedule(e, view);
  scoreboard(e, view);
  el("detail").innerHTML = { box, lineups, form, sources }[view](e);
  document.title = label(e) + " · " + views[view] + " · Diamond";
  el("status").textContent = description(e) + ". " + views[view] + ".";
  el("revision").textContent = "Archive " + revision.slice(0, 12);
  if (restoreDetail) {
    focusDetail();
  } else if (focus) {
    const next = [...document.querySelectorAll("[data-focus]")].find(
      (x) => x.dataset.focus === focus && x.getClientRects().length,
    );
    (
      next ||
      (el("choose").getClientRects().length
        ? el("choose")
        : el("log").querySelector("[aria-current]"))
    ).focus();
  }
}
function focusDetail() {
  el("views").querySelector("[aria-current]").focus();
}
document.querySelectorAll(".skip").forEach((link) =>
  link.addEventListener("click", (event) => {
    event.preventDefault();
    if (link.hash === "#views") focusDetail();
    else el("content").focus();
  }),
);
document.querySelector(".credit-link").addEventListener("click", (event) => {
  event.preventDefault();
  el("notice").focus();
});
window.addEventListener("hashchange", render);
render();
