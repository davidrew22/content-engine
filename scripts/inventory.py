"""Durable video inventory for multi-batch scans. One SQLite database per job."""
import json
import sqlite3
from contextlib import closing


def inventory(home, job, rows=(), *, read=False):
    path = home / (job['id'] + '.sqlite3')
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS videos (platform TEXT, video TEXT, account TEXT, data TEXT, PRIMARY KEY(platform,video))')
        if read:
            return [json.loads(data) for data, in db.execute('SELECT data FROM videos')]
        db.executemany('INSERT OR IGNORE INTO videos VALUES (?,?,?,?)', (
            (r['platform'], r['url'].rstrip('/').rsplit('/', 1)[1], r['account'], json.dumps(r, ensure_ascii=False))
            for r in rows if r['platform'] in job['sources']))
        for p, count, accounts in db.execute('SELECT platform, count(*), count(DISTINCT account) FROM videos GROUP BY platform'):
            job['sources'][p].update(count=count, accounts=accounts)


def seen_accounts(home, job, platform):
    path = home / (job['id'] + '.sqlite3')
    with closing(sqlite3.connect(path)) as db:
        return [name for name, in db.execute('SELECT DISTINCT account FROM videos WHERE platform=?', (platform,))]
