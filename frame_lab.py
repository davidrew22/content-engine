"""Local-only visual analysis companion for Format Scout. Uses the existing inventory."""
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import queue
import re
import sqlite3
import threading
import time
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
HOME=ROOT/'runs'/'web'
CACHE=ROOT/'runs'/'frames'
PORT=8766
HOST=f'127.0.0.1:{PORT}'
ORIGIN='http://'+HOST
FILES={'/':('lab.html','text/html'),'/lab.js':('lab.js','text/javascript'),
       '/frame-file.js':('frame-file.js','text/javascript'),'/lab.css':('lab.css','text/css')}
VIDEO=re.compile(r'[A-Za-z0-9_-]{5,64}')
WORK=queue.Queue(maxsize=20)
LOCK=threading.RLock()
STATE={}
BLOCKED=set()


def select_rows(job,ids):
    if not isinstance(job,str) or not re.fullmatch(r'(?:[0-9a-f]{32}|scorcery)',job):
        raise ValueError('Invalid scan.')
    if not isinstance(ids,list) or not 1<=len(ids)<=5 or any(not isinstance(v,str) or not VIDEO.fullmatch(v) for v in ids):
        raise ValueError('Select one to five public videos.')
    description=json.loads((HOME/(job+'.json')).read_text(encoding='utf8'))
    if urlsplit(description['url']).hostname not in ('scorcery.io','www.scorcery.io'):
        raise ValueError('Select a Scorcery scan.')
    if description.get('target'):
        path=HOME/(job+'.sqlite3')
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            rows=[json.loads(v) for v, in db.execute(
                'SELECT data FROM videos WHERE video IN ('+','.join('?' for _ in ids)+')',ids)]
    else:
        rows=description['rows']
    found={r['url'].rstrip('/').split('/')[-1]:r for r in rows if
           0<int(r['followers'])<=25000 and int(r['views'])>=100000}
    if any(v not in found for v in ids):
        raise ValueError('Video not in this scan.')
    return [found[v] for v in ids]


def request_analysis(job,ids):
    rows=select_rows(job,ids)
    items=[]
    with LOCK:
        for vid,row in zip(ids,rows):
            item={k:row.get(k,'') for k in ('platform','url','creator','title','views')}
            if vid not in STATE:
                if (CACHE/(vid+'.json')).is_file():
                    STATE[vid]=('ready','')
                elif row['platform'] not in ('Instagram','YouTube'):
                    STATE[vid]=('unavailable','Select a local MP4 to inspect this video.')
                elif WORK.full():
                    STATE[vid]=('unavailable','Queue full. Open this analysis again later.')
                else:
                    STATE[vid]=('queued','Waiting for visual analysis.')
                    WORK.put_nowait((vid,row))
            status,message=STATE[vid]
            items.append(dict(item,id=vid,status=status,message=message))
    return {'items':items}


def worker():
    while True:
        vid,row=WORK.get()
        platform=row['platform']
        def update(status,message=''):
            with LOCK:
                STATE[vid]=(status,message)
        try:
            if platform in BLOCKED:
                update('unavailable','Public access is limited. Use a local MP4.')
                continue
            update('analyzing','Checking public visual access.')
            if platform=='Instagram':
                from scripts.reel_frames import analyze
                result=analyze(row,lambda a,b:update('analyzing',f'Reading video track · {a} of {b} chunks'))
            else:
                from scripts.storyboard import analyze
                result=analyze(row)
            CACHE.mkdir(parents=True,exist_ok=True)
            tmp=CACHE/(vid+'.tmp')
            tmp.write_text(json.dumps(result,allow_nan=False),encoding='utf8')
            tmp.replace(CACHE/(vid+'.json'))
            update('ready')
        except ImportError:
            update('unavailable','Install the optional frame analysis dependencies or choose a local MP4.')
        except Exception as exc:
            if re.search(r'\b(?:403|429)\b',str(exc)):
                BLOCKED.add(platform)
            update('unavailable','Could not verify a public visual track. Choose a local MP4.')
            print('Visual analysis unavailable',vid,type(exc).__name__,flush=True)
        finally:
            WORK.task_done()
            time.sleep(2)


def result_for(vid):
    if not VIDEO.fullmatch(vid) or STATE.get(vid,('',''))[0]!='ready':
        raise FileNotFoundError
    data=json.loads((CACHE/(vid+'.json')).read_text(encoding='utf8'))
    from scripts.frame_notes import review
    data['review']=review(vid,data)
    return data


class Handler(BaseHTTPRequestHandler):
    timeout=15
    def reply(self,obj,code=200,mime='application/json'):
        payload=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get('Host')!=HOST:
            return self.reply({'error':'Local requests only.'},403)
        path=urlsplit(self.path).path
        try:
            if path in FILES:
                file,mime=FILES[path]
                return self.reply((ROOT/'web'/file).read_bytes(),mime=mime)
            if path.startswith('/api/result/'):
                return self.reply(result_for(path[12:]))
        except (OSError,ValueError):
            pass
        self.reply({'error':'Analysis not available.'},404)

    def do_POST(self):
        if (self.headers.get('Host')!=HOST or self.headers.get('Origin')!=ORIGIN or
                self.headers.get_content_type()!='application/json' or self.path!='/api/analyze'):
            return self.reply({'error':'Use the local analysis page.'},403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=1024:
                raise ValueError
            args=json.loads(self.rfile.read(n))
            obj=request_analysis(args['job'],args['ids'])
        except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,RecursionError):
            return self.reply({'error':'Select up to five videos from your Scorcery scan.'},400)
        self.reply(obj)


def start():
    server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    threading.Thread(target=worker,daemon=True).start()
    return server


if __name__=='__main__':
    with start() as httpd:
        print('Frame Lab · '+ORIGIN,flush=True)
        httpd.serve_forever()
