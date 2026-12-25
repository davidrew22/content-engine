// The port is checked here and in worker.js because Chrome match patterns omit ports.
if (window.top === window && location.origin === "http://127.0.0.1:8765") {
  const send = (data) =>
    window.postMessage({ ...data, source: "scout-extension" }, location.origin);
  window.addEventListener("message", async (event) => {
    if (
      event.source !== window ||
      event.origin !== location.origin ||
      event.data?.source !== "scout-dashboard"
    )
      return;
    const { type, id, platform, queries, cap, bulk, seen } = event.data;
    if (type === "ping") return send({ type: "ready", version: chrome.runtime.getManifest().version });
    if (!["start", "stop"].includes(type)) return;
    try {
      const reply = await chrome.runtime.sendMessage({
        type,
        id,
        platform,
        queries,
        cap,
        bulk: bulk === true,
        seen: bulk === true && Array.isArray(seen) ? seen : [],
      });
      if (reply?.error)
        send({ id, platform, profiles: [], message: reply.error });
    } catch {
      send({
        id,
        platform,
        profiles: [],
        message: "Extension disconnected. Reload the dashboard.",
      });
    }
  });
  chrome.runtime.onMessage.addListener((data) => send(data));
  send({ type: "ready", version: chrome.runtime.getManifest().version });
}
