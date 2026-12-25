"""Resumable public Shorts research. Use a separate --out folder per project.

python scripts/youtube_bulk.py --out runs/bulk/scorcery/youtube --target 10000
Write a STOP file in that folder to pause. Remove it before resuming.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus

import discover

TOPICS = """daily browser games|online wizard games|browser puzzle games|daily word games|
spellcasting games|games like wordle|best io games|daily guessing games|multiplayer browser games|
guess the game challenge|magic duels game|games like geoguessr|daily trivia games|
indie browser games|daily logic puzzles|free games in your browser|spelling games|
wordle today|daily connections puzzle|web games to play with friends|wizards game gameplay|
daily puzzle challenge|online party games|daily math games|browser games|wizard game|
online spell battles|word puzzle challenge|daily geography games|guess the movie game|
daily game challenge|drawing games online|free browser games|daily web games|
new wordle alternatives|daily speedrun game|daily crossword challenge|web game devlog|
itch io browser games|online games no download|spell crafting game|word game speedrun|
guess the country game|daily brain teaser game|guess the song game|guess the logo game|
multiplayer web game|fun websites games|games to play when bored online|daily riddle game|
magic game devlog|fantasy puzzle game|daily games website|new games like wordle|
online pictionary game|daily sports trivia games|daily puzzle walkthrough|browser multiplayer games|
build your own spells game|indie wizard game|daily number puzzle game|new puzzle app|
guess the character game|games like akinator|online word games|online games with friends|
games like infinite craft|games like little alchemy|daily quiz games|guess the map game""".replace("\n", "").split("|")


def topics(queries, category):
    if queries:
        try:
            from bulk_topics import expand
        except ImportError:
            base = list(queries)
        else:
            return expand(queries, category)
    else:
        base = TOPICS
    variants = ["", " shorts", " challenge", " tips", " review", " gameplay" if not queries else " tutorial"]
    return list(dict.fromkeys(q.strip() + suffix for suffix in variants for q in base if q.strip()))


def atomic(path, writer):
    tmp = path.with_suffix(".tmp")
    writer(tmp)
    for retry in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if retry == 9:
                raise
            time.sleep(.1)


def paced_fetch(fetch):
    lock = threading.Lock()
    next_at = 0
    def wrapped(*args, **kwargs):
        nonlocal next_at
        with lock:
            time.sleep(max(0, next_at - time.monotonic()))
            next_at = time.monotonic() + 1
        return fetch(*args, **kwargs)
    return wrapped


def collect(args, db):
    out = args.out
    db.executescript("""
        CREATE TABLE IF NOT EXISTS done (kind TEXT, id TEXT, PRIMARY KEY(kind,id));
        CREATE TABLE IF NOT EXISTS posts (url TEXT PRIMARY KEY, body TEXT);
    """)
    done = set(db.execute("SELECT kind,id FROM done"))
    rows = [json.loads(body) for body, in db.execute("SELECT body FROM posts ORDER BY rowid")]
    accounts = {row["account"] for row in rows}
    exported = -1
    def checkpoint(state, detail):
        nonlocal exported
        db.commit()
        if len(rows) != exported and rows:
            atomic(out / "sample.csv", lambda path: discover.write(path, rows))
            exported = len(rows)
        status = dict(state=state, detail=detail, posts=len(rows), accounts=len(accounts),
                      target=args.target, pid=os.getpid(), updated=datetime.datetime.now().astimezone().isoformat())
        atomic(out / "progress.json", lambda path: path.write_text(json.dumps(status), encoding="utf8"))
        print(json.dumps(status), flush=True)

    def mark(kind, value):
        done.add((kind, value))
        db.execute("INSERT OR IGNORE INTO done VALUES (?,?)", (kind, value))

    def stop():
        if len(rows) >= args.target:
            checkpoint("Complete", "Unique Shorts target reached")
        elif discover.blocked.is_set():
            checkpoint("Paused", "YouTube returned HTTP 403 or 429. Resume later.")
        elif (out / "STOP").exists():
            checkpoint("Stopped", "Paused by user")
        else:
            return False
        return True

    def add(owner, history):
        if not history:
            return False
        for row in history:
            row["observed"] = datetime.date.today().isoformat()
            if db.execute("INSERT OR IGNORE INTO posts VALUES (?,?)",
                          (row["url"], json.dumps(row))).rowcount:
                rows.append(row)
                accounts.add(row["account"])
        mark("channel", owner["account"])
        return True

    checkpoint("Searching", "Resuming public channel discovery")
    search_errors = owner_errors = grid_errors = 0
    try:
        with ThreadPoolExecutor(3) as pool:
            for query in topics(args.queries, args.category):
                if stop():
                    return
                if ("query", query) in done:
                    continue
                checkpoint("Searching", "Searching for " + query)
                try:
                    results = discover.get("results?search_query=" + quote_plus(query) + "&sp=EgIQCQ%3D%3D")
                    grid = list(discover.shorts(results))
                    if not grid:
                        raise ValueError("No readable Shorts")
                    search_errors = 0
                    seeds = [(query, *s) for s in grid if ("video", s[0]) not in done]
                except (OSError, ValueError, RuntimeError):
                    if stop():
                        return
                    search_errors += 1
                    if search_errors >= 3:
                        return checkpoint("Paused", "Repeated public search errors. Resume later.")
                    continue
                if stop():
                    return
                incomplete = False
                for i in range(0, len(seeds), 6):
                    owners = list(pool.map(discover.owner, seeds[i:i+6]))
                    if stop():
                        return
                    selected = {}
                    for o in owners:
                        if o["status"].startswith("owner unavailable"):
                            owner_errors += 1
                            incomplete = True
                            continue
                        owner_errors = 0
                        if not o["status"] and o["followers"] <= args.ceiling and ("channel", o["account"]) not in done:
                            selected.setdefault(o["account"], o)
                        else:
                            mark("video", o["seed"])
                    for owner, history in zip(selected.values(), pool.map(discover.history, selected.values())):
                        if add(owner, history) or owner["status"] == "no readable posts":
                            grid_errors = 0
                            mark("video", owner["seed"])
                        else:
                            grid_errors += 1
                            incomplete = True
                    if stop():
                        return
                    if max(owner_errors, grid_errors) >= 6:
                        return checkpoint("Paused", "Repeated channel lookup errors. Resume later.")
                    checkpoint("Searching", "Reading channels for " + query)
                if not incomplete:
                    mark("query", query)
            checkpoint("Partial", "Topic list exhausted. Resume with additional related topics.")
    except KeyboardInterrupt:
        checkpoint("Stopped", "Interrupted")
    except Exception as exc:
        checkpoint("Paused", type(exc).__name__ + " during collection. Check log before resuming.")
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--target", type=int, default=10000)
    parser.add_argument("--ceiling", type=int, default=25000)
    parser.add_argument("--category", default="")
    parser.add_argument("queries", nargs="*")
    args = parser.parse_args()
    if args.target < 1 or args.ceiling < 1:
        parser.error("Target and ceiling must be positive.")
    args.out.mkdir(parents=True, exist_ok=True)
    # Hold an independent SQLite writer lock for this process. OS frees it on crash.
    lock = sqlite3.connect(args.out / "writer.lock", timeout=0)
    try:
        lock.execute("BEGIN EXCLUSIVE")
    except sqlite3.OperationalError:
        parser.error("Collector already running in this directory.")
    discover.fetch = paced_fetch(discover.fetch)
    with sqlite3.connect(args.out / "youtube.sqlite") as db:
        collect(args, db)


if __name__ == "__main__":
    main()
