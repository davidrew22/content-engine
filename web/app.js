"use strict";
const $ = (s) => document.querySelector(s);
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (x) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        x
      ],
  );
const creators = (n) => n + " creator" + (n === 1 ? "" : "s");
const num = (n) => Number(n).toLocaleString("en-US"),
  pct = (n) => Math.round(n * 100) + "%";
const icons = {
  plus: "M12 5v14M5 12h14",
  menu: "M3 6h18M3 12h18M3 18h18",
  close: "M5 5l14 14M5 19 19 5",
  sliders: "M3 7h5m4 0h9M3 17h9m4 0h5M8 4v6h4V4zM12 14v6h4v-6z",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  link: "M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2",
  scan: "M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M3 12h18",
  plug: "M8 3v5m8-5v5M5 8h14v3a7 7 0 0 1-14 0zM12 18v4",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3q-1 0-1 2m0 3v.1",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  spark: "M10 3Q9 12 2 13q7 1 8 9 1-8 8-9-7-1-8-10M19 2v6m-3-3h6",
  people:
    "M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M17 4q6 3 0 7m1 4q4 1 4 6",
  video: "M3 4h18v16H3zM10 9l5 3-5 3z",
  clock: "M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l4 2",
  up: "M3 18l7-8 4 4 7-9m-7 0h7v7",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  chev: "M9 5l7 7-7 7",
  layers: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
  target: "M21 12a9 9 0 1 1-9-9M17 12a5 5 0 1 1-5-5M12 12l9-9m-5 1v4h4",
  star: "M12 3l3 6 6 1-4.5 4.5 1 6-5.5-3-5.5 3 1-6L3 10l6-1z",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v6m0-10v.5",
};
const icon = (k, n = 17) =>
  '<svg aria-hidden="true" width="' +
  n +
  '" height="' +
  n +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  icons[k] +
  '"/></svg>';
const logo = (p) =>
  '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24">' +
  {
    YouTube:
      '<rect x="1" y="4.5" width="22" height="15" rx="5" fill="#f32028"/><path d="M10 8.5v7l6-3.5Z" fill="white"/>',
    TikTok:
      '<path d="M13 3h4a6 6 0 0 0 5 5v4q-3 0-5-2v6a7 7 0 1 1-8-7v4a3 3 0 1 0 4 3z" fill="#101216" stroke="#23c8cc" stroke-width=".65"/>',
    Instagram:
      '<rect x="2" y="2" width="20" height="20" rx="6" fill="#da3980"/><rect x="5" y="5" width="14" height="14" rx="4" fill="none" stroke="white" stroke-width="1.8"/><circle cx="12" cy="12" r="3.3" fill="none" stroke="white" stroke-width="1.7"/><circle cx="16.5" cy="7.8" r="1" fill="white"/>',
  }[p] +
  "</svg>";
const avatar = (j, mini = false) =>
  '<span class="avatar ' +
  (mini ? "mini" : "") +
  '">' +
  (j.id === "scorcery" || j.name === "Scorcery"
    ? '<svg width="33" height="33" viewBox="0 0 32 32"><path fill="#7350b5" d="M3 25l6-5 4-14 11-3-5 7 5 10 6 5-5 3H7z"/><path fill="#362565" d="M3 25q12 3 27 0l-5 4H8zM9 20l1-4q6 3 12 0l2 5q-9 3-15-1"/><path fill="#ffe589" d="m15 12 1-4 1 4 3 1-3 1-1 3-1-3-3-1zm1 6h4v4h-4zM5 6h2v6H5zm-2 2h6v2H3z"/></svg>'
    : esc(j.name[0]?.toUpperCase())) +
  "</span>";
const platforms = ["YouTube", "TikTok", "Instagram"],
  pages = ["Overview", "Opportunities", "Creators", "Post library", "History", "100K+ Outliers"];
const colors = ["#81c759", "#9882ed", "#ffad62", "#58b4cd", "#f58b9b"];
const badges = ["#eaf7dd", "#efeafa", "#fff1d9", "#e1f3fb", "#fce9ef"];
const glyph = (i, k) =>
  '<span class="badge" style="color:' +
  ["#477e28", "#7451b0", "#aa682b", "#34779c", "#bc4565"][i % 5] +
  ";background:" +
  badges[i % 5] +
  '">' +
  icon(k || ["layers", "star", "link", "spark", "target"][i % 5]) +
  "</span>";
let historyData = [],
  job = null,
  view = location.hash.endsWith("/outliers") ? 5 : 0,
  filter = location.hash.endsWith("/instagram/outliers") ? "Instagram" : "All",
  picksOnly = location.hash.endsWith("/picks/outliers"),
  repeatOnly = false,
  bridge = false,
  bridgeVersion = "",
  folder = "",
  timer,
  offset = 0,
  needle = "",
  ranked = [],
  config = { cap: 25000, floor: 10000, multiple: 3, topic: "", platforms, target: 0, continuous: false },
  selected = location.hash.slice(1).split("/")[0];
const launched = new Set();
const dispatches = new Map();
const batchId = (j, s) => j.target ? j.id + "-" + s.cursor + "-" + s.attempt : j.id;
const resumable = (j) => j.target && Object.values(j.sources)
  .some((s) => ["Paused", "Interrupted", "Stopped", "Connect"].includes(s.state));
const active = (j) =>
  j &&
  Object.values(j.sources).some((x) =>
    ["Searching", "Waiting", "Reading page"].includes(x.state),
  );
const fmtDate = (s) =>
  new Date(s).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
const toast = (s) => {
  $("#toast").textContent = s;
  clearTimeout(timer);
  timer = setTimeout(() => ($("#toast").textContent = ""), 3600);
};
async function api(path, body) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => null))?.error || "Could not load this scan.",
    );
  return r.json();
}
const post = (data) =>
  window.postMessage({ source: "scout-dashboard", ...data }, location.origin);
function supportsSeen() {
  const [major, minor] = bridgeVersion.split(".").map(Number);
  return major > 1 || (major === 1 && minor >= 1);
}
function trackBatch(job, platform, s, release) {
  const id = batchId(job, s);
  const batch = { id, platform, jobId: job.id, cursor: s.cursor,
    attempt: s.attempt, release, pending: Promise.resolve() };
  dispatches.set(id + platform, batch);
  return batch;
}
function launch(job = historyData.find((x) => x.active)) {
  // A different tab may have stopped or paused this scan.
  for (const [key, batch] of dispatches) {
    const source = job?.sources[batch.platform];
    if (!source || source.ready || !["Waiting", "Searching"].includes(source.state) ||
        batchId(job, source) !== batch.id) {
      post({type: "stop", id: batch.id, platform: batch.platform});
      dispatches.delete(key);
      batch.release?.();
    }
  }
  if (!bridge || !job) return;
  for (const platform of ["TikTok", "Instagram"]) {
    const s = job.sources[platform];
    if (s?.state !== "Waiting") continue;
    const queries = job.target ? [s.query] : job.queries;
    if (!queries?.[0]) continue;
    const id = batchId(job, s), key = id + platform;
    if (launched.has(key)) continue;
    launched.add(key);
    const run = (release) => {
      const batch = trackBatch(job, platform, s, release);
      const request = { type: "start", platform, id, queries, cap: job.cap };
      if (!job.target || !supportsSeen()) return post(request);
      api("seen/" + job.id + "/" + platform).then(({seen}) => {
        if (dispatches.get(key) !== batch) return;
        if (!Array.isArray(seen)) throw Error("Could not load scanned accounts.");
        post({ ...request, bulk: true, seen });
      }).catch((err) => {
        if (dispatches.get(key) !== batch) return;
        dispatches.delete(key);
        launched.delete(key);
        release?.();
        toast(err.message);
      });
    };
    // Keep two open dashboard tabs from starting the same research windows.
    if (job.target && navigator.locks) {
      navigator.locks.request("scout-" + key, {ifAvailable: true}, (lock) => {
        if (!lock) {
          launched.delete(key);
          return;
        }
        return new Promise(run);
      }).catch(() => launched.delete(key));
    } else {
      run();
    }
  }
}
window.addEventListener("message", async (e) => {
  const d = e.data;
  if (
    e.source !== window ||
    e.origin !== location.origin ||
    d?.source !== "scout-extension"
  )
    return;
  if (d.type === "ready") {
    bridge = true;
    bridgeVersion = d.version || "1.0.0";
    $("#signal").classList.add("ready");
    launch();
    if ($(".bulk-status") && job?.target) $(".bulk-status").outerHTML = status();
    return;
  }
  const key = d.id + d.platform;
  let batch = dispatches.get(key);
  // Chrome can keep a running worker alive across a dashboard reload.
  if (!batch && ["TikTok", "Instagram"].includes(d.platform)) {
    const running = historyData.find((x) => x.active);
    const source = running?.sources[d.platform];
    if (source?.state === "Searching" && !source.ready &&
        batchId(running, source) === d.id && !launched.has(key)) {
      launched.add(key);
      batch = trackBatch(running, d.platform, source);
    }
  }
  if (!batch) return;
  batch.pending = batch.pending.then(async () => {
    if (!dispatches.has(key)) return;
    await api("social", {
      id: batch.jobId,
      cursor: batch.cursor,
      attempt: batch.attempt,
      platform: d.platform,
      progress: d.progress,
      profiles: d.profiles,
      message: d.message,
    });
    if (!d.progress) {
      dispatches.delete(key);
      batch.release?.();
    }
    await refresh();
  }).catch((err) => {
    toast(err.message);
  });
});
function navigate(i) {
  if (i === 5 && view !== 5) picksOnly = isScorcery(job);
  view = i;
  if (selected) history.replaceState(null, "", "#" + selected + (i === 5 ? (picksOnly ? "/picks/outliers" : "/outliers") : ""));
  offset = 0;
  needle = "";
  $("#side").classList.remove("open");
  render();
  if (view === 5) refresh();
  window.scrollTo(0, 0);
}
async function select(id) {
  selected = id;
  location.hash = id;
  filter = "All";
  job = null;
  view = 0;
  offset = 0;
  needle = "";
  $("#side").classList.remove("open");
  await refresh();
  window.scrollTo(0, 0);
}
let revision = 0;
let frameService = false, requestedFrames = "";
let dateRefresh;
let loadingReport = "";
let waiting = false, waitRetry = 0, offline = false, forceReport = "";
const monitoredJob = () => historyData.find((x) => x.active) ||
  historyData.find((x) => x.id === selected && x.continuous);
function waitForUpdate() {
  const current = monitoredJob();
  if (waiting || !current?.target || Date.now() < waitRetry) return;
  // A held HTTP request can wake a background tab when a cooldown ends.
  waiting = true;
  api("wait/" + current.id + "/" + current.version).then(() => {
    waiting = false;
    refresh();
  }, () => {
    waiting = false;
    waitRetry = Date.now() + 10000;
  });
}
async function refresh(force = false) {
  if (force) forceReport = selected;
  const rev = ++revision;
  try {
    const h = await api("history");
    if (rev !== revision) return;
    frameService = Boolean(h.frames);
    if (offline) $("#message").textContent = "";
    offline = false;
    folder = h.extension;
    const previous = historyData.find((x) => x.id === selected);
    historyData = h.jobs;
    launch();
    const current =
      historyData.find((x) => x.id === selected) || historyData[0];
    if (!selected && current) selected = current.id;
    force = Boolean(forceReport && forceReport === selected);
    forceReport = "";
    waitForUpdate();
    $("#submit").disabled = historyData.some((x) => x.active);
    // Summary polling is inexpensive even when a full report has 100k rows.
    const newOutliers = view === 5 && (current?.count !== job?.rows.length ||
      (current?.datedVersion || 0) !== (job?.datedVersion || 0));
    if (!force && !newOutliers &&
        current?.target && current.active && job?.id === current.id &&
        current.name === job.name && (job.rows.length || !current.count)) {
      if (previous?.version === current.version) return;
      if (view === 4) render();
      else if ($(".bulk-status")) $(".bulk-status").outerHTML = status();
      else render();
      $("#history").innerHTML = historyList();
      return;
    }
    if (
      current &&
      (force || !job || job.id !== current.id || job.version !== current.version)
    ) {
      selected = current.id;
      if (loadingReport === selected) return;
      loadingReport = selected;
      try {
        const j = await api("jobs/" + selected);
        if (j.id !== selected) return;
        // Older collectors can receive date updates directly in their inventory.
        if (current.target && current.active && current.datedVersion === undefined &&
            (!job || job.rows.length !== j.rows.length)) {
          clearTimeout(dateRefresh);
          dateRefresh = setTimeout(() => {
            if (selected === j.id && view === 5) refresh(true);
          }, 45000);
        }
        job = j;
      } finally {
        if (loadingReport === current.id) loadingReport = "";
      }
      launch();
      render();
    } else if (!job || view === 4) render();
  } catch (e) {
    offline = true;
    $("#message").textContent = e.message;
  }
}
function scope(arr) {
  return (arr || []).filter((x) => filter === "All" || filter === x.platform);
}
function score(x) {
  return (
    (((100 * (x.hits + 0.25)) / (x.posts + 4)) *
      Math.log2(1 + x.hits) *
      (1 + Math.min(x.repeat_creators, 3) * 0.25)) /
    (1 + x.share)
  );
}
function patterns() {
  return scope(job.patterns)
    .filter((x) => x.dimension === "format")
    .sort((a, b) => score(b) - score(a) || b.median_views - a.median_views);
}
function historyList() {
  return (
    historyData
      .map(
        (x) =>
          '<button data-job="' +
          x.id +
          '" class="' +
          (selected === x.id ? "current" : "") +
          '">' +
          avatar(x, true) +
          "<span><b>" +
          esc(x.name) +
          "</b><em>" +
          (x.id === "scorcery"
            ? "Saved example"
            : x.active
              ? (x.target ? num(x.count) + " · Collecting" : "Scanning…")
              : num(x.count) + " posts") +
          "</em></span></button>",
      )
      .slice(0, 6)
      .join("") || "<p>No scans yet</p>"
  );
}
function bulkStatus(snapshot) {
  const sources = Object.entries(snapshot.sources);
  const canResume = resumable(snapshot);
  const collecting = active(snapshot);
  const target = snapshot.target;
  const recovery = Boolean(snapshot.continuous);
  const cards = sources.map(([platform, s]) => {
    const count = s.count || 0;
    const retry = s.state === "Searching" && s.ready > 0
      ? new Date(s.ready * 1000).toLocaleString(undefined, {
          month: "short", day: "numeric", hour: "numeric", minute: "2-digit", second: "2-digit",
        })
      : "";
    return '<div class="source-progress"><div class="between"><b class="flex">' +
      logo(platform) + platform + '</b><span class="tag ' +
      (count >= target ? "good" : "alert") + '">' + esc(s.state) + '</span></div>' +
      '<strong>' + num(count) + '</strong> / ' + num(target) + ' videos' +
      '<progress aria-label="' + platform + ' videos" value="' + Math.min(count, target) +
      '" max="' + target + '"></progress><b>' + num(s.accounts || 0) + ' accounts</b>' +
      (s.query && ["Searching", "Waiting"].includes(s.state) ? '<p>' + esc(s.query) + '</p>' : '') +
      '<p>' + esc(s.detail) + '</p>' +
      (retry ? '<p class="retry">Next attempt · ' + esc(retry) + '</p>' : '') +
      '</div>';
  }).join("");
  return '<section class="status bulk-status"><div class="between"><h3>Large scan · ' +
    num(sources.reduce((n, [, s]) => n + (s.count || 0), 0)) + ' unique videos</h3><div class="flex">' +
    (collecting ? '<button data-stop>Pause scan</button>' : '') +
    (canResume ? '<button class="primary" data-resume>Resume paused sources</button>' : '') +
    '<button data-connect>Connections</button></div></div>' +
    (collecting || canResume ?
      '<div class="recovery"><button type="button" aria-pressed="' + recovery +
      '" data-continuous="' + !recovery + '">Continuous mode · ' + (recovery ? "On" : "Off") +
      '</button><p>' + (recovery ? "Temporary interruptions retry automatically." :
        "Turn on automatic recovery for temporary interruptions.") +
      " Keep this computer awake and this tab open in desktop Chrome for TikTok and Instagram. Sign-in or verification may need your attention." +
      (recovery && collecting && bridgeVersion === "1.0.1" &&
        sources.some(([platform]) => platform !== "YouTube")
        ? ' <span>For faster batches, optionally reload Format Scout in Chrome Extensions between searches and refresh this dashboard to use version 1.1.0.</span>'
        : "") + "</p></div>" : "") +
    '<div class="source-grid">' +
    cards + '</div>' +
    (collecting ? '<div class="between"><p>Report snapshot · ' + num(job.rows.length) +
      ' videos.</p>' +
      '<button class="outline" data-refresh>Refresh report</button></div>' : '') +
    '</section>';
}
function status() {
  if (!job || job.id === "scorcery") return "";
  if (job.target) return bulkStatus(historyData.find((x) => x.id === job.id) || job);
  return (
    '<div class="status"><div class="between"><div class="flex">' +
    Object.entries(job.sources)
      .map(
        ([p, x]) =>
          '<span class="tag ' +
          (x.state === "Complete" ? "good" : "alert") +
          '">' +
          logo(p) +
          p +
          " · " +
          esc(x.state) +
          "</span>",
      )
      .join("") +
    "</div>" +
    (active(job)
      ? "<button data-stop>Stop scan</button>"
      : "<button data-connect>Connections</button>") +
    "</div>" +
    Object.entries(job.sources)
      .map(([p, x]) => "<p>" + p + " · " + esc(x.detail) + "</p>")
      .join("") +
    (job.queries.length
      ? "<p>Searches · " + esc(job.queries.join(" / ")) + "</p>"
      : "") +
    "</div>"
  );
}
function render() {
  $("#nav").innerHTML = [0,5,1,2,3,4]
    .map(
      (i) =>
        '<button data-view="' +
        i +
        '" class="' +
        (view === i ? "active" : "") +
        '">' +
        icon(["grid", "spark", "people", "video", "clock","up"][i]) +
        pages[i] +
        "</button>",
    )
    .join("");
  $("#crumb").textContent = pages[view];
  $("#history").innerHTML = historyList();
  $("#export").disabled = !job?.rows.length || view === 4;
  const res = $("#result");
  if (view === 4) {
    res.innerHTML =
      '<section class="card" style="margin-top:22px"><div class="tabletop"><h2>Scan history</h2></div>' +
      table(
        ["App", "Scanned", "Posts", "Status", ""],
        historyData.map(
          (x) =>
            '<tr><td><button data-job="' +
            x.id +
            '">' +
            avatar(x, true) +
            esc(x.name) +
            "</button></td><td>" +
            fmtDate(x.created) +
            "</td><td>" +
            num(x.count) +
            "</td><td>" +
            (x.active
              ? "Running"
              : resumable(x)
                ? "Paused"
              : x.id === "scorcery"
                ? "Saved example"
                : x.count
                  ? "Saved"
                  : "No results") +
            '</td><td><button data-job="' +
            x.id +
            '">Open ' +
            icon("arrow") +
            "</button></td></tr>",
        ),
      ) +
      "</section>";
    return;
  }
  if (!job) {
    res.innerHTML =
      '<section class="card empty" style="margin-top:20px"><h1>Find your next video format</h1><p>Paste a public app URL above. Format Scout reads the page, finds related creators and compares how often their videos break out.</p><div class="flex"><button class="outline" data-connect>Connect platforms</button><button class="outline" data-guide>How it works</button></div></section>';
    return;
  }
  ranked = patterns();
  const rows = scope(job.rows),
    acc = scope(job.accounts),
    rep = acc.filter((a) => a.status === "Repeat");
  const project =
    '<div class="project">' +
    avatar(job) +
    '<div><div class="flex"><h1>' +
    esc(job.name) +
    "</h1>" +
    (job.id === "scorcery"
      ? '<span class="tag purple">Saved example</span>'
      : active(job)
        ? '<span class="tag alert">Scanning</span>'
        : "") +
    "</div><p>" +
    esc(new URL(job.url).hostname) +
    " &nbsp;·&nbsp; " +
    fmtDate(job.created) +
    '</p></div><div class="tabs">' +
    ["All", ...platforms]
      .map(
        (p) =>
          '<button data-filter="' +
          p +
          '" class="' +
          (filter === p ? "active" : "") +
          '">' +
          (p === "All" ? "All platforms" : logo(p) + p) +
          "</button>",
      )
      .join("") +
    "</div></div>";
  let html = project + status();
  if (!rows.length) {
    res.innerHTML =
      html +
      '<section class="card empty"><h2>' +
      (active(job) ? "Gathering public posts…" : "No posts in this selection") +
      "</h2><p>" +
      (active(job)
        ? "Keep this tab open while the platform searches finish."
        : "Choose another platform or start a scan with a different topic.") +
      '</p><button class="outline" data-connect>Check connections</button></section>';
    return;
  }
  if (view === 0) {
    html +=
      '<div class="metrics">' +
      [
        ["Posts analyzed", rows.length, "video"],
        ["Creators found", acc.length, "people"],
        ["Repeat performers", rep.length, "up"],
        ["Formats with hits", ranked.filter((r) => r.hits).length, "layers"],
      ]
        .map(
          ([title, val, k], i) =>
            '<div class="card stat">' +
            glyph(i, k) +
            "<div><em>" +
            title +
            "</em><b>" +
            num(val) +
            "</b></div></div>",
        )
        .join("") +
      "</div>";
    if (ranked.length)
      html += '<div class="cols">' + chart() + pick() + "</div>";
  }
  html +=
    '<section class="card"><div class="tabletop"><h2>' +
    ["Top opportunities", "Content opportunities", "Creators", "Post library", "", "100K+ Outliers"][
      view
    ] +
    "</h2>" +
    (view === 5 && isScorcery(job) ? '<div class="tabs" role="group" aria-label="Outlier selection">' +
      ['Scorcery picks','All outliers'].map((name,i)=>'<button data-picks="'+(i===0)+'" aria-pressed="'+
        (picksOnly === (i===0))+'" class="'+(picksOnly === (i===0) ? 'active' : '')+'">'+name+'</button>').join('')+'</div>' : '') +
    (view === 5 ? '<label class="flex"><input id="repeatOnly" type="checkbox" '+(repeatOnly ? "checked" : "")+'>2+ outliers per account</label>' : "") +
    (view === 0
      ? '<button data-view="1">View all ' + icon("arrow", 15) + "</button>"
      : '<input class="search" id="search" placeholder="Filter ' +
        pages[view].toLowerCase() +
        '…" aria-label="Filter results" value="' +
        esc(needle) +
        '">') +
    '</div><div id="data"></div></section>';
  html += view === 5 ? '<p class="note">Only videos with a confirmed publication date are eligible. Older posts still help establish the account’s baseline. Typical posts may be older. View counts are rounded.</p>' :
    '<p class="note">Hit threshold · ' +
    num(job.floor) +
    "+ views and " +
    job.multiple +
    "× followers. Repeat performers need 3 hits in at least 8 posts, a 20% hit rate and up to " +
    num(job.cap) +
    " followers. " +
    num(rows.filter((r) => r.format === "Unclassified").length) +
    " posts are unclassified. Dates available for " +
    num(rows.filter((r) => r.published).length) +
    " posts.</p>";
  res.innerHTML = html;
  if ($("#repeatOnly")) $("#repeatOnly").onchange = (e) => {
    repeatOnly = e.target.checked;
    offset = 0;
    drawTable();
  };
  drawTable();
  if ($("#search"))
    $("#search").oninput = (e) => {
      needle = e.target.value;
      offset = 0;
      drawTable();
    };
}
function table(head, body) {
  return (
    '<div class="scroll"><table><thead><tr>' +
    head.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    body.join("") +
    "</tbody></table></div>" +
    (body.length ? "" : '<p class="empty">No matching results.</p>')
  );
}
let sortedRows, sortedSource;
function sortedPosts() {
  if (job.rows !== sortedSource) {
    sortedSource = job.rows;
    sortedRows = [...job.rows].sort((a, b) => b.views - a.views);
  }
  return filter === "All" ? sortedRows : scope(sortedRows);
}
// Compare to the other posts only. A single breakout must not raise its own baseline.
function findOutliers(rows, cap, now = new Date()) {
  const {start, end} = outlierWindow(now);
  const groups = new Map(), result = [];
  for (const row of rows) {
    const id = row.platform + "/" + row.account;
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(row);
  }
  for (const posts of groups.values()) {
    if (posts.length < 8) continue;
    const followers = Math.max(...posts.map(r => r.followers));
    if (followers > Math.min(25000, cap)) continue;
    posts.sort((a,b) => a.views - b.views);
    const matches = [];
    for (const [i, r] of posts.entries()) {
      if (r.views < 100000 || !/^\d{4}-\d{2}-\d{2}$/.test(r.published) ||
          r.published < start || r.published > end) continue;
      const date = new Date(r.published + "T00:00:00Z");
      if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0,10) !== r.published) continue;
      const other = k => posts[k < i ? k : k+1];
      const low = other(Math.floor((posts.length-2)/2));
      const high = other(Math.floor((posts.length-1)/2));
      const baseline = (low.views + high.views) / 2;
      if (baseline <= 0 || r.views < 3*baseline) continue;
      matches.push({...r, followers, baseline, lift:r.views/baseline,
        typical_url:low.url, sample:posts.length});
    }
    for (const r of matches) result.push({...r, outliers:matches.length});
  }
  return result.sort((a,b) => b.lift-a.lift || b.views-a.views);
}
function outlierWindow(now = new Date()) {
  // Today and the 13 preceding calendar dates in the dashboard's local time.
  const local = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
  const end = local.toISOString().slice(0,10);
  local.setUTCDate(local.getUTCDate()-13);
  return {start:local.toISOString().slice(0,10), end};
}
function isScorcery(project) {
  return project && /^https?:\/\/(?:www\.)?scorcery\.io(?:[/?#]|$)/i.test(project.url);
}
// Choose one example per creative angle from already qualified, scoped rows.
// Title and creator signals suggest ideas. They don't establish what happened on screen.
function scorceryPicks(rows) {
  const angles = [
    [r => /\b(?:draw|paint|invent|write|type|design)\b/i.test(r.title) &&
          /magic|wizard|spell/i.test(r.title+" "+r.creator),
      "Creative constraint", "Can three words save this scene?",
      "Give viewers three seconds to think. Type a three-word spell, then hold on its actual score."],
    [r => /\b(?:wizards?|spellcasting|spellcaster|cast (?:a |your )?spells?)\b/i.test(r.title) &&
          /we made|i made|built|browser|play free|made a game|no download/i.test(r.title),
      "Wizard game introduction", "I made a wizard game where you have to invent the spells.",
      "Open on the strangest scene of the day. Type your spell, show the result and leave scorcery.io visible."],
    [r => /\bdaily\s+(?:puzzle|game|challenge|riddle|quiz)\b/i.test(r.title) &&
          /how fast|can you|beat|solve|guess|find/i.test(r.title),
      "Daily challenge", "You get five seconds. What would you cast?",
      "Show one of today’s six scenes with a countdown. Reveal your answer and ask for theirs before showing the score."],
    [r => /\b(?:would yours|could yours|can yours|can you beat (?:my|this)|beat my score)\b/i.test(r.title),
      "Score challenge", "Would your spell beat mine?",
      "Show the scene and your score first. Let viewers propose a spell before revealing yours. Challenge them to beat your total out of 600."],
    [r => /so close|one point away|almost perfect|nearly perfect/i.test(r.title) &&
          /globle|wordle|daily puzzle|daily game|spells?|wizard/i.test(r.title),
      "Near miss", "What would you change about this spell?",
      "Use a real near miss. Show the spell and score together. Ask viewers to replace one word and explain why."],
  ];
  const chosen = [], used = new Set();
  for (const [matches, angle, hook, shoot] of angles) {
    const candidates = rows.filter(r => r.title && r.title !== "Caption not inspected" &&
      !used.has(r.platform+"/"+r.account) && matches(r));
    candidates.sort((a,b) => Number(b.outliers >= 2)-Number(a.outliers >= 2) ||
      b.lift-a.lift || b.views-a.views);
    if (!candidates.length) continue;
    const best = candidates[0];
    used.add(best.platform+"/"+best.account);
    chosen.push({...best, angle, hook, shoot});
  }
  return chosen;
}
let outlierSource, outliers, outlierDay;
function filtered() {
  if (view === 5 && (outlierSource !== job || outlierDay !== outlierWindow().end)) {
    outliers = findOutliers(job.rows,job.cap);
    outlierSource = job;
    outlierDay = outlierWindow().end;
  }
  let arr =
    view === 5 ? scope(outliers).filter(r => !repeatOnly || r.outliers >= 2) : view < 2
      ? ranked
      : view === 2
        ? scope(job.accounts)
        : sortedPosts();
  if (view === 5 && picksOnly && isScorcery(job)) arr = scorceryPicks(arr);
  if (!needle) return arr;
  const query = needle.toLowerCase();
  return arr.filter((r) =>
    [r.name, r.platform, r.title, r.creator, r.format, r.status, r.evidence, r.angle, r.hook, r.shoot]
      .join(" ")
      .toLowerCase()
      .includes(query),
  );
}
function link(url, title) {
  return /^https?:\/\//i.test(url)
    ? '<a rel="noopener noreferrer" target="_blank" href="' +
        esc(url) +
        '">' +
        esc(title) +
        "</a>"
    : esc(title);
}
function drawTable() {
  const picks = view === 5 && picksOnly && isScorcery(job);
  const data = filtered(),
    max = view === 0 ? 5 : 20,
    items = data.slice(offset, offset + max);
  const idFor = r => r.url.split("/").filter(Boolean).pop();
  const batch = picks ? data.map(idFor) : [];
  const frameLink = r => "http://127.0.0.1:8766/?" + new URLSearchParams({
    job:job.id, ids:batch.join(","), selected:idFor(r)
  });
  const frameKey = job.id + "/" + batch.join(",");
  if (frameService && batch.length && frameKey !== requestedFrames) {
    requestedFrames = frameKey;
    api("frames", {job:job.id, ids:batch}).catch(() => {
      if (requestedFrames === frameKey) requestedFrames = "";
    });
  }
  const head =
    view === 5 ? [picks ? "Breakout video & Scorcery idea" : "Breakout video", "Account", "Views", "Other posts’ median", "Lift", "14-day hits / sample", "Compare"] : view < 2
      ? [
          "Content format",
          "Platform",
          "Creators",
          "Hits / posts",
          "Hit rate",
          "Evidence",
          "",
        ]
      : view === 2
        ? [
            "Creator",
            "Platform",
            "Followers",
            "Hits / posts",
            "Median views",
            "Status",
            "",
          ]
        : ["Post", "Platform", "Creator", "Views", "Reach", "Format"];
  const body = items.map((r) => {
    if (view === 5) return '<tr><td>' + link(r.url,
      r.title && r.title !== "Caption not inspected" ? r.title : "Open " + r.platform + " video") +
      '<small>Published '+esc(r.published)+'</small>'+
      (picks ? '<div class="scout-pitch"><strong>'+esc(r.angle)+'</strong><b>“'+esc(r.hook)+'”</b>'+esc(r.shoot)+'</div>'+
        '<a class="frame-link" href="'+esc(frameLink(r))+'" target="_blank" rel="noopener noreferrer">Inspect frames &amp; shot list ↗</a>' : '')+
      '</td><td><b class="flex">'+logo(r.platform)+esc(r.creator)+'</b><small>'+num(r.followers)+
      (r.platform === "YouTube" ? " subscribers" : " followers")+'</small></td><td>'+num(r.views)+
      '</td><td>'+num(r.baseline)+'</td><td><span class="tag good">'+r.lift.toFixed(1)+
      '×</span></td><td>'+r.outliers+' / '+r.sample+'</td><td>'+link(r.typical_url,"Typical post")+'</td></tr>';
    const plat =
      '<td><span class="flex">' +
      logo(r.platform) +
      r.platform +
      "</span></td>";
    if (view < 2) {
      const i = ranked.indexOf(r);
      return (
        '<tr data-open="' +
        i +
        '"><td><div class="flex">' +
        glyph(i) +
        "<b>" +
        esc(r.name) +
        "</b></div></td>" +
        plat +
        "<td>" +
        r.creators +
        "</td><td>" +
        r.hits +
        " / " +
        r.posts +
        '</td><td><span class="bar"><i style="width:' +
        pct(r.hits / r.posts) +
        '"></i></span>' +
        pct(r.hits / r.posts) +
        '</td><td><span class="tag ' +
        (r.repeat_creators > 1 ? "good" : r.repeat_creators ? "purple" : "") +
        '">' +
        r.evidence +
        '</span></td><td><button data-open="' +
        i +
        '" class="soft" aria-label="Open opportunity">' +
        icon("chev") +
        "</button></td></tr>"
      );
    }
    if (view === 2)
      return (
        "<tr><td><b>" +
        esc(r.creator) +
        "</b></td>" +
        plat +
        "<td>" +
        num(r.followers) +
        "</td><td>" +
        r.hits +
        " / " +
        r.posts +
        "</td><td>" +
        num(r.median_views) +
        '</td><td><span class="tag ' +
        (r.status === "Repeat" ? "good" : "") +
        '">' +
        esc(r.status) +
        '</span></td><td><button data-creator="' +
        esc(r.creator) +
        '" data-network="' +
        r.platform +
        '">Posts ' +
        icon("arrow", 14) +
        "</button></td></tr>"
      );
    return (
      "<tr><td>" +
      link(r.url, r.title || "View post") +
      "</td>" +
      plat +
      "<td>" +
      esc(r.creator) +
      "</td><td>" +
      num(r.views) +
      "</td><td>" +
      r.ratio +
      "×</td><td>" +
      esc(r.format) +
      "</td></tr>"
    );
  });
  $("#data").innerHTML =
    (view === 5 ? '<div class="outlier-info"><b>Last 14 days · '+outlierWindow().start+' to '+outlierWindow().end+' · '+num(data.length)+' videos · '+
      creators(new Set(data.map(r=>r.platform+"/"+r.account)).size)+'</b>'+
      (picks && data.length ? '<div class="frame-callout"><div><b>Frame Lab</b><p>Compare the visual timeline with a Scorcery shot list. YouTube timings use preview images. Choose a local MP4 for exact frame stepping.</p></div><a class="frame-link" target="_blank" rel="noopener noreferrer" href="'+esc(frameLink(data[0]))+'">Analyze '+data.length+' '+(data.length===1?'pick':'picks')+' ↗</a></div>' : '')+
      (picks ? '<p>One example per format and account, selected from titles, captions and creator names. Repeat hits get priority. Choose All outliers for the full list.</p>' : '')+
      '<p>Only videos published in this window qualify. Undated videos are excluded. Each hit has 100K+ views and at least 3× the median of the creator’s other sampled posts, including older posts. Up to '+
      num(Math.min(25000,job.cap))+' followers or subscribers, with at least 8 posts per account.</p></div>' : '') +
    table(head, body) +
    (view && data.length > max
      ? '<div class="center"><button data-page="-20" ' +
        (!offset ? "disabled" : "") +
        ">Previous</button> " +
        (offset + 1) +
        "–" +
        Math.min(offset + max, data.length) +
        " of " +
        num(data.length) +
        ' <button data-page="20" ' +
        (offset + max >= data.length ? "disabled" : "") +
        ">Next</button></div>"
      : "");
}
function chart() {
  const pts = ranked
    .map((r, i) => ({ ...r, i }))
    .filter((r) => r.hits)
    .slice(0, 24);
  const title =
    '<section class="card chart"><div class="between"><h2>Supply & demand</h2><button class="soft" aria-label="Chart guide" data-guide>' +
    icon("info") +
    "</button></div><p>Look for formats with more breakout posts and fewer creators.</p>";
  if (!pts.length)
    return (
      title +
      '<div class="empty"><p>No qualifying hits in classified formats yet. Try a different topic or review your thresholds.</p></div></section>'
    );
  const maxX = Math.max(
      4,
      Math.ceil(Math.max(...pts.map((x) => x.creators)) / 4) * 4,
    ),
    maxY = Math.max(4, Math.ceil(Math.max(...pts.map((x) => x.hits)) / 4) * 4);
  const x = (v) => 48 + (v / maxX) * 430,
    y = (v) => 210 - (v / maxY) * 173;
  let svg =
    '<svg viewBox="0 0 505 260" role="group" aria-label="Breakout posts by number of creators"><rect x="48" y="20" width="215" height="104" rx="5" fill="#ecf8df"/>';
  for (let i = 0; i <= 4; i++) {
    let yy = y((maxY * i) / 4),
      xx = x((maxX * i) / 4);
    svg +=
      '<path d="M48 ' +
      yy +
      "H478M" +
      xx +
      ' 20V210" stroke="#dfe5df" stroke-dasharray="4 4"/><g text-anchor="middle" fill="#79837e"><text x="33" y="' +
      (yy + 4) +
      '">' +
      (maxY * i) / 4 +
      '</text><text y="228" x="' +
      xx +
      '">' +
      (maxX * i) / 4 +
      "</text></g>";
  }
  svg +=
    '<g text-anchor="middle" fill="#535e59"><text x="260" y="252">Creators (supply)</text><text transform="translate(12,116) rotate(-90)">Hits (demand)</text></g>';
  const palette = {
    YouTube: "#9081e7",
    TikTok: "#73be48",
    Instagram: "#fb955d",
  };
  let labels = [],
    centers = [];
  for (const r of pts) {
    let xx = x(r.creators),
      yy = y(r.hits),
      rad = Math.min(14, 4 + Math.sqrt(r.posts) * 1.5);
    const clash = centers.filter((c) => c.x === xx && c.y === yy).length;
    centers.push({ x: xx, y: yy });
    if (clash) {
      xx += Math.min(29, Math.ceil(clash / 2) * 12) * (clash % 2 ? 1 : -1);
      yy += clash % 2 ? 6 : -6;
    }
    svg +=
      '<g role="button" tabindex="0" class="dot" data-open="' +
      r.i +
      '" aria-label="' +
      esc(r.name) +
      '"><title>' +
      esc(r.name) +
      " · " +
      r.platform +
      " · " +
      r.hits +
      (r.hits === 1 ? " hit / " : " hits / ") +
      creators(r.creators) +
      '</title><circle cx="' +
      xx +
      '" cy="' +
      yy +
      '" r="' +
      rad +
      '" fill="' +
      palette[r.platform] +
      '" fill-opacity=".88" stroke="white" stroke-width="1.7"/></g>';
    if (labels.length >= 5) continue;
    const name = r.name
      .replace("Rated app or site discovery", "App discovery")
      .replace("World with one strange rule", "One strange rule");
    const w = name.length * 6.1;
    for (const dy of [-rad - 6, rad + 14, 4]) {
      let left = xx + w + 14 > 493 ? xx - w - 10 : xx + 9,
        top = yy + dy;
      if (
        top > 202 ||
        top < 13 ||
        left < 44 ||
        labels.some(
          (l) =>
            Math.abs(l.top - top) < 16 &&
            left < l.left + l.w &&
            left + w > l.left,
        )
      )
        continue;
      labels.push({ name, left, top, w });
      break;
    }
  }
  svg +=
    labels
      .map(
        (l) =>
          '<text x="' +
          l.left +
          '" y="' +
          l.top +
          '" font-weight="550" fill="#313a33" stroke="white" stroke-width="3" paint-order="stroke" pointer-events="none">' +
          esc(l.name) +
          "</text>",
      )
      .join("") + "</svg>";
  return (
    title +
    '<div class="plot">' +
    svg +
    '</div><div class="legend">' +
    platforms
      .filter((p) => pts.some((x) => x.platform === p))
      .map(
        (p) =>
          '<span><i style="background:' + palette[p] + '"></i>' + p + "</span>",
      )
      .join("") +
    "</div></section>"
  );
}
function pick() {
  const r = ranked[0];
  const wave =
    '<svg class="wave" viewBox="0 0 300 250">' +
    Array.from(
      { length: 25 },
      (_, i) =>
        '<ellipse cx="245" cy="32" rx="' +
        (50 + i * 5) +
        '" ry="' +
        (30 + i * 3) +
        '" transform="rotate(' +
        (i * 2 - 41) +
        ' 245 32)" stroke="#92d945" stroke-width=".7" fill="none"/>',
    ).join("") +
    "</svg>";
  return (
    '<section class="card pick">' +
    wave +
    "<small>" +
    icon("spark") +
    (r.hits ? "Top opportunity" : "Pilot idea") +
    "</small><div><h2>" +
    esc(r.name) +
    "</h2><p>" +
    r.platform +
    " · " +
    r.hits +
    (r.hits === 1 ? " qualifying hit in " : " qualifying hits in ") +
    r.posts +
    (r.posts === 1 ? " post" : " posts") +
    "<br>" +
    creators(r.creators) +
    " · " +
    (r.evidence === "Explore" ? "Exploratory" : esc(r.evidence) + " evidence") +
    '</p></div><div><small style="color:#acbeaf;margin-bottom:8px">Hook to test</small><div class="quote">“' +
    esc(r.idea.hook) +
    '”</div></div><button data-open="0">View content brief ' +
    icon("arrow") +
    "</button></section>"
  );
}
function dialog(title, body) {
  $("#dialogTitle").textContent = title;
  $("#dialogBody").innerHTML = body;
  if (!$("#modal").open) $("#modal").showModal();
}
function brief(i) {
  const r = ranked[i];
  if (!r) return;
  const rows = job.rows
    .filter((x) => x.platform === r.platform && x.format === r.name)
    .sort((a, b) => b.views - a.views);
  const top = rows.filter((x) => x.hit && x.status === "Repeat"),
    control = rows
      .filter((x) => !x.hit && x.account === top[0]?.account)
      .at(-1);
  const list = [
    ...new Set(
      [...(top.length ? top : rows).slice(0, 3), control].filter(Boolean),
    ),
  ];
  const text = [
    r.name,
    r.idea.hook,
    ...r.idea.steps,
    r.idea.metric,
    ...list.map((x) => x.url),
  ].join("\n");
  dialog(
    r.name,
    '<div class="flex">' +
      logo(r.platform) +
      r.platform +
      ' <span class="tag">' +
      esc(r.evidence) +
      '</span></div><p style="margin-top:12px">' +
      r.hits +
      " qualifying hits across " +
      r.posts +
      " posts from " +
      creators(r.creators) +
      ". " +
      creators(r.repeat_creators) +
      " had at least two qualifying hits in this format. Median views: " +
      num(r.median_views) +
      '.</p><div class="quote">“' +
      esc(r.idea.hook) +
      "”</div><h3>Shot list</h3><ol>" +
      r.idea.steps.map((s) => "<li>" + esc(s) + "</li>").join("") +
      "</ol><h3>Measure the test</h3><p>" +
      esc(r.idea.metric) +
      "</p><h3>Source posts</h3>" +
      list
        .map(
          (x) =>
            '<div class="source"><em>' +
            esc(x.creator) +
            " · " +
            num(x.views) +
            " views · " +
            esc(x.basis) +
            (x === control ? " · Lower-view comparison" : "") +
            "</em>" +
            link(x.url, x.title || "Open post") +
            "</div>",
        )
        .join("") +
      '<p>Suggestions are based on post labels and page metadata. Check the clips before filming.</p><button class="primary" id="copy">Copy brief</button>',
  );
  $("#copy").onclick = () => copyText(text, $("#copy"));
}
async function copyText(s, btn) {
  try {
    await navigator.clipboard.writeText(s);
    btn.textContent = "Copied";
  } catch {
    btn.textContent = "Clipboard unavailable";
  }
}
function settings() {
  dialog(
    "Scan settings",
    '<p>Applies to the next scan. Use specific topics if the app page needs a login or has very little text.</p><form id="options"><label>Search topics, separated by commas<input name="topic" value="' +
      esc(config.topic) +
      '" maxlength="210" placeholder="Automatic from app page"></label><h3>Platforms</h3><div class="flex" style="flex-wrap:wrap">' +
      platforms
        .map(
          (p) =>
            '<label class="flex"><input type="checkbox" name="platforms" value="' +
            p +
            '" ' +
            (config.platforms.includes(p) ? "checked" : "") +
            ">" +
            logo(p) +
            p +
            "</label>",
        )
        .join("") +
      '</div><h3>Collection size</h3><label class="flex"><input type="checkbox" name="bulk" ' +
      (config.target ? "checked" : "") + '>Large scan · save results in batches</label>' +
      '<div id="bulk-options"><label>Unique videos per platform<input type="number" name="target" min="1000" max="100000" required value="' +
      (config.target || 10000) +
      '"></label><p id="goal"></p><label class="flex"><input type="checkbox" name="continuous" ' +
      (config.continuous ? "checked" : "") +
      '>Continuous mode · retry temporary interruptions</label>' +
      '<p>Large scans can take days. Keep this computer awake and this tab open in desktop Chrome for TikTok and Instagram. Platform limits can prevent reaching the target. Pause and resume from the saved scan.</p></div>' +
      '<label>Maximum followers<input type="number" required min="1" max="10000000" name="cap" value="' +
      config.cap +
      '"></label><label>Minimum views per hit<input type="number" required min="1" max="1000000000" name="floor" value="' +
      config.floor +
      '"></label><label>Minimum views per follower<input type="number" required min=".1" max="10000" step=".1" name="multiple" value="' +
      config.multiple +
      '"></label><p id="warn"></p><button class="primary">Save settings</button></form>',
  );
  const form = $("#options");
  function showTarget() {
    const controls = form.elements;
    $("#bulk-options").hidden = controls.target.disabled = !controls.bulk.checked;
    const n = new FormData(form).getAll("platforms").length;
    $("#goal").textContent = controls.target.validity.valid && n ?
      num(n * Number(controls.target.value)) + " videos across " + n + (n === 1 ? " platform." : " platforms.") : "";
  }
  form.oninput = showTarget;
  showTarget();
  form.onsubmit = (e) => {
    e.preventDefault();
    const f = new FormData(e.target),
      ps = f.getAll("platforms");
    if (!ps.length) {
      $("#warn").textContent = "Choose at least one platform.";
      return;
    }
    config = {
      platforms: ps,
      target: f.has("bulk") ? Number(f.get("target")) : 0,
      continuous: f.has("bulk") && f.has("continuous"),
      topic: f.get("topic"),
      cap: +f.get("cap"),
      floor: +f.get("floor"),
      multiple: +f.get("multiple"),
    };
    $("#submit").innerHTML = icon("scan") + (config.target ? "Run large scan" : "Run scan");
    $("#modal").close();
    toast("Settings saved for the next scan.");
  };
}
function connections() {
  dialog(
    "Platform connections",
    "<p>YouTube runs on the local server. The Chrome extension reads public profiles in temporary tabs using your browser session.</p>" +
      platforms
        .map(
          (p) =>
            '<div class="between" style="padding:14px 0;border-bottom:1px solid #eee"><div class="flex">' +
            logo(p) +
            p +
            '</div><span class="tag ' +
            (p === "YouTube" || bridge ? "good" : "alert") +
            '">' +
            (p === "YouTube"
              ? "Built in"
              : bridge
                ? "Extension ready · "+esc(bridgeVersion)
                : "Extension needed") +
            "</span></div>",
        )
        .join("") +
      "<h3>Connect TikTok and Instagram</h3><ol><li>In Chrome, open <b>chrome://extensions</b> and turn on Developer mode.</li><li>Choose <b>Load unpacked</b> and select the folder below.</li><li>Sign in on the two sites if prompted. Reload this dashboard in the same Chrome profile.</li></ol><code>" +
      esc(folder) +
      '</code><button class="outline" id="copy">Copy folder path</button><h3>During a scan</h3><p>Keep this tab open. If a grid stalls, a temporary window may appear. Each site may need sign-in or verification. Format Scout stores public results on this device. The extension does not read passwords or cookies.</p>',
  );
  $("#copy").onclick = () => copyText(folder, $("#copy"));
}
function guide() {
  dialog(
    "How Format Scout works",
    '<h3>1 · Find comparable posts</h3><p>The server reads the public app page and uses category rules or your search topics. YouTube reads public Shorts grids. TikTok and Instagram need the Chrome extension. Results are saved locally.</p><h3>2 · Screen for repeat hits</h3><p>At least 3 hits, 8 posts and a 20% hit rate on an account under the selected cap. Each hit clears both view thresholds. Platform samples are separate.</p><h3>3 · Compare formats</h3><p>Circles show up to 24 formats with hits. Larger circles mean more sampled posts. Overlapping points are slightly separated. The upper left suggests higher reach with fewer sampled competitors. Search bias, video age and missing captions can distort this picture.</p><h3>4 · Test a hypothesis</h3><p>Ranking rewards qualifying hit rates, more hits and multiple confirming creators. It discounts large shares of sampled supply. A confirming creator has two hits in that format. Labels are inferred from titles or captions unless annotated. Briefs use templates, not full video analysis.</p><button class="primary" data-connect>Check platform access</button>',
  );
}
function download() {
  const rows = filtered();
  if (!rows.length) return toast("No rows to export.");
  const keys = Object.keys(rows[0]).filter((k) => k !== "idea");
  const cell = (v) => {
    let s = String(v ?? "");
    if (/^\s*[-+=@]/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"', '""') + '"';
  };
  const csv = [
    keys.join(","),
    ...rows.map((r) => keys.map((k) => cell(r[k])).join(",")),
  ].join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(["\ufeff" + csv], { type: "text/csv" }),
  );
  a.download = "scout-" + job.id + "-" + (rows[0].angle ? "Scorcery-picks" : pages[view]) + (view === 5 ? "-14d-"+outlierWindow().end : "") + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
document.addEventListener("click", async (e) => {
  const el = e.target.closest("button,[data-open]");
  if (!e.target.closest("#side,#menu")) $("#side").classList.remove("open");
  if (!el) return;
  const d = el.dataset;
  if ("view" in d) navigate(+d.view);
  if ("picks" in d) {
    picksOnly = d.picks === "true";
    navigate(5);
  }
  if (d.job) await select(d.job);
  if (d.filter) {
    filter = d.filter;
    offset = 0;
    needle = "";
    render();
  }
  if ("open" in d) brief(+d.open);
  if ("connect" in d) connections();
  if ("guide" in d) guide();
  if ("page" in d) {
    offset += +d.page;
    drawTable();
  }
  if ("creator" in d) {
    filter = d.network;
    view = 3;
    needle = d.creator;
    offset = 0;
    render();
    window.scrollTo(0, 0);
  }
  if ("continuous" in d) {
    el.disabled = true;
    try {
      await api("continuous", { id: job.id, continuous: d.continuous === "true" });
      await refresh();
    } catch (err) {
      toast(err.message);
    } finally {
      el.disabled = false;
    }
  }
  if ("stop" in d || "resume" in d || "refresh" in d) {
    el.disabled = true;
    try {
      if ("stop" in d || "resume" in d)
        await api("stop" in d ? "stop" : "resume", { id: job.id, bridge });
      await refresh(true);
    } catch (err) {
      toast(err.message);
    } finally {
      el.disabled = false;
    }
  }
});
document.addEventListener("keydown", (e) => {
  if (e.target.matches(".dot") && ["Enter", " "].includes(e.key)) {
    e.preventDefault();
    brief(+e.target.dataset.open);
  }
});
$("#new").onclick = () => {
  navigate(0);
  $("#url").value = "";
  $("#url").focus();
};
$("#menu").onclick = () => $("#side").classList.toggle("open");
$("#close").onclick = () => $("#modal").close();
$("#settings").onclick = settings;
$("#guide").onclick = guide;
$("#connect").onclick = connections;
$("#export").onclick = download;
$("#scan").onsubmit = async (e) => {
  e.preventDefault();
  $("#message").textContent = "";
  $("#submit").disabled = true;
  try {
    const r = await api("jobs", {
      url: $("#url").value.trim(),
      bridge,
      ...config,
    });
    await select(r.id);
    $("#url").value = "";
  } catch (err) {
    $("#message").textContent = err.message;
    $("#submit").disabled = false;
  }
};
document
  .querySelectorAll("[data-icon]")
  .forEach((el) => (el.innerHTML = icon(el.dataset.icon)));
post({ type: "ping" });
refresh();
setInterval(() => {
  if (view === 5 && job && outlierDay && outlierDay !== outlierWindow().end && $("#data")) {
    offset = 0;
    drawTable();
  }
  if (offline || (!waiting && (monitoredJob() || active(job) ||
    historyData.some(x => x.id === selected && x.dating)))) refresh();
}, 2200);
