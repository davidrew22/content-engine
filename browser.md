# Public social collection

Use the supported browser interface with visible, public research pages. Do not access private messages or extract credentials. Follow the browser’s live documentation. Open one focused keyword search per platform, e.g. TikTok /search?q=... and Instagram /explore/search/keyword/?q=... . Confirm results. Follow visible creator links. On Instagram the author is often inside a Reel. Check the profile bio before matching similar handles across platforms.

1. Choose at least three relevant profiles per available platform when possible, including a less successful comparison. Record follower count from the profile, separate from likes or following. Note why any account is above cap or too small a sample.
2. Use the latest TikTok grid and the Instagram Reels tab. Wait for rendered view labels. Exclude pins or disclose them. Use the first 12–15 consecutive eligible posts, including failures. Record post URL, displayed views and visible caption. Never substitute likes for views. Scope extraction to the selected creator's visible grid.
3. If allowed by the browser interface, after checking the actual rendered links, a read-only DOM expression for a profile grid is:

```js
name => Array.from(document.links).filter(a =>
  a.getBoundingClientRect().width > 0 &&
  (a.pathname.startsWith('/@'+name+'/video/') ||
   a.pathname.startsWith('/'+name+'/reel/'))
).slice(0,15).map(a => [
  a.pathname.split('/').filter(Boolean).pop(),
  a.pathname.includes('/video/') ? a.parentElement.parentElement.innerText.trim() : a.innerText.trim(),
  a.querySelector('img')?.alt || ''
])
```

Verify a few labels against rendered counts. Empty strings or mixed text require reinspection. Use only public post metadata. Summarize captions in your own words. Leave format empty if the grid lacks evidence. Review the top posts and misses directly, with actual visual observations when possible.

4. Save an array like the following in RUN/profiles.json. Each post contains ID, views, optional summarized caption, format, style, ISO publication date. The example is synthetic.

```json
[{"platform":"Instagram","account":"example","followers":"1.2K","observed":"2026-01-03","posts":[["exampleID","25K","Blind test","Blind comparison","Split screen","2026-01-02"]]}]
```

Use TikTok or Instagram as platform, handle without @. Convert with `python scripts/social.py RUN/profiles.json RUN/social.csv`. Each platform is screened separately. Canonical links assume TikTok video and Instagram Reel posts. For other post types or network exports, use direct CSV input. Browser collection requires Codex and available access each time. It does not run from the standalone Python CLI.
