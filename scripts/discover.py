"""Read public YouTube Shorts grids. Python 3.10+, no API key or cookies."""
import argparse, csv, datetime, json, re, time, urllib.request, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from urllib.error import HTTPError

blocked=Event()

def fetch(req,timeout=14):
    if blocked.is_set(): raise RuntimeError('Public requests paused')
    try:
        return urllib.request.urlopen(req,timeout=timeout)
    except HTTPError as err:
        if err.code in (403,429): blocked.set()
        raise

def get(route):
    req=urllib.request.Request('https://www.youtube.com/'+route,
        headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US'})
    with fetch(req) as r:
        raw=r.read(8_000_000).decode()
    if 'var ytInitialData = ' not in raw:
        raise ValueError('Public metadata unavailable')
    return json.JSONDecoder().raw_decode(raw.split('var ytInitialData = ',1)[1])[0]

def nodes(x,key):
    if isinstance(x,dict):
        if key in x: yield x[key]
        for child in x.values(): yield from nodes(child,key)
    if isinstance(x,list):
        for child in x: yield from nodes(child,key)

def count(s):
    match=re.fullmatch(r'([\d.]+)\s*(k|m|b|thousand|million|billion)?',s.lower().replace(',','').strip())
    if not match: return None
    return round(float(match[1])*{None:1,'k':1000,'thousand':1000,'m':10**6,'million':10**6,'b':10**9,'billion':10**9}[match[2]])

def shorts(data):
    seen=set()
    for item in nodes(data,'shortsLockupViewModel'):
        vid=next(nodes(item.get('onTap'),'videoId'),None)
        if not vid or not re.fullmatch(r'[\w-]{11}',vid) or vid in seen: continue
        seen.add(vid)
        label=item.get('accessibilityText','')
        m=re.match(r'(.+), (No|[\d,.]+(?: thousand| million| billion|[KMB])?) views?\b',label,re.I|re.S)
        if m: yield vid,m[1],0 if m[2].lower()=='no' else count(m[2])

def owner(seed):
    query,vid,title,views=seed
    out=dict(query=query,seed=vid,seed_title=title,seed_views=views,account='',creator='',followers='',status='')
    try:
        data=get('watch?v='+vid)
        who=next(nodes(data,'videoOwnerRenderer'))
        cid=next(nodes(who,'browseId'))
        if not re.fullmatch(r'UC[\w-]{22}',cid): raise ValueError('invalid owner')
        out.update(account=cid,creator=who['title']['runs'][0]['text'])
        subs=who.get('subscriberCountText',{}).get('simpleText','').split(' subscriber')[0]
        out['followers']=count(subs)
        if not out['followers']: out['status']='unavailable subscriber count'
    except Exception as e: out['status']='owner unavailable '+type(e).__name__
    return out

def history(o):
    rows=[]
    try:
        data=get('channel/'+o['account']+'/shorts')
        tab=next(t for t in nodes(data,'tabRenderer') if t.get('selected') and t.get('title')=='Shorts')
        for vid,title,views in shorts(tab['content']):
            if views is None: continue
            rows.append(dict(platform='YouTube',account=o['account'],creator=o['creator'],followers=o['followers'],
              title=title,views=views,url='https://www.youtube.com/shorts/'+vid,query=o['query'],
              position=len(rows)+1,format='',style='',hook='',payoff='',transcript='',file='',published=''))
        o['status']=f'{len(rows)} grid rows' if rows else 'no readable posts'
    except Exception as e: o['status']='grid unavailable '+type(e).__name__
    return rows

def write(path,rows):
    if not rows: return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader()
        for row in rows:
            w.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-')) else v) for k,v in row.items()})

def main():
    p=argparse.ArgumentParser()
    p.add_argument('queries',nargs='+')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--seeds',type=int,default=12,choices=range(1,36))
    p.add_argument('--posts',type=int,default=15,choices=range(1,31))
    p.add_argument('--ceiling',type=int,default=100000)
    a=p.parse_args()
    if len(a.queries)>6: p.error('Use up to six related queries per run')
    a.out.mkdir(parents=True,exist_ok=True)
    if any((a.out/x).exists() for x in ['sample.csv','coverage.csv']): p.error('Choose a fresh output folder')
    seeds={};errors=[]
    for q in a.queries:
        try:
            grid=list(shorts(get('results?search_query='+urllib.parse.quote_plus(q)+'&sp=EgIQCQ%3D%3D')))
            if not grid: errors.append(q+' returned no readable Shorts')
            for row in grid[:a.seeds]: seeds.setdefault(row[0],(q,*row))
        except Exception as e: errors.append(q+' '+str(e))
    with ThreadPoolExecutor(3) as pool:
        owners=list(pool.map(owner,seeds.values()))
        unique={}
        for o in owners:
            if o['status']:continue
            if o['followers']>a.ceiling:o['status']='above collection ceiling'
            elif o['account'] in unique:o['status']='duplicate account'
            else:unique[o['account']]=o
        rows=[r for block in pool.map(history,unique.values()) for r in block[:a.posts]]
    write(a.out/'coverage.csv',owners)
    write(a.out/'sample.csv',rows)
    info=dict(collected=datetime.datetime.now(datetime.timezone.utc).isoformat(),queries=a.queries,
        seeds=len(owners),channels=len(set(r['account'] for r in rows)),posts=len(rows),errors=errors,
        ceiling=a.ceiling,posts_requested=a.posts)
    (a.out/'run.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print(json.dumps(info))
    if not rows: raise SystemExit('No histories collected. Review coverage or use a CSV export.')
if __name__=='__main__': main()
