// Offline MV3 collector tests. Run with node --test tests/extension.js.
const assert = require("node:assert/strict");
const { test } = require("node:test");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(
  path.join(__dirname, "../extension/worker.js"),
  "utf8",
);
const tt = "https://www.tiktok.com",
  ig = "https://www.instagram.com";
const origin = "http://127.0.0.1:8765";
const sender = { tab: { id: 20 }, origin, frameId: 0 };
const msg = {
  id: "test",
  type: "start",
  platform: "TikTok",
  queries: ["daily game"],
};

function worker() {
  const env = { URL, console, setTimeout: (cb) => queueMicrotask(cb) };
  let url;
  const sent = [],
    closed = [];
  const event = (name) => ({ addListener: (fn) => (env[name] = fn) });
  env.chrome = {
    runtime: { onMessage: event("message") },
    tabs: {
      onRemoved: event("removed"),
      onActivated: event("activated"),
      create: async () => ({ id: 17 }),
      get: async () => ({ status: "complete", url }),
      update: async (id, opts) => {
        if (opts.url) url = opts.url;
      },
      remove: async (id) => closed.push(id),
      sendMessage: async (id, data) => sent.push(data),
    },
    scripting: {
      executeScript: async ({ args }) => [{ result: env.response(...args) }],
    },
  };
  vm.runInNewContext(source, env);
  env.dispatch = (data = msg, user = sender) => {
    let response;
    env.message(data, user, (x) => (response = x));
    return response;
  };
  return { env, sent, closed };
}
const visible = { getBoundingClientRect: () => ({ width: 100, height: 100 }) };
function link(href, views = "", caption = "", pinned = false) {
  const u = new URL(href);
  const a = {
    ...visible,
    origin: u.origin,
    pathname: u.pathname,
    innerText: views,
    closest: () => null,
    querySelector: (selector) =>
      selector === "img"
        ? { alt: caption }
        : selector.includes("Pinned") && pinned
          ? visible
          : null,
  };
  a.parentElement = { parentElement: a };
  return a;
}
function page(env, href, links = [], text = "", heading = "") {
  const body = {
    innerText: text,
    querySelectorAll: () => links,
    querySelector: (s) =>
      s === "article h1,h1" && heading
        ? { ...visible, innerText: heading }
        : null,
  };
  env.location = { href };
  env.document = {
    body,
    querySelectorAll: () => [],
    querySelector: () => null,
  };
  return (mode, handle = "", expected = href) =>
    JSON.parse(JSON.stringify(env.readPage(mode, handle, expected)));
}

test("TikTok grid ignores pins, duplicates, sidebar links and ambiguous counts", () => {
  const { env } = worker();
  const read = page(
    env,
    tt + "/@daily",
    [
      link(tt + "/@daily/video/1", "2.3K", "Today’s game created by Creator"),
      link(tt + "/@daily/video/1", "2.3K"),
      link(tt + "/@daily/video/2", "19.2K", "", true),
      link(tt + "/@daily/video/3", "29K likes"),
      link(tt + "/@elsewhere/video/4", "40K"),
      link(tt + "/@daily/video/5", "12,300"),
      link(ig + "/@daily/video/6", "8K"),
    ],
    "daily\n200 Following\n1,876\nFollowers",
  );
  assert.deepEqual(read("ttGrid", "daily"), {
    followers: "1876",
    posts: [
      ["1", "2.3K", "Today’s game"],
      ["5", "12300", ""],
    ],
  });
  assert.equal(read("ttGrid", "daily", tt + "/@other"), null);
});

test("Instagram search, reel ownership, captions and profile selection are scoped", () => {
  const { env } = worker();
  const search = ig + "/explore/search/keyword/?q=games";
  const read = page(env, search, [
    link(ig + "/p/Code/"),
    link(ig + "/p/Code/"),
    link(ig + "/abc/reel/Reel-2/"),
    link(ig + "/settings/"),
  ]);
  assert.deepEqual(read("igSearch"), ["/p/Code/", "/abc/reel/Reel-2/"]);
  assert.equal(read("igSearch", "", search + "2"), null);
  const author = page(
    env,
    ig + "/abc/reel/Code/",
    [link(ig + "/reels/"), link(ig + "/abc/"), link(ig + "/other/")],
    "abc\nOriginal audio\nComment by someone else",
    "One challenge a day",
  );
  assert.deepEqual(author("author", "abc", ig + "/p/Code/"), {
    user: "abc",
    caption: "One challenge a day",
    published: "",
  });
  assert.equal(author("author", "other"), null);
  const readGrid = page(
    env,
    ig + "/abc/reels/",
    [
      link(ig + "/abc/reel/Code/", "50K"),
      link(ig + "/another/reel/X/", "100K"),
    ],
    "12 posts\n2.3K followers",
  );
  assert.deepEqual(readGrid("igGrid", "abc"), {
    followers: "2.3K",
    posts: [["Code", "50K", ""]],
  });
});

test("Login walls, private profiles, and verification are distinct from empty data", () => {
  const { env } = worker();
  assert.equal(
    page(env, ig + "/abc/", [], "Log in to continue")("igGrid", "abc").login,
    true,
  );
  assert.equal(
    page(env, ig + "/abc/", [], "This account is private")("igGrid", "abc")
      .skip,
    true,
  );
  assert.equal(
    page(env, tt + "/@abc", [], "Verify you are human")("ttGrid", "abc")
      .blocked,
    true,
  );
});

test("Only top-frame dashboard initiates a scan. Duplicate starts are idempotent", async () => {
  const { env, sent, closed } = worker();
  env.response = (mode) =>
    mode === "ttSearch"
      ? ["big", "small"]
      : { followers: "12K", posts: [["1", "100K", "A test"]] };
  assert.equal(
    env.dispatch(msg, { ...sender, origin: "https://unrelated.test" }),
    undefined,
  );
  assert.equal(env.dispatch(msg, { ...sender, frameId: 3 }), undefined);
  assert.equal(env.dispatch(), true);
  assert.equal(env.dispatch(), true);
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(sent.at(-1).profiles.length, 2);
  assert.deepEqual(closed, [17]);
});

test("Stop cancels temporary tab and suppresses a late response", async () => {
  const { env, sent, closed } = worker();
  env.dispatch();
  env.dispatch({ ...msg, type: "stop" });
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(sent.length, 0);
  assert.deepEqual(closed, [17]);
});

test("Instagram targets only a few captions. Errors preserve completed profiles", async () => {
  const { env, sent, closed } = worker();
  env.response = (mode, name, url) => {
    if (mode === "igSearch") return ["/p/first/", "/p/second/"];
    if (mode === "igGrid")
      return {
        followers: "5K",
        posts: Array.from({ length: 12 }, (_, i) => [
          String(i + 1),
          String((i + 1) * 500),
          "",
        ]),
      };
    if (url.endsWith("/p/second/")) return { login: true };
    return { user: "daily", caption: "Daily game", published: "2026-12-24" };
  };
  env.dispatch({ ...msg, platform: "Instagram" });
  await new Promise((resolve) => setImmediate(resolve));
  const result = sent.at(-1);
  assert.match(result.message, /Sign in/);
  assert.equal(result.profiles[0].posts.filter((p) => p[2]).length, 4);
  assert.equal(result.profiles[0].posts[0][5], "2026-12-24");
  assert.deepEqual(closed, [17]);
});
test("Navigating to a research tab hands it over without closing it", async () => {
  const { env, sent, closed } = worker();
  env.response = () => {
    env.activated({ tabId: 17 });
    return ["abc"];
  };
  env.dispatch();
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(closed, []);
  assert.match(sent.at(-1).message, /tab closed/);
});

test("Bridge accepts only same-window messages at the configured local origin", async () => {
  const bridge = fs.readFileSync(
    path.join(__dirname, "../extension/bridge.js"),
    "utf8",
  );
  const outgoing = [],
    inbound = [];
  const window = {
    addEventListener: (event, fn) => (window[event] = fn),
    postMessage: (m) => outgoing.push(m),
  };
  window.top = window;
  const runtime = {
    getManifest: () => ({version:"1.1.0"}),
    sendMessage: async (data) => inbound.push(data),
    onMessage: { addListener: (fn) => (runtime.handler = fn) },
  };
  vm.runInNewContext(bridge, {
    location: { origin },
    window,
    chrome: { runtime },
  });
  const request = {
    source: window,
    origin,
    data: { ...msg, source: "scout-dashboard", cap: 7200 },
  };
  await window.message({ ...request, origin: origin + "1" });
  await window.message({ ...request, source: {} });
  assert.equal(inbound.length, 0);
  await window.message(request);
  assert.equal(inbound[0].cap, 7200);
  assert.equal(inbound[0].bulk, false);
  await window.message({ ...request, data: { ...request.data, bulk: true, seen: ["abc"] } });
  assert.equal(inbound[1].bulk, true);
  assert.deepEqual(inbound[1].seen, ["abc"]);
  runtime.handler({ platform: "TikTok", id: "test", profiles: [] });
  assert.equal(outgoing[0].type, "ready");
  assert.equal(outgoing[1].source, "scout-extension");
  assert.equal(outgoing[1].id, "test");
});

test("A delayed grid can render in a dedicated window even while the tab is loading", async () => {
  const { env, sent, closed } = worker();
  const get = env.chrome.tabs.get;
  env.chrome.tabs.get = async id => ({...await get(id),status:"loading"});
  let opened = 0;
  env.chrome.windows = {create: async opts => {
    assert.equal(opts.tabId,17);
    assert.equal(opts.focused,false);
    env.activated({tabId:opts.tabId});
    opened++;
  }};
  env.response = mode => mode==="ttSearch" ? ["daily"] : opened
    ? {followers:"1876", posts:[["123","59.8K","Daily track"]]}
    : {pending:"post view counts"};
  env.dispatch();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(opened,1);
  assert.equal(sent.at(-1).profiles[0].posts[0][1],"59.8K");
  assert.deepEqual(closed,[17]);
});

test("Plain text Reel captions stop at the end of the owner line", () => {
  const {env}=worker();
  const read=page(env,ig+"/abc/reel/Ab1/",[link(ig+"/abc/")],
    "abc\nOriginal audio\nFollow\nabc\n \n2d\nAll yesterday’s scores\ncommenter\nSome other comment");
  assert.equal(read("author","abc").caption,"All yesterday’s scores");
});

test("Bulk TikTok skips saved handles and merges two overlapping grid scrolls", async () => {
  const { env, sent } = worker();
  const grids = [];
  env.response = (mode, handle, url, bulk, scroll) => {
    if (mode === "ttSearch") return ["Known", "new"];
    grids.push([handle, bulk, scroll]);
    const offset = (grids.length - 1) * 12;
    return {
      followers: "400",
      posts: Array.from({ length: 15 }, (_, i) => [String(offset + i), "20K", ""]),
    };
  };
  env.dispatch({ ...msg, bulk: true, seen: ["@known"] });
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(grids, [["new", true, true], ["new", true, true], ["new", true, false]]);
  const posts = sent.at(-1).profiles[0].posts;
  assert.equal(posts.length, 36);
  assert.equal(new Set(posts.map(p => p[0])).size, 36);
});

test("Bulk grid scrolls to the last unpinned video and quick mode stays at 15", () => {
  const { env } = worker();
  const url = tt + "/@daily";
  const rows = Array.from({ length: 19 }, (_, i) => link(url + "/video/" + i, "10K"));
  let scrolled = 0;
  rows.at(-1).scrollIntoView = () => scrolled++;
  const quick = page(env, url, rows, "1K followers");
  assert.equal(quick("ttGrid", "daily").posts.length, 15);
  assert.equal(scrolled, 0);
  assert.equal(env.readPage("ttGrid", "daily", url, true, true).posts.length, 19);
  assert.equal(scrolled, 1);
});

test("Bulk Instagram uses the author path and reuses captions keyed by post id", async () => {
  const { env, sent } = worker();
  const visits = new Set();
  env.response = (mode, handle, url) => {
    if (mode === "igSearch") return ["/known/reel/a/", "/new/reel/b/", "/p/c/"];
    visits.add(url.slice(ig.length));
    if (mode === "igGrid") return {
      followers: "300",
      posts: [[handle === "new" ? "b" : "c", "20K", ""], ["quiet", "4", ""]],
    };
    return { user: handle || "other", caption: "Daily game", published: "2026-12-24" };
  };
  env.dispatch({ ...msg, platform: "Instagram", bulk: true, seen: ["KNOWN"] });
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual([...visits], ["/new/reels/", "/new/reel/b/", "/p/c/", "/other/reels/"]);
  const result = sent.at(-1).profiles;
  assert.equal(result.length, 2);
  assert.equal(result[0].posts[0][2], "Daily game");
  assert.equal(result[1].posts[0][5], "2026-12-24");
  assert.equal(result[1].posts[1][2], "");
});

test("Verification and throttling stop every further visit and retain collected rows", async () => {
  for (const [notice, message] of [
    ["Verify you are human", /Verification required/],
    ["Too many requests", /Temporary rate limit/],
  ]) {
    const { env, sent, closed } = worker();
    const read = page(env, tt + "/@abc", [], notice);
    const grids = [];
    env.response = (mode, handle) => {
      if (mode === "ttSearch") return ["abc", "next"];
      grids.push(handle);
      if (grids.length === 1) return {followers: "100", posts: [["1", "10K", ""]]};
      return read("ttGrid", handle);
    };
    env.dispatch({ ...msg, bulk: true });
    await new Promise(resolve => setImmediate(resolve));
    assert.deepEqual(grids, ["abc", "abc"]);
    assert.match(sent.at(-1).message, message);
    assert.equal(sent.at(-1).profiles[0].posts.length, 1);
    assert.deepEqual(closed, [17]);
  }
});

test("Bulk search can recover an empty background search before reaching a profile", async () => {
  const { env, sent } = worker();
  let windows = 0;
  env.chrome.windows = {create: async () => { windows++; }};
  env.response = mode => mode === "ttSearch" ? (windows ? ["daily"] : []) :
    {followers:"400", posts:[["42", "5K", "challenge"]]};
  env.dispatch({...msg, bulk:true});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(windows, 1);
  assert.equal(sent.at(-1).profiles[0].account, "daily");
  assert.equal(sent.at(-1).profiles[0].posts.length, 1);
});
