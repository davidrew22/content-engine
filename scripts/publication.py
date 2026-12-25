"""Recover publication days from public post metadata, never from collection time."""
import datetime as dt
import html
import json
import re
import sqlite3
import statistics
import time
import urllib.request
from collections import defaultdict
from contextlib import closing
from urllib.error import HTTPError
from urllib.parse import urlsplit, parse_qs

MONTHS = "January February March April May June July August September October November December".split()


def candidates(rows, cap):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["platform"], row["account"]].append(row)
    for group in grouped.values():
        if len(group) < 8 or max(r["followers"] for r in group) > min(cap, 25000):
            continue
        for r in group:
            if r.get("published") or r["views"] < 100000:
                continue
            baseline = statistics.median(x["views"] for x in group if x is not r)
            if baseline > 0 and r["views"] >= baseline * 3:
                yield r


def parse_day(platform, account, video, page):
    tags = re.findall(r'<meta\b[^>]*>', page, re.I)
    meta = {}
    for tag in tags:
        attrs = dict(re.findall(r'([\w:-]+)="([^"]*)"', tag))
        key = attrs.get('itemprop') or attrs.get('property')
        if key and 'content' in attrs:
            meta.setdefault(key, html.unescape(attrs['content']))
    if platform == 'Instagram':
        match = re.search(r'(?<![\w.])' + re.escape(account) + r' on ([A-Za-z]+) (\d{1,2}), (\d{4}):',
                          meta.get('og:description', ''), re.I)
        if match and match[1].title() in MONTHS:
            return dt.date(int(match[3]), MONTHS.index(match[1].title())+1, int(match[2])).isoformat()
        return ''
    if platform == 'YouTube' and meta.get('videoId', video) != video:
        return ''
    if platform == 'TikTok':
        meta = {}
        for block in re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',page,re.S):
            try:
                obj = json.loads(block)
            except ValueError:
                continue
            for item in obj if isinstance(obj,list) else [obj]:
                if (isinstance(item, dict) and item.get('@type') == 'VideoObject'
                        and urlsplit(str(item.get('url', ''))).path.rstrip('/') == f'/@{account}/video/{video}'):
                    meta['datePublished'] = item.get('datePublished') or item.get('uploadDate')
    value = meta.get('datePublished') or meta.get('article:published_time')
    if not isinstance(value, str) or not value:
        return ''
    if len(value) == 10:
        return dt.date.fromisoformat(value).isoformat()
    moment = dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    return moment.astimezone().date().isoformat() if moment.tzinfo else ''


def lookup(row):
    p, url = row['platform'], row['url']
    video = url.rstrip('/').split('/')[-1]
    if not re.fullmatch(r'[\w-]{1,64}', video, re.ASCII):
        return ''
    if p == 'YouTube':
        url = 'https://www.youtube.com/watch?v=' + video
    elif p == 'Instagram':
        if not re.fullmatch(r'https://www\.instagram\.com/[\w.]+/reel/[\w-]+/?', url, re.ASCII):
            return ''
    elif p != 'TikTok' or not re.fullmatch(r'https://www\.tiktok\.com/@[\w.]+/video/\d+',url,re.ASCII):
        return ''
    request = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US'})
    with urllib.request.urlopen(request, timeout=12) as response:
        final = urlsplit(response.url)
        if final.hostname != urlsplit(url).hostname or final.scheme != 'https':
            return ''
        if p == 'YouTube':
            if final.path != '/watch' or parse_qs(final.query).get('v') != [video]:
                return ''
        elif final.path.rstrip('/').split('/')[-1] != video:
            return ''
        page = response.read(5000000).decode('utf8', errors='replace')
    return parse_day(p, row['account'], video, page)


def persist(path, row, day):
    with closing(sqlite3.connect(path,timeout=10)) as db, db:
        db.execute("""UPDATE videos SET data=json_set(data,'$.published',?)
          WHERE platform=? AND video=? AND coalesce(json_extract(data,'$.published'),'')=''""",
          (day,row['platform'],row['url'].rstrip('/').split('/')[-1]))


if __name__ == '__main__':
    import sys
    from pathlib import Path
    path = Path(sys.argv[1])
    with closing(sqlite3.connect(path)) as db:
        rows = [json.loads(x[0]) for x in db.execute("select data from videos")]
    pending = list(candidates(rows,25000))
    for p in ('Instagram','YouTube','TikTok'):
        for r in pending:
            if r['platform'] != p:
                continue
            try:
                date = lookup(r)
                if date:
                    persist(path,r,date)
                print(p, date or 'unknown',r['url'],flush=True)
            except HTTPError as e:
                print(p,e.code,flush=True)
                if e.code in (429,403):
                    break
            except (OSError,ValueError) as e:
                print(p,type(e).__name__,flush=True)
            time.sleep(1)
