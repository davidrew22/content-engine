// Run only in temporary, muted tabs created from a local dashboard request.
const running = new Map();
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const dashboard = "http://127.0.0.1:8765";

// Injected by chrome.scripting. This function must not capture service-worker bindings.
function readPage(mode, handle, expected, bulk = false, scrollGrid = false, previousFollowers = "") {
  const current = new URL(location.href);
  const wanted = new URL(expected);
  if (current.origin !== wanted.origin) return null;
  const path = current.pathname.replace(/\/$/, "");
  const target = wanted.pathname.replace(/\/$/, "");
  const canonicalReel =
    mode === "author" &&
    /^\/(?:[\w.]+\/)?(?:p|reel)\/[\w-]+$/.test(path) &&
    path.split("/").pop() === target.split("/").pop();
  if (path !== target && !canonicalReel) return null;
  if (
    mode.endsWith("Search") &&
    current.searchParams.get("q") !== wanted.searchParams.get("q")
  )
    return null;

  const visible = (el) =>
    !!el &&
    el.getBoundingClientRect().width > 0 &&
    el.getBoundingClientRect().height > 0;
  const scope =
    document.querySelector(
      'main,[role="main"],#main-content-general_search,#main-content-others_homepage',
    ) || document.body;
  if (!scope) return null;
  const text = scope.innerText || "";
  const dialog = [...document.querySelectorAll('[role="dialog"]')]
    .filter(visible)
    .map((el) => el.innerText)
    .join(" ");
  const notice = dialog + " " + text.slice(0, 500);
  if (
    /captcha|verify (?:that )?you(?: are|.re) (?:a )?human|confirm you.re human|unusual activity|security check|drag the slider to/i.test(notice) ||
    visible(document.querySelector('iframe[src*="captcha" i],#captcha_container,[role="dialog"][aria-label*="verification" i]'))
  )
    return { blocked: true };
  if (/please wait a few minutes|too many requests|try again later|rate limit|we restrict certain activity/i.test(notice))
    return { limited: true };
  if (
    /log in to (continue|see|view|search)|sign in to (continue|view)|log into instagram/i.test(
      dialog + " " + text.slice(0, 300),
    ) ||
    visible(document.querySelector('input[type="password"]'))
  )
    return { login: true };
  if (
    /this account is private|these posts are private|this page isn't available|couldn.t find this account/i.test(
      text,
    )
  )
    return { skip: true };

  const links = [...scope.querySelectorAll("a[href]")].filter(
    (a) =>
      a.origin === current.origin &&
      visible(a) &&
      !a.closest(
        'aside,nav,footer,[role="navigation"],[data-e2e*="notification"],[data-e2e*="inbox"]',
      ),
  );
  const paths = links.map((a) => a.pathname);
  if (mode === "ttSearch") {
    return [
      ...new Set(
        paths
          .map((p) => p.match(/^\/@([\w.]+)\/video\/\d+\/?$/)?.[1])
          .filter(Boolean),
      ),
    ].slice(0, bulk ? 36 : 8);
  }
  if (mode === "igSearch") {
    return [
      ...new Set(
        paths.filter((p) => /^\/(?:[\w.]+\/)?(?:p|reel)\/[\w-]+\/?$/.test(p)),
      ),
    ].slice(0, bulk ? 36 : 7);
  }
  if (mode === "author") {
    // Never use comments or the signed-in user's navigation as caption text.
    const ownerLinks = links.filter(
      (a) =>
        /^\/[\w.]+\/?$/.test(a.pathname) &&
        !/^\/(accounts|about|reels|direct|explore|legal|developer|stories|popular|web|privacy|settings|notifications|create|p|reel)\/?$/i.test(
          a.pathname,
        ),
    );
    const heading = scope.querySelector("article h1,h1");
    const owner =
      ownerLinks.find((a) => a.closest("header")) ||
      ownerLinks.find(
        (a) =>
          a.pathname.split("/")[1].toLowerCase() ===
          text.trim().split("\n")[0].trim().toLowerCase(),
      ) ||
      ownerLinks.find((a) => a.closest("article"));
    if (!owner) return null;
    const user = owner.pathname.split("/")[1];
    if (handle && user.toLowerCase() !== handle.toLowerCase()) return null;
    const date =
      scope.querySelector("article time[datetime]")?.getAttribute("datetime") ||
      "";
    // Some Reels show the owner's caption as plain text immediately after
    // their name and the post age. Never fall back to the comments section.
    const lines = text.split("\n").map(s=>s.trim()).filter(Boolean);
    const index = lines.findIndex((s,i)=>i>0 && s===user && /^\d+[smhdwy]$/i.test(lines[i+1]||""));
    const caption = index>0 && index<7 && lines[index+2]?.includes(" ") ? lines[index+2] : "";
    return {
      user,
      caption: (visible(heading) ? heading.innerText.trim() : caption).slice(0, 260),
      published: /^\d{4}-\d\d-\d\dT/.test(date) ? date.slice(0, 10) : "",
    };
  }

  const tt = mode === "ttGrid";
  const count = (str) => {
    const value = (str || "").trim().replace(/\s+([kmb])$/i, "$1");
    if (!/^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?[kmb]?$/i.test(value)) return "";
    return value.replaceAll(",", "");
  };
  const followerLabel = scope.querySelector('[data-e2e="followers-count"]');
  const header =
    scope.querySelector("header")?.innerText || text.slice(0, 1000);
  const match = header.match(/(?:^|\s)([\d,.]+(?:\s*[kmb])?)\s*followers\b/i);
  const followers =
    count(visible(followerLabel) ? followerLabel.innerText : "") ||
    count(match?.[1]) || previousFollowers;
  if (!followers || parseFloat(followers) <= 0) return {pending:"follower count"};

  const posts = [];
  for (const a of links) {
    const match = a.pathname.match(
      tt ? /^\/@([\w.]+)\/video\/(\d+)\/?$/ : /^\/([\w.]+)\/reel\/([\w-]+)\/?$/,
    );
    if (!match || match[1].toLowerCase() !== handle.toLowerCase()) continue;
    const id = match[2];
    if (posts.some((p) => p[0] === id)) continue;
    const box = tt
      ? a.closest('[data-e2e="user-post-item"]') ||
        a.parentElement?.parentElement
      : a;
    if (
      !box ||
      box.querySelector('[aria-label*="Pinned" i],[data-e2e*="pinned"]') ||
      /\bpinned\b/i.test(box.innerText)
    )
      continue;
    const label = box.querySelector('[data-e2e="video-views"]');
    const views = count(visible(label) ? label.innerText : box.innerText);
    if (!views) continue;
    const alt =
      a.querySelector("img")?.alt?.split(" created by")[0].trim() || "";
    const caption = /^(?:reel|video|photo by .+ on .+)$/i.test(alt) ? "" : alt;
    posts.push([id, views, caption.slice(0, 260)]);
    if (posts.length === (bulk ? 36 : 15)) break;
  }
  // The last post, unlike the page footer, is inside the site's scrolling grid.
  if (bulk && scrollGrid && posts.length && posts.length < 36) {
    const last = posts.at(-1)[0];
    links.find(a => a.pathname.replace(/\/$/, "").endsWith("/" + last))
      ?.scrollIntoView({ block: "center", behavior: "instant" });
  }
  return posts.length ? { followers, posts } : {pending:links.length ? "post view counts" : "profile links"};
}

const numeric = (v) =>
  parseFloat(v.replaceAll(",", "")) *
  ({ K: 1e3, M: 1e6, B: 1e9 }[v.toUpperCase().at(-1)] || 1);

async function scan(job) {
  const { platform, queries, send, bulk, seen } = job;
  const tt = platform === "TikTok";
  const base = tt ? "https://www.tiktok.com" : "https://www.instagram.com";
  const profiles = [],
    comparisons = [],
    names = new Set();
  const deadline = Date.now() + 345000;
  let note = "";
  let missing = "";
  let nextNavigation = 0;
  function check() {
    if (job.cancelled) throw Error("Stopped");
    if (Date.now() > deadline)
      throw Error("Time limit reached. Try a narrower topic.");
    if (!job.tab)
      throw Error(
        "Research tab closed. Keep the temporary tabs open while scanning.",
      );
  }
  async function read(path, mode, handle = "") {
    check();
    const expected = base + path;
    if (bulk && Date.now() < nextNavigation) {
      await pause(nextNavigation - Date.now());
      check();
    }
    await chrome.tabs.update(job.tab, { url: expected });
    nextNavigation = Date.now() + 2000;
    const deepGrid = bulk && mode.endsWith("Grid");
    const collected = new Map();
    let scrolls = 0;
    let last = null;
    function halt(message) {
      if (!deepGrid || !last) throw Error(message);
      // Save the already-visible rows, then stop before any more navigation.
      return { ...last, halt: message };
    }
    for (let k = 0; k < 14 + scrolls; k++) {
      await pause(scrolls ? 2000 : 850);
      check();
      const info = await chrome.tabs.get(job.tab);
      // Web apps can keep the load event pending after the grid has rendered.
      // readPage verifies the exact path and query before inspecting the DOM.
      if (!info.url?.startsWith(base + "/"))
        continue;
      const u = new URL(info.url);
      if (/^\/(?:challenge|checkpoint|auth_platform|captcha|verify)(?:\/|$)/i.test(u.pathname))
        return halt("Verification required on " + platform + ". Finish verification before resuming.");
      if (/^\/(?:login|accounts\/login)(?:\/|$)/i.test(u.pathname))
        return halt("Sign in to " + platform + " in Chrome and retry.");
      const scrollGrid = deepGrid && scrolls < 2;
      let res;
      try {
        res = await chrome.scripting.executeScript({
          target: { tabId: job.tab },
          func: readPage,
          args: [mode, handle, expected, bulk, scrollGrid, last?.followers || ""],
        });
      } catch (err) {
        if (/frame.*removed|document.*unloaded/i.test(err.message)) continue;
        throw err;
      }
      const val = res[0]?.result;
      if (val?.blocked)
        return halt("Verification required on " + platform + ". Finish verification before resuming.");
      if (val?.limited)
        return halt("Temporary rate limit on " + platform + ". Try later.");
      if (val?.login)
        return halt("Sign in to " + platform + " in Chrome and retry.");
      if (val?.skip) return null;
      if (!val || val.pending || (Array.isArray(val) && !val.length)) {
        if (scrolls && last) return last;
        const search = bulk && mode.endsWith("Search");
        if (mode.endsWith("Grid") || search) {
          missing = search ? "search results" : val?.pending || "profile page";
          if (k === (bulk ? 3 : 5) && !job.visibleGrid && chrome.windows?.create) {
            check();
            await send({progress:"Waiting for "+missing+" · opening a visible research window"});
            check();
            job.visibleGrid = true;
            // Active in its own window, without moving focus off the dashboard.
            await chrome.windows.create({
              tabId:job.tab, type:"popup", focused:false,
              width:930, height:730, left:tt?10:145, top:tt?15:70
            });
          }
        }
        continue;
      }
      if (deepGrid && val.posts?.length) {
        for (const post of val.posts) {
          if (!collected.has(post[0])) collected.set(post[0], post);
          if (collected.size >= 36) break;
        }
        last = { followers: val.followers, posts: [...collected.values()] };
        if (collected.size >= 36 || !scrollGrid) return last;
        scrolls++;
        continue;
      }
      last = val;
      // Wait briefly for lazy grids and delayed caption headings.
      if (Array.isArray(val) && val.length < 4 && k < 3) continue;
      if (mode === "author" && handle && !val.caption && k < 3) continue;
      if (!val.posts || val.posts.length >= 12 || k >= 7) return val;
    }
    return last;
  }

  try {
    const tab = await chrome.tabs.create({ url: "about:blank", active: false });
    job.tab = tab.id;
    await chrome.tabs.update(job.tab, { muted: true });
    for (const query of queries.slice(0, 2)) {
      check();
      await send({ progress: "Searching for " + query });
      const candidates = await read(
        (tt ? "/search?q=" : "/explore/search/keyword/?q=") +
          encodeURIComponent(query),
        tt ? "ttSearch" : "igSearch",
      );
      let lookups = 0;
      for (const seed of (candidates || []).slice(0, bulk ? 36 : 5)) {
        if (profiles.length >= 5 || names.size >= 8) break;
        let name = tt ? seed : bulk && seed.match(/^\/([\w.]+)\/reel\/[\w-]+\/?$/)?.[1];
        let author;
        if (!tt && !name) {
          if (lookups >= 8) continue;
          lookups++;
          author = await read(seed, "author");
          name = author?.user;
        }
        if (
          !name ||
          !/^[\w.]{1,40}$/.test(name) ||
          !/\w/.test(name) ||
          names.has(name.toLowerCase()) ||
          seen.has(name.toLowerCase())
        )
          continue;
        names.add(name.toLowerCase());
        await send({
          progress:
            "Reading @" +
            name +
            " · " +
            profiles.length +
            " small profiles collected",
        });
        const grid = await read(
          tt ? "/@" + name : "/" + name + "/reels/",
          tt ? "ttGrid" : "igGrid",
          name,
        );
        if (!grid?.posts?.length) continue;
        const profile = {
          platform,
          account: name,
          followers: grid.followers,
          posts: grid.posts,
          observed: new Date().toISOString().slice(0, 10),
        };
        const aboveCap = numeric(grid.followers) > job.cap;
        (aboveCap ? comparisons : profiles).push(profile);
        if (grid.halt) throw Error(grid.halt);
        if (aboveCap) continue;
        if (!tt) {
          const code = seed.split("/").filter(Boolean).at(-1);
          const seedPost = bulk && profile.posts.find(post => post[0] === code);
          if (seedPost && author) {
            if (author.caption) seedPost[2] = author.caption;
            if (author.published) seedPost.push("", "", author.published);
          }
          const sorted = [...profile.posts].sort(
            (a, b) => numeric(b[1]) - numeric(a[1]),
          );
          const targets = bulk
            ? [sorted[0]].filter(post => !post[2])
            : [...new Set([...sorted.slice(0, 3), sorted.at(-1)])];
          for (const post of targets) {
            const info = await read(
              "/" + name + "/reel/" + post[0] + "/",
              "author",
              name,
            );
            if (info?.caption) post[2] = info.caption;
            if (info?.published && !post[5]) post.push("", "", info.published);
          }
        }
      }
      if (profiles.length >= 3 || names.size >= 8) break;
    }
    if (!profiles.length)
      note = comparisons.length
        ? "Only above-cap comparison profiles found."
        : "Could not read "+(missing||"public grids")+". Check sign-in, page language or topic.";
  } catch (err) {
    note = err.message.slice(0, 150);
  } finally {
    if (job.tab) await chrome.tabs.remove(job.tab).catch(() => {});
    if (!job.cancelled)
      await send({
        profiles: profiles.concat(comparisons.slice(0, 1)),
        message: note,
      }).catch(() => {});
  }
}

chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (
    sender.origin !== dashboard ||
    sender.frameId !== 0 ||
    !sender.tab ||
    !["TikTok", "Instagram"].includes(msg?.platform)
  )
    return;
  const key = sender.tab.id + "-" + msg.platform;
  const old = running.get(key);
  if (msg.type === "stop") {
    if (old && old.id === msg.id) old.cancelled = true;
    respond(true);
    return;
  }
  if (
    msg.type !== "start" ||
    typeof msg.id !== "string" ||
    !msg.id ||
    !Array.isArray(msg.queries) ||
    !msg.queries.length ||
    !msg.queries.every(
      (q) => typeof q === "string" && q.trim().length > 0 && q.length <= 160,
    )
  ) {
    respond({ error: "Invalid social search. Check the app URL or topic." });
    return;
  }
  if (old && !old.cancelled) {
    respond(
      old.id === msg.id
        ? true
        : { error: "Another search is still running in this tab." },
    );
    return;
  }
  const send = (data) =>
    chrome.tabs.sendMessage(sender.tab.id, {
      id: msg.id,
      platform: msg.platform,
      ...data,
    });
  const cap = Number(msg.cap) > 0 ? Number(msg.cap) : 25000;
  const bulk = msg.bulk === true;
  const seen = new Set();
  if (bulk && Array.isArray(msg.seen)) {
    for (const name of msg.seen) {
      if (typeof name === "string" && /^@?[\w.]{1,40}$/.test(name))
        seen.add(name.replace(/^@/, "").toLowerCase());
    }
  }
  const job = {
    id: msg.id,
    queries: msg.queries,
    platform: msg.platform,
    send,
    cap,
    bulk,
    seen,
    dashboardTab: sender.tab.id,
  };
  running.set(key, job);
  respond(true);
  scan(job).finally(() => {
    if (running.get(key) === job) running.delete(key);
  });
});

chrome.tabs.onRemoved.addListener((id) => {
  for (const job of running.values()) {
    if (job.dashboardTab === id) job.cancelled = true;
    if (job.tab === id) job.tab = null;
  }
});

// A user who takes over a research tab keeps it. Never navigate it away or close it.
chrome.tabs.onActivated.addListener(({ tabId }) => {
  for (const job of running.values()) {
    if (job.tab === tabId && !job.visibleGrid) {
      job.tab = null;
      chrome.tabs.update(tabId, { muted: false }).catch(() => {});
    }
  }
});
