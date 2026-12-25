# Content Engine

Find short videos that outperform a small creator’s usual reach, study the timing, then make a vertical edit using footage you own. Run the workflow on your computer. Each person uses their own browser and local files.

| Stage | Tool | What you get |
| --- | --- | --- |
| Discover | [Format Scout](#start-the-dashboard) | A dashboard for any public app URL, with creator comparisons and links to source posts |
| Compare | [Recent outliers](#find-recent-outliers) | Videos above 100K views and at least 3× the creator’s median, with a 14-day window |
| Inspect | [Frame Lab](#analyze-the-scorcery-picks) | Local MP4 frame stepping and a Scorcery-specific reference workflow |
| Produce | [Studio](docs/studio.md) | A 9:16 H.264 MP4 with editable captions, branding and optional WAV effects |
| Adapt | [Four Scorcery recipes](recipes/scorcery/) | A one-word challenge, timed quiz, comedy reaction and stacked comparison |

## Try it offline

Start with Python 3.10 or later. The research demo needs no account or API key.

```sh
git clone https://github.com/davidrew22/content-engine.git
cd content-engine
python scripts/social.py examples/demo.json demo.csv
python scripts/scout.py demo.csv --topic "Demo game" --out runs/demo
```

Open `runs/demo/report.html` to see eight fictional posts and three hits. Use `python app.py` for live research. Use the following commands for a video preview with a moving test pattern. This optional step requires FFmpeg with libx264 and ffprobe on PATH.

```sh
python -m pip install -r requirements.txt
python studio.py examples/reaction.json --demo --width 360 --out runs/preview.mp4
```

To make your own edit, replace `--demo` with `--video media/recording.mp4` and edit [the timing sheet](examples/reaction.json). [Studio instructions](docs/studio.md) cover sound design, editing and 4K output. Research and rendering are separate steps. You choose the idea and supply the recording.

Use the repository's **Code → Download ZIP** option if you prefer to skip Git. Extract it and run the Python commands from the extracted folder.

## Research workflow

Paste a public app URL to find small creators who repeatedly reach beyond their follower count. The local dashboard compares content formats on YouTube Shorts, TikTok and Instagram Reels. Each opportunity includes source posts, an original hook, three shots to film and a metric to test.

## Start the dashboard

Use **Python 3.10 or later**. The web app and YouTube collector use the Python standard library. No API key, frontend build or Codex session is required.

On Windows, double-click `Start-Scout.cmd`. Alternatively, run this from the repository root on Windows, macOS or Linux.

```sh
python app.py
```

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)**. Use this exact address so the server and Chrome extension recognize each other. Leave the server running while you use the dashboard. Press Ctrl+C in the terminal to stop it.

### Find recent outliers

**100K+ Outliers** shows videos published today or in the previous 13 calendar days. It requires 100,000 views, at least 3× the median of the creator's other sampled videos on that platform, at least eight sampled posts and at most 25,000 followers or subscribers (or your lower scan cap). Older and undated posts contribute to that comparison only. The repeat filter counts qualifying videos within the same 14 days.

The dashboard checks public post metadata in the background for otherwise qualifying videos. It skips missing or ambiguous dates and never substitutes the collection date. A blocked metadata source stops receiving requests for that server session. The post library retains the full sample. CSV exports from the outlier tab reflect its current filters.

### Analyze the Scorcery picks

For public frame analysis install the optional dependencies in the same Python environment as the dashboard.

```sh
python -m pip install -r requirements-frames.txt
```

Starting the app also starts Frame Lab on the loopback address at port 8766. Choose **100K+ Outliers → Scorcery picks** to queue up to five examples. **Analyze picks** opens their timelines. The lab can also run separately with `python frame_lab.py` alongside an older dashboard. In that mode opening the lab queues the batch.

- Instagram uses video-only byte ranges from supported public embedded MP4s. Each decoded frame is compared with its predecessor. The filmstrip contains representative stills. Peaks can be motion, flashes or cuts.
- YouTube uses public storyboard previews with approximate times. Missing visual access, including TikTok, requires a local file. **Inspect local MP4** supports non-fragmented H.264 MP4s up to 180 seconds and 240 MiB in browsers with WebCodecs. Local files stay in the browser and support individual frame stepping.
- Five initial posts have editorial observations and Scorcery shooting plans. Other clips receive measured visual differences and suggested pacing. The automated pass does not identify subjects or transcribe dialogue. Audio is excluded.
- Remote visual measurements and small stills are cached in the ignored `runs/frames/` folder. JSON export omits the stills. The service accepts only video identifiers present in a saved Scorcery scan.

### Connect TikTok and Instagram once

You can run YouTube alone immediately. To include TikTok and Instagram, install the bundled extension in the Chrome profile you use for research.

1. Open `chrome://extensions` and enable **Developer mode**.
2. Select **Load unpacked** and choose the repository’s [extension](extension/) folder containing `manifest.json`. The dashboard’s **Connections** panel shows the folder path.
3. Sign in on the platform websites if prompted. Keep passwords and session cookies in Chrome.
4. Reload the dashboard in that Chrome profile. Check **Connections** before starting a new scan.

During a scan, the extension opens muted background tabs, reads visible search results, public profile counts and available captions, then sends observations back to the dashboard. Leave those tabs in the background. Selecting a research tab transfers control to you and can interrupt collection. If an inactive tab fails to load view counts, Format Scout moves that research tab to a temporary window. Leave the window open until the scan finishes. After changing extension files, reload the extension in Chrome and refresh the dashboard.

## Run a scan

1. Paste a public product homepage or app store URL. For example, try `https://scorcery.io/`.
2. In **Scan settings**, select platforms and adjust thresholds if needed. Format Scout uses public page metadata to choose search terms. For a sparse or ambiguous page, supply up to three comma-separated topics, most relevant first. For Scorcery, try `browser games, daily game challenge, wizard game`.
3. Select **Run scan**. Keep the dashboard open while the sources run in parallel. One scan can run at a time. If a platform needs sign-in or limits access, completed sources remain visible. Resolve the problem on that platform before starting a fresh scan.
4. Open **Opportunities** to compare formats, **Creators** to check consistency and **Post library** to inspect the evidence. Use **History** to revisit saved scans or **Export CSV** for further analysis.

Scans are saved locally in `runs/web/`, including the submitted URL, search terms, public post links and measurements. Use public links without private tokens. The product site receives a page request and the selected platforms receive the search queries. This is a single-user, loopback-only app. A clean checkout contains no private research history.

## Interpret the evidence

By default, qualifying accounts have **at most 25,000 followers**, at least **eight sampled posts**, at least **three hits** and a **20% or higher hit rate**. Each hit needs at least **10,000 views** and **three times the follower count**. For example, a creator with 6,000 followers needs 18,000 views per hit.

Supply reflects how many sampled creators and posts use a format. Demand is estimated from hits on qualifying accounts. Two or more hits from each of two qualifying creators provide stronger evidence than several hits from one creator. Check audience fit and compare a successful post with a weaker one before filming.

- Public grids are selective and counts can be rounded. Missing dates make comparisons across post ages uncertain. Low observed supply alone cannot establish market scarcity.
- The extension checks up to two queries per platform and samples up to five small profiles plus an optional larger comparison. Platform layouts, language, sign-in requirements and rate limits affect coverage.
- Format labels come from available titles, captions and annotations. Briefs use editable rules and templates. Verify actual timing, visuals and sound in the source before relying on an inferred format.

## Optional command-line tools

The offline demo also writes `accounts.csv`, `patterns.csv`, `posts.csv` and a `review.csv` shortlist in `runs/demo`.

### Live YouTube collection and CSV imports

```sh
python scripts/discover.py "daily browser games" "creative puzzle games" --out runs/games
python scripts/scout.py runs/games/sample.csv --topic "Daily games" --out runs/games/results
```

Use a fresh output directory for each collection. Inspect `coverage.csv` and `run.json` for omissions. For TikTok or Instagram observations, convert the demo JSON schema with `social.py` or follow the [Codex browser workflow](browser.md). The CLI itself does not sign in to social platforms.

Pass multiple CSV files to `scout.py` to compare platforms. Required columns are `platform,account,followers,views,title,url`. Use stable creator IDs, whole counts and canonical URLs. Optional columns include `format,style,published,hook,payoff,basis`. Use `python scripts/scout.py --help` for thresholds and date filtering.

### Visual review

Install Pillow for preview sheets. Local videos also require `ffmpeg` and `ffprobe` on PATH.

```sh
python -m pip install -r requirements.txt
python scripts/visuals.py runs/games/results/review.csv --out runs/games/previews
python scripts/visuals.py my-video.mp4 --out runs/local
```

## Development

| Path | Purpose |
| --- | --- |
| [app.py](app.py) | Local server, scan lifecycle, source validation and history |
| [web/](web/) | Dashboard HTML, CSS and JavaScript |
| [extension/](extension/) | Chrome bridge and social collectors |
| [scripts/product.py](scripts/product.py) | Public URL checks, metadata and search phrases |
| [scripts/ideas.py](scripts/ideas.py) | Category-specific hooks, shots and measurement ideas |
| [scripts/](scripts/) | Discovery, scoring, reporting and visual review |
| [tests/](tests/) | Offline Python and Node.js tests |

Run the checks from the repository root. The extension tests use Node.js 18 or later with simulated browser fixtures. Live platform access still needs a real browser check.

```sh
python tests/smoke.py
python -m unittest discover -s tests -p "test_*.py"
node --test tests/extension.js tests/outliers.js tests/frame-file.js
```

Keep credentials, media, scan data and generated reports out of commits. Use synthetic fixtures for regression tests.

### Optional Codex skill

Copy [SKILL.md](SKILL.md), [browser.md](browser.md), [agents/](agents/) and [scripts/](scripts/) into a folder named `format-scout` under your Codex skills directory. Refresh that copy after changes. Invoke `$format-scout` with a product URL, audience and desired outcome.

## Large scans

In Scan settings, select Large scan and choose the number of unique videos per platform. The default is 10,000 per selected platform, or 30,000 across all three. Targets are goals. Platform limits, search coverage and duplicate results can leave a scan short.

Keep the computer awake, the local server running and the dashboard open in Chrome. TikTok and Instagram use the extension and can open temporary windows. Leave them visible and allow each to finish. Each platform runs independently. A full scan can take days.

**Continuous mode** is optional. Turn it on in Scan settings or in the open large scan. The next social batch starts about six seconds after new videos are saved. Empty or duplicate batches cause progressively longer waits, up to 15 minutes. Standard mode pauses after three empty batches. Continuous mode moves to the next topic, retries temporary interruptions and restores interrupted work when the server reopens. The app leaves system power settings and startup unchanged. Manual pauses survive a restart.

With extension 1.1.0, large scans skip previously saved accounts and read up to 36 unpinned posts per profile across the initial grid and two scrolls. Instagram uses available captions and checks the most viewed Reel if its caption is missing. To upgrade an existing unpacked installation, reload Format Scout on Chrome's Extensions page and refresh the dashboard. The older 1.0.1 collector still works with a limit of 15 posts per profile.

Temporary rate limits trigger a cooldown in continuous mode. The older extension combines verification and rate-limit messages, so a second consecutive ambiguous warning pauses the source. Explicit login and verification prompts always pause it. Resolve the prompt on the site before resuming. Each source stops at its own goal or when its finite topic list runs out.

Use **Refresh report** to analyze the latest saved rows before exporting. Live counts include comparison profiles above the follower cap. Repeat-performer rankings exclude those profiles. The sample includes recent posts by discovered accounts, which can cover other subjects. Counts refer to video URLs and public metrics. Formats use titles or captions where available. No video files are downloaded.

**Pause scan** preserves completed batches. After reopening the server or resolving a platform issue, open the scan from History and select **Resume paused sources**. Keep the entire ignored runs/web directory together when backing up. Each large scan has JSON settings and a SQLite video inventory, plus YouTube discovery checkpoints in its own subdirectory. Each platform and video ID pair counts once per scan.
