"""Local Format Scout dashboard and scan API. Start with python app.py."""
import csv
import datetime
import json
import re
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from product import address, describe
from scout import analyze, label, UNKNOWN
from social import normalize
from inventory import inventory, seen_accounts
import publication
import frame_lab

HOME = ROOT / 'runs' / 'web'
SAMPLE = ROOT / 'runs' / 'scorcery' / 'posts.csv'
ORIGIN = 'http://127.0.0.1:8765'
PLATFORMS = ['YouTube', 'TikTok', 'Instagram']
ACTIVE = {'Waiting', 'Searching', 'Reading page'}
LOCK = threading.RLock()
CHANGES = threading.Condition(LOCK)
JOBS = {}
PROCESSES = {}
DATE_QUEUE = set()
LAB = None
JOB_TIMEOUT = 480
FILES = {
    '/': ('index.html', 'text/html'),
    '/app.js': ('app.js', 'text/javascript'),
    '/styles.css': ('styles.css', 'text/css'),
    '/logo.svg': ('logo.svg', 'image/svg+xml'),
}
POST_URLS = {
    'YouTube': r'https://www\.youtube\.com/shorts/([\w-]{11})',
    'TikTok': r'https://www\.tiktok\.com/@[\w.]+/video/([\w-]+)',
    'Instagram': r'https://www\.instagram\.com/[\w.]+/reel/([\w-]+)/?',
}


def stamp():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def save(j):
    if not re.fullmatch(r'(?:scorcery|[a-f0-9]{32})', j['id']):
        raise ValueError('Invalid run identifier.')
    path = HOME / (j['id'] + '.json')
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(j, ensure_ascii=False, allow_nan=False), encoding='utf8')
    # Windows readers can briefly hold the destination without delete sharing.
    for attempt in range(8):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.05 * (attempt + 1))
    with CHANGES:
        CHANGES.notify_all()


def compact(r):
    return {k: r.get(k, '') for k in (
        'platform', 'creator', 'account', 'followers', 'views', 'title', 'url',
        'format', 'style', 'published', 'basis', 'query', 'observed'
    )}


def unique(rows):
    """Keep one canonical post per platform, even when handles differ."""
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('platform'), str):
            continue
        platform = row['platform']
        if platform not in POST_URLS:
            continue
        match = re.fullmatch(POST_URLS[platform], str(row.get('url', '')), re.ASCII)
        if not match or (platform, match[1]) in seen:
            continue
        try:
            n, v = int(row['followers']), int(row['views'])
        except (ValueError, KeyError, OverflowError, TypeError):
            continue
        if not 0 < n <= 10**12 or not 0 <= v <= 10**15:
            continue
        r = compact(row)
        r.update(followers=n, views=v)
        if not r['account'] or any(not isinstance(val, str) for k, val in r.items()
                                    if k not in ('followers', 'views')):
            continue
        seen.add((platform, match[1]))
        yield r


def active(j):
    return any(s['state'] in ACTIVE for s in j['sources'].values())


def change(j, p, state, detail='', rows=None):
    with LOCK:
        if j['sources'][p]['state'] not in ACTIVE:
            return
        j['sources'][p].update(state=state, detail=detail[:240])
        if rows:
            j['rows'].extend(rows)
            DATE_QUEUE.add((j['id'], p))
        j['version'] += 1
        save(j)


def stop(j, state='Stopped', detail='Stopped by user'):
    with LOCK:
        proc = PROCESSES.get(j['id'])
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        for p in j['sources']:
            change(j, p, state, detail)


def expire(j):
    if j.get("target"):
        return bulk_expire(j)
    if active(j) and time.time() - datetime.datetime.fromisoformat(j['created']).timestamp() > JOB_TIMEOUT:
        stop(j, 'Interrupted', 'Scan timed out. Keep the dashboard open and try again.')


def summary(j):
    expire(j)
    return dict(id=j['id'], name=j['name'], created=j['created'], count=sum(s['count'] for s in j['sources'].values()) if j.get('target') else len(j['rows']),
                target=j.get('target', 0), continuous=j.get('continuous', False),
                dating=any(key == j['id'] for key, _ in DATE_QUEUE), datedVersion=j.get('datedVersion', 0),
                active=active(j), cap=j['cap'], version=j['version'], sources=deepcopy(j['sources']), queries=j['queries'])


def infer(r):
    if r['format'] and r['format'] != UNKNOWN:
        return r['format']
    t = r['title'].lower()
    for pat, name in [
        (r'\b(today.s|daily|every day|a day)\b', 'Daily challenge'),
        (r'\b(new|added|update|launch|released|introducing)\b', 'Feature reveal'),
        (r'\b(try|play|join|download) (my|this|now|free|it)\b', 'Play invitation'),
        (r'\b(website|browser|no download|no install|free app)', 'Browser access'),
        (r'\b(stop|never|don.t|mistake|secret|nobody|hidden)\b', 'Curiosity'),
        (r'\b(building|built|made|created) (my|a|this|an)\b', 'Build story'),
        (r'\b(hack|tips?|tricks?|guide|explained)\b', 'Quick tip'),
    ]:
        if re.search(pat, t):
            return name
    return label(t)


def report(j):
    from ideas import idea
    cfg = SimpleNamespace(cap=j['cap'], minimum=8, hits=3, rate=.2, floor=j['floor'], multiple=j['multiple'])
    rows = inventory(HOME, j, read=True) if j.get('target') else list(unique(j['rows']))
    for r in rows:
        n, v = r['followers'], r['views']
        fmt = infer(r)
        basis = r['basis'] if r['format'] == fmt and r['basis'] else 'title inference'
        if r['basis'] == 'grid only' and fmt == UNKNOWN:
            basis = 'grid only'
        r.update(hit=int(v >= max(cfg.floor, cfg.multiple*n)), ratio=round(v/n, 2), format=fmt, basis=basis)
    accounts, patterns, _ = analyze(rows, cfg)
    for pattern in patterns:
        pattern['idea'] = idea(j, pattern)
    return dict(j, rows=rows, accounts=accounts, patterns=patterns)


def yt(j):
    out = HOME / j['id']
    # Keep user-provided search terms after "--" so they are never parsed as CLI switches.
    args = [sys.executable, str(ROOT / 'scripts/discover.py'), '--out', str(out), '--seeds', '10',
            '--ceiling', str(j['cap']), '--', *j['queries']]
    try:
        with LOCK:
            if j['sources']['YouTube']['state'] not in ACTIVE:
                return
            change(j, 'YouTube', 'Searching', 'Looking up channels and recent Shorts')
            proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
            PROCESSES[j['id']] = proc
        try:
            if proc.wait(timeout=170):
                raise ValueError('Collector did not complete.')
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            change(j, 'YouTube', 'Unavailable', 'YouTube timed out. Try fewer topics.')
            return
        finally:
            with LOCK:
                PROCESSES.pop(j['id'], None)
        with (out / 'sample.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(unique(csv.DictReader(f)))
        if not rows:
            raise ValueError('No valid posts.')
        count = len({r['account'] for r in rows})
        change(j, 'YouTube', 'Complete', f'{len(rows)} posts from {count} channels', rows)
    except (OSError, ValueError, csv.Error, subprocess.SubprocessError):
        change(j, 'YouTube', 'Unavailable',
               'No readable channel histories. YouTube may be limiting access. Try later or change topics.')


def run(j, topic, target=None):
    try:
        profile = describe(target or j['url'], topic)
        json.dumps(profile, ensure_ascii=False).encode('utf8')
        with LOCK:
            if not active(j):
                return
            j.update(profile)
            if j.get('target'):
                bulk_start(j)
            j['version'] += 1
            save(j)
    except Exception as err:
        for p in j['sources']:
            change(j, p, 'Unavailable', str(err) if isinstance(err, ValueError)
                   else 'Unable to read this page. Try adding a topic.')
        return
    if 'YouTube' in j['sources']:
        (bulk_yt if j.get('target') else yt)(j)


def thresholds(d):
    try:
        values = (d.get('cap', 25000), d.get('floor', 10000), d.get('multiple', 3))
        if any(isinstance(v, bool) for v in values):
            raise ValueError()
        cap, floor, multiple = int(str(values[0])), int(str(values[1])), float(values[2])
        if 1 <= cap <= 10000000 and 1 <= floor <= 1000000000 and 0 < multiple <= 10000:
            return cap, floor, multiple
    except (ValueError, TypeError, OverflowError):
        pass
    raise ValueError('Check the scan thresholds.')


def start(d):
    if not isinstance(d.get('url'), str) or not isinstance(d.get('topic', ''), str):
        raise ValueError('Enter an app URL and optional search topics.')
    url = address(d['url'])
    platforms = d.get('platforms')
    if not isinstance(platforms, list) or not platforms or any(p not in PLATFORMS for p in platforms):
        raise ValueError('Select at least one supported platform.')
    cap, floor, multiple = thresholds(d)
    target = d.get('target', 0)
    if type(target) is not int or (target and not 1000 <= target <= 100000):
        raise ValueError('Choose 1,000 to 100,000 videos per platform.')
    with LOCK:
        for previous in JOBS.values():
            expire(previous)
            if active(previous):
                raise ValueError('A scan is already running. Open it from History or wait for it to finish.')
        sources = {}
        for p in platforms:
            if p != 'YouTube' and d.get('bridge') is not True:
                sources[p] = dict(state='Connect', detail='Install the Chrome extension, then start a new scan.')
            else:
                sources[p] = dict(state='Waiting', detail='Reading the app page')
        if all(s['state'] == 'Connect' for s in sources.values()):
            raise ValueError('Connect the Chrome extension for Instagram and TikTok.')
        j = dict(id=uuid.uuid4().hex, created=stamp(), name=urlsplit(url).hostname,
                 url=url.split('?')[0], queries=[], description='', sources=sources, rows=[],
                 cap=cap, floor=floor, multiple=multiple, version=1)
        if target:
            j['continuous'] = d.get('continuous') is True
            j['target'] = target
            for source in sources.values():
                source.update(cursor=0, attempt=0, count=0, accounts=0, updated=time.time())
            inventory(HOME, j)
        save(j)
        JOBS[j['id']] = j
        threading.Thread(target=run, args=(j, d.get('topic', '')[:220], url), daemon=True).start()
        return j['id']


def social_rows(platform, profiles):
    if not isinstance(profiles, list) or len(profiles) > 12:
        raise ValueError('Unexpected profile count.')
    rows = []
    for obj in profiles:
        if not isinstance(obj, dict) or obj.get('platform') != platform:
            raise ValueError('Platform mismatch.')
        handle = obj.get('account')
        posts = obj.get('posts')
        if (not isinstance(handle, str) or not re.fullmatch(r'[\w.]{1,50}', handle, re.ASCII)
                or not handle.strip('.') or not isinstance(posts, list) or len(posts) > 40):
            raise ValueError('Invalid public profile.')
        for post in posts:
            if (not isinstance(post, list) or not 2 <= len(post) <= 6
                    or not isinstance(post[0], str) or not 1 <= len(post[0]) <= 64
                    or any(not isinstance(x, str) or len(x) > 2000 for x in post[2:])):
                raise ValueError('Invalid public post.')
        for r in normalize([dict(obj, account=handle.lower())]):
            r['basis'] = 'caption' if r['title'] != 'Caption not inspected' else 'grid only'
            r['query'] = str(obj.get('query', ''))[:70]
            rows.append(r)
    return list(unique(rows))


def submit(j, d):
    p = d['platform']
    if p not in ('Instagram', 'TikTok') or p not in j['sources']:
        raise ValueError('Invalid source.')
    with LOCK:
        expire(j)
        if j['sources'][p]['state'] not in ACTIVE:
            return  # A late reply cannot change a completed or canceled scan.
        if not j['queries']:
            raise ValueError('Wait for the app profile before submitting posts.')
        if j.get('target'):
            return bulk_submit(j, d, p)
        if d.get('progress'):
            change(j, p, 'Searching', str(d['progress']))
            return
        rows = social_rows(p, d.get('profiles', []))
        msg = str(d.get('message', ''))[:150]
        count = len({r['account'] for r in rows})
        detail = f'{len(rows)} posts from {count} profiles. ' if rows else ''
        change(j, p, 'Complete' if rows else 'Unavailable',
               detail + (msg or ('' if rows else 'No public counts. Check sign-in and try another topic.')), rows)


def checkpoint(j, p, state, detail):
    s = j['sources'][p]
    s.update(state=state, detail=detail[:240], updated=time.time())
    j['version'] += 1
    save(j)


def queue_next(j, p, delay=0):
    s = j['sources'][p]
    if s['count'] >= j['target']:
        checkpoint(j, p, 'Complete', 'Unique video goal reached.')
        return
    if s['cursor'] >= len(j['topics']):
        checkpoint(j, p, 'Exhausted', 'No more search topics. Target not reached.')
        return
    s.update(query=j['topics'][s['cursor']], ready=time.time()+delay if delay else 0)
    checkpoint(j, p, 'Searching' if delay else 'Waiting',
               f'Next search in {delay} seconds.' if delay else 'Ready for '+s['query'])


def bulk_submit(j, d, p):
    s = j['sources'][p]
    if (s.get('ready') or d.get('cursor') != s['cursor'] or d.get('attempt') != s['attempt']):
        return
    if d.get('progress'):
        if str(d['progress']).startswith('Searching for '):
            s['profilesRead'] = 0
        elif str(d['progress']).startswith('Reading @'):
            s['profilesRead'] = s.get('profilesRead', 0) + 1
        checkpoint(j, p, 'Searching', str(d['progress']))
        return
    rows = social_rows(p, d.get('profiles', []))
    for row in rows:
        row['query'] = s['query']
    before = s['count']
    inventory(HOME, j, rows)
    msg = str(d.get('message') or '')[:150]
    gained = s['count'] - before
    if gained:
        DATE_QUEUE.add((j['id'], p))
    s['lastBatch'] = dict(query=s['query'], added=gained, inspected=s.get('profilesRead', 0),
                          profiles=len(d.get('profiles') or []), note=msg, finished=stamp())
    s['empty'] = 0 if gained else s.get('empty', 0)+1
    if s['count'] >= j['target']:
        checkpoint(j, p, 'Complete', 'Unique video goal reached.')
    elif msg and not msg.startswith(('Only above-cap', 'Could not read')):
        handle_failure(j, p, msg)
    else:
        s['cursor'] += 1
        s.update(failures=0, ambiguous=False)
        s['missingSearch'] = 0 if rows or s.get('profilesRead') else s.get('missingSearch', 0)+1
        if s['empty'] >= 3 and not j.get('continuous'):
            checkpoint(j, p, 'Paused', 'Three empty batches. Check the site or search topics.')
        else:
            # Duplicate or sparse profiles are different from the site not loading.
            # Explicit rate limits and verification use handle_failure instead.
            if gained:
                delay = 6
            elif rows or s.get('profilesRead'):
                delay = min(60, 10 * s['empty'])
            else:
                delay = min(900, 15 * 2**min(6, s['missingSearch']-1))
            queue_next(j, p, delay)


def retry_source(j, p, message, *, rate=False, ambiguous=False):
    """Back off transient failures, never auto-submit a login or challenge."""
    s = j['sources'][p]
    if not j.get('continuous') or (ambiguous and s.get('ambiguous')):
        checkpoint(j, p, 'Paused', message)
        return
    if ambiguous:
        s['ambiguous'] = True
    s['failures'] = min(6, s.get('failures', 0)+1)
    delay = min(14400, (900 if rate else 60) * 2**(s['failures']-1))
    since = s['updated'] if s['state'] == 'Paused' else time.time()
    s.update(ready=max(time.time(), since+delay), attempt=s['attempt']+1)
    checkpoint(j, p, 'Searching', message + ' Cooling down before retry.')


def handle_failure(j, p, msg):
    if msg.startswith('Verification or rate limit'):
        # The original extension cannot distinguish these. Allow only one
        # delayed recheck, then wait for the user if the warning persists.
        retry_source(j, p, msg, rate=True, ambiguous=True)
    elif msg.startswith('Temporary rate limit'):
        retry_source(j, p, msg, rate=True)
    elif msg.startswith(('Time limit reached', 'Another search is still running',
                         'Extension disconnected', 'Frame with ID', 'No tab with id',
                         'The message port closed', 'The tab was closed')):
        retry_source(j, p, msg)
    else:
        checkpoint(j, p, 'Paused', msg)


def continuous_mode(j, enabled):
    with LOCK:
        if not j.get('target') or type(enabled) is not bool:
            raise ValueError('Choose a large scan and a valid continuous mode.')
        if enabled and any(other is not j and active(other) for other in JOBS.values()):
            raise ValueError('Another scan is running.')
        j['continuous'] = enabled
        for p, s in j['sources'].items():
            if s['state'] == 'Paused' and enabled and p != 'YouTube':
                if s['detail'].startswith('Three empty batches'):
                    s.update(empty=0, attempt=s['attempt']+1)
                    queue_next(j, p)
                else:
                    handle_failure(j, p, s['detail'])
            elif not enabled and s.get('ready') and s['state'] in ACTIVE and s.get('failures'):
                checkpoint(j, p, 'Paused', 'Automatic retries turned off.')
        j['version'] += 1
        save(j)


def launch_youtube(j):
    s = j['sources']['YouTube']
    s['ready'] = 0
    checkpoint(j, 'YouTube', 'Waiting', 'Restarting YouTube collection')
    threading.Thread(target=bulk_yt, args=(j,), daemon=True).start()


def restore_continuous(j):
    """Resume interrupted work only. Preserve pauses, challenges and cooldowns."""
    if not j.get('continuous') or not j.get('topics'):
        return
    for p, s in j['sources'].items():
        if s['state'] != 'Interrupted':
            continue
        s['attempt'] += 1
        if p != 'YouTube' and not s.get('failures') and s.get('empty') and s.get('ready'):
            # Migrate legacy inter-query waits only, never an access cooldown.
            if 'lastBatch' not in s:
                s['ready'] = min(s['ready'], time.time()+60)
        if s['count'] >= j['target']:
            checkpoint(j, p, 'Complete', 'Unique video goal reached.')
        elif s.get('ready', 0) > time.time():
            checkpoint(j, p, 'Searching', 'Waiting for saved cooldown.')
        elif p == 'YouTube':
            launch_youtube(j)
        else:
            queue_next(j, p)


def can_date(j, p):
    s = j['sources'][p]
    return s['state'] in ACTIVE | {'Complete'} and not s.get('failures')


def record_date(j, row, day):
    with LOCK:
        if j.get('target'):
            publication.persist(HOME / (j['id'] + '.sqlite3'), row, day)
        else:
            for post in j['rows']:
                if post['url'] == row['url'] and not post.get('published'):
                    post['published'] = day
        j['datedVersion'] = j.get('datedVersion', 0) + 1
        j['version'] += 1
        save(j)


def check_dates():
    # Do public metadata requests outside the collector lock. Group work by
    # source so a busy or cooling platform cannot hold up a different one.
    attempted, blocked = set(), set()
    while True:
        time.sleep(2)
        with LOCK:
            work = list(DATE_QUEUE)
        for key, p in work:
            with LOCK:
                j = JOBS[key]
                if j['sources'][p]['state'] in ACTIVE and j['sources'][p].get('failures'):
                    continue
                DATE_QUEUE.discard((key, p))
                if p in blocked or not can_date(j, p):
                    continue
                rows = None if j.get('target') else list(unique(j['rows']))
            try:
                if rows is None:
                    rows = inventory(HOME, j, read=True)
                pending = publication.candidates((r for r in rows if r['platform'] == p), j['cap'])
                for row in pending:
                    ident = (key, row['url'])
                    if ident in attempted:
                        continue
                    with LOCK:
                        if not can_date(j, p):
                            DATE_QUEUE.add((key, p))
                            break
                        DATE_QUEUE.add((key, p))  # keep the UI polling while checking
                    attempted.add(ident)
                    try:
                        day = publication.lookup(row)
                        if day:
                            record_date(j, row, day)
                    except publication.HTTPError as exc:
                        if exc.code in (403, 429):
                            blocked.add(p)
                            break
                    except (OSError, ValueError) as exc:
                        print('Date unavailable:', p, type(exc).__name__, file=sys.stderr)
                    time.sleep(1)
            except (sqlite3.Error, OSError, ValueError) as exc:
                print('Date check failed:', p, exc, file=sys.stderr)


def maintain():
    while True:
        time.sleep(1)
        with LOCK:
            for j in list(JOBS.values()):
                if j.get('target') and active(j):
                    try:
                        bulk_expire(j)
                    except OSError as exc:
                        print('Checkpoint failed:', exc, file=sys.stderr)


def bulk_expire(j):
    now = time.time()
    for p, s in j['sources'].items():
        if s['state'] not in ACTIVE or not j['queries']:
            continue
        if s.get('ready'):
            if now < s['ready']:
                continue
            if p == 'YouTube':
                if j['id'] not in PROCESSES:
                    launch_youtube(j)
            else:
                # After the full cooldown, keep the saved partial batch and avoid
                # reopening the same set of accounts on a productive query.
                last = s.get('lastBatch', {})
                if (s.get('failures') and last.get('added') and
                        last.get('query') == s.get('query') and
                        last.get('note', '').startswith('Temporary rate limit') and
                        s['cursor'] + 1 < len(j['topics'])):
                    s['cursor'] += 1
                    s['query'] = j['topics'][s['cursor']]
                s['ready'] = 0
                checkpoint(j, p, 'Waiting', 'Ready for '+s['query'])
        elif p != 'YouTube' and now - s['updated'] > JOB_TIMEOUT:
            retry_source(j, p, 'Extension inactive. Keep the dashboard open.')


def bulk_start(j):
    from bulk_topics import expand
    j['topics'] = expand(j['queries'], j.get('category'))
    for p, s in j['sources'].items():
        if s['state'] in ACTIVE and p != 'YouTube':
            queue_next(j, p)
    save(j)


def resume(j):
    with LOCK:
        if not j.get('target') or not j.get('topics'):
            raise ValueError('This scan cannot be resumed.')
        if any(other is not j and active(other) for other in JOBS.values()):
            raise ValueError('Another scan is running.')
        for p, s in j['sources'].items():
            if s['state'] not in ('Paused', 'Stopped', 'Interrupted', 'Connect'):
                continue
            s.update(attempt=s['attempt']+1, empty=0, ambiguous=False, failures=0)
            if p == 'YouTube':
                if j['id'] in PROCESSES:
                    raise ValueError('Wait for the collector to stop.')
                if s.get('ready', 0) > time.time():
                    checkpoint(j, p, 'Searching', 'Waiting for saved cooldown.')
                else:
                    launch_youtube(j)
            else:
                queue_next(j, p, max(0, int(s.get('ready', 0)-time.time()+1)))


def bulk_yt(j):
    p = 'YouTube'
    s = j['sources'][p]
    out = HOME / j['id'] / 'youtube'
    proc = None
    try:
        with LOCK:
            if s['state'] not in ACTIVE:
                return
            out.mkdir(parents=True, exist_ok=True)
            args = [sys.executable, str(ROOT/'scripts/youtube_bulk.py'), '--out', str(out),
                    '--target', str(j['target']), '--ceiling', str(j['cap']),
                    '--category', j.get('category', 'other'), '--', *j['queries']]
            checkpoint(j, p, 'Searching', 'Collecting Shorts')
            proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
            PROCESSES[j['id']] = proc
        last = None
        while True:
            done = proc.poll() is not None
            sample = out/'sample.csv'
            with LOCK:
                if s['state'] not in ACTIVE:
                    return
            if sample.exists() and (done or last != sample.stat().st_mtime_ns):
                last = sample.stat().st_mtime_ns
                with sample.open(encoding='utf-8-sig', newline='') as f:
                    rows = [r for r in unique(csv.DictReader(f)) if r['platform'] == p]
                with LOCK:
                    if s['state'] not in ACTIVE:
                        return
                    before = s['count']
                    inventory(HOME, j, rows)
                    if s['count'] > before:
                        s['failures'] = 0
                        DATE_QUEUE.add((j['id'], p))
                    if s['count'] >= j['target']:
                        if proc.poll() is None:
                            proc.kill()
                            proc.wait()
                        checkpoint(j, p, 'Complete', 'Unique video goal reached.')
                        return
                    checkpoint(j, p, 'Searching', f"{s['count']:,} unique Shorts saved")
            if done:
                break
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
        detail = 'Collector stopped before reaching the target.'
        if (out/'progress.json').exists():
            detail = json.loads((out/'progress.json').read_text(encoding='utf8')).get('detail') or detail
        with LOCK:
            if s['state'] in ACTIVE:
                if s['count'] >= j['target']:
                    checkpoint(j, p, 'Complete', 'Unique video goal reached.')
                else:
                    if detail.startswith('Topic list exhausted'):
                        checkpoint(j, p, 'Exhausted', detail)
                    elif '403' in detail:
                        checkpoint(j, p, 'Paused', detail)
                    else:
                        retry_source(j, p, detail, rate='429' in detail)
    except (OSError, ValueError, csv.Error, subprocess.SubprocessError):
        with LOCK:
            if proc and proc.poll() is None:
                proc.kill()
            if s['state'] in ACTIVE:
                checkpoint(j, p, 'Paused', 'Could not read YouTube checkpoint. Resume to retry.')
    finally:
        with LOCK:
            PROCESSES.pop(j['id'], None)



def init():
    HOME.mkdir(parents=True, exist_ok=True)
    for path in HOME.glob('*.json'):
        if path.is_symlink() or not re.fullmatch(r'(?:scorcery|[a-f0-9]{32})', path.stem):
            continue
        try:
            j = json.loads(path.read_text(encoding='utf8'))
            if (path.stem != j['id'] or not isinstance(j['sources'], dict)
                    or not all(p in PLATFORMS and isinstance(s, dict)
                               and isinstance(s.get('state'), str) for p, s in j['sources'].items())
                    or not isinstance(j.get('version'), int)
                    or not isinstance(j.get('name'), str)
                    or not isinstance(j.get('description'), str)
                    or not isinstance(j.get('queries'), list)
                    or not all(isinstance(q, str) for q in j['queries'])):
                continue
            datetime.datetime.fromisoformat(j['created'])
            j['cap'], j['floor'], j['multiple'] = thresholds(j)
            j['url'] = address(j['url'])
            j['rows'] = list(unique(j['rows']))
            if j.get('target'):
                inventory(HOME, j)
            stop(j, 'Interrupted', 'Server restarted.')
            summary(j)
            JOBS[j['id']] = j
        except (ValueError, OSError, KeyError, AttributeError, TypeError):
            continue
    if SAMPLE.is_file() and not SAMPLE.is_symlink() and 'scorcery' not in JOBS:
        try:
            with SAMPLE.open(encoding='utf-8-sig', newline='') as f:
                rows = list(unique(csv.DictReader(f)))
        except (OSError, ValueError, csv.Error):
            return
        if not rows:
            return
        j = dict(id='scorcery', created='2026-12-24T15:15:00-06:00', url='https://scorcery.io/',
                 name='Scorcery', cap=25000, floor=10000, multiple=3, version=1,
                 description='Invent a spell for six daily fantasy scenes and challenge friends to beat your score.',
                 sources={p: dict(state='Saved', detail=f'{sum(r["platform"] == p for r in rows)} posts')
                          for p in PLATFORMS},
                 queries=['browser games', 'daily game challenge', 'wizard game'], rows=rows)
        JOBS[j['id']] = j
        save(j)


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def send_data(self, data, code=200, kind='application/json'):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != urlsplit(ORIGIN).netloc:
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path in FILES:
            f, mime = FILES[path]
            return self.send_data((ROOT / 'web' / f).read_bytes(), kind=mime)
        if path == '/api/history':
            with LOCK:
                jobs = [summary(j) for j in sorted(JOBS.values(), key=lambda j: j['created'], reverse=True)]
            return self.send_data(dict(extension=str(ROOT / 'extension'), jobs=jobs, frames=bool(LAB)))
        wait = re.fullmatch(r'/api/wait/([0-9a-f]{32})/([0-9]{1,15})', path)
        if wait:
            with CHANGES:
                j = JOBS.get(wait[1])
                if j and j.get('target'):
                    CHANGES.wait_for(lambda: j['version'] != int(wait[2]), timeout=20)
            return self.send_data(dict(ok=bool(j)))
        seen = re.fullmatch(r'/api/seen/([0-9a-f]{32})/(TikTok|Instagram)', path)
        if seen:
            with LOCK:
                j = JOBS.get(seen[1])
            if j and j.get('target') and seen[2] in j['sources']:
                return self.send_data(dict(seen=seen_accounts(HOME, j, seen[2])))
        if path.startswith('/api/jobs/'):
            with LOCK:
                j = JOBS.get(path[10:])
                if j:
                    expire(j)
                    snapshot = deepcopy(j)
                    snapshot.pop('topics', None)
            if j:
                return self.send_data(report(snapshot))
        return self.send_data(dict(error='Scan or page not found.'), 404)

    def do_POST(self):
        if (self.headers.get('Host') != urlsplit(ORIGIN).netloc or self.headers.get('Origin') != ORIGIN
                or self.headers.get_content_type() != 'application/json'):
            return self.send_data(dict(error='Request must come from the local dashboard.'), 403)
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 500000:
                raise ValueError('Invalid payload size.')
            d = json.loads(self.rfile.read(size))
            if not isinstance(d, dict):
                raise ValueError('Expected a JSON object.')
            # Reject unpaired UTF-16 surrogates before persisting any state.
            json.dumps(d, ensure_ascii=False, allow_nan=False).encode('utf8')
            if self.path == '/api/jobs':
                return self.send_data(dict(id=start(d)))
            if self.path == '/api/frames' and LAB:
                try:
                    return self.send_data(frame_lab.request_analysis(d['job'], d['ids']))
                except (OSError, sqlite3.Error) as exc:
                    raise ValueError('Could not read the saved scan.') from exc
            if self.path not in ('/api/social', '/api/stop', '/api/resume', '/api/continuous'):
                return self.send_data(dict(error='Unknown endpoint.'), 404)
            with LOCK:
                j = JOBS.get(d.get('id'))
            if not j:
                return self.send_data(dict(error='Scan not found.'), 404)
            if self.path == '/api/social':
                submit(j, d)
            elif self.path == "/api/resume":
                resume(j)
            elif self.path == '/api/continuous':
                continuous_mode(j, d.get('continuous'))
            else:
                stop(j)
            self.send_data(dict(ok=True))
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError, RecursionError) as e:
            self.send_data(dict(error=str(e)[:240]), 400)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    init()
    try:
        LAB = frame_lab.start()
        threading.Thread(target=LAB.serve_forever, daemon=True).start()
    except OSError:
        print('Frame Lab port 8766 already in use. Continuing the collector.', file=sys.stderr)
    with LOCK:
        for job in JOBS.values():
            restore_continuous(job)
            if active(job):
                DATE_QUEUE.update((job['id'], p) for p in job['sources'])
    threading.Thread(target=maintain, daemon=True).start()
    threading.Thread(target=check_dates, daemon=True).start()
    print('Format Scout · ' + ORIGIN, flush=True)
    try:
        server.serve_forever()
    finally:
        with LOCK:
            for job in JOBS.values():
                if active(job):
                    stop(job, 'Interrupted', 'Server stopped.')
        server.server_close()
        if LAB:
            LAB.shutdown()
            LAB.server_close()
