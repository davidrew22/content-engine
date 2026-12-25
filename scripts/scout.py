"""Score full account histories and generate an offline research report."""
import argparse,csv,datetime as dt,json,math,re
from collections import defaultdict,Counter
from statistics import median
from pathlib import Path
from html import escape as esc
from urllib.parse import urlsplit
from discover import write

RULES=[
 ('World with one strange rule',r'\bin this (town|world|city|school)\b'),
 ('Rated app or site discovery',r'\b10 (out of )?10\b|10/10'),
 ('Speedrun',r'speedrun|in \d+ seconds'),
 ('Daily challenge',r'daily challenge|wordle #?\d+'),
 ('Play along',r'\b(guess|can you|beat my|would you rather|choose one|quiz)\b'),
 ('Comparison',r'\bvs\.?\b|versus|compared? to'),
 ('Ranked picks',r'\b(top \d+|ranked|tier list|ranking|best \d+)\b'),
 ('Result tutorial',r'\bhow (to|i) |step.by.step|tutorial'),
 ('Reaction or POV',r'\bpov\b|reacts? to|when you'),
 ('Experiment',r'\bi tried|what happens|testing|i tested|can i\b'),
 ('Discovery list',r'\b(websites|play these|games like|apps you|tools you)\b'),
 ('Recurring series',r'\bpart ?\d+|episode ?\d+')]
UNKNOWN='Unclassified'
def label(text):
    return next((name for name,pat in RULES if re.search(pat,text,re.I)),UNKNOWN)

def groups(rows,key):
    out=defaultdict(list)
    for r in rows:out[key(r)].append(r)
    return out

def load(paths,a):
    rows=[];seen=set();dropped=Counter()
    for path in paths:
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            required=set('platform account followers views title url'.split())
            if not required.issubset(reader.fieldnames or []):raise ValueError(f'{path} missing {required-set(reader.fieldnames or [])}')
            for raw in reader:
                r={k:(v or '').strip() for k,v in raw.items() if k}
                try:
                    p=urlsplit(r['url'])
                    if p.scheme not in ('http','https') or not p.hostname or not r['platform'] or not r['account']: raise ValueError()
                    if a.days:
                        if not r.get('published'):dropped['undated']+=1;continue
                        age=(dt.date.today()-dt.date.fromisoformat(r['published'][:10])).days
                        if not 0<=age<=a.days:dropped['outside window']+=1;continue
                    key=(r['platform'].casefold(),r['url'].split('#')[0].rstrip('/'))
                    if key in seen:dropped['duplicates']+=1;continue
                    v,n=[int(r[k].replace(',','')) for k in ('views','followers')]
                    if v<0 or n<=0:raise ValueError()
                except ValueError:dropped['invalid']+=1;continue
                seen.add(key)
                source='annotated' if r.get('format') else 'inferred'
                fmt=r.get('format') or label(r['title']+' '+r.get('transcript','')[:180])
                r.update(creator=r.get('creator') or r['account'],views=v,followers=n,format=fmt,
                  basis=r.get('basis') or source,ratio=round(v/n,3),hit=int(v>=a.floor and v>=n*a.multiple))
                rows.append(r)
    return rows,dropped

def analyze(rows,a):
    accounts=[];formats=[];queue=[]
    for platform,batch in groups(rows,lambda r:r['platform']).items():
        channels=groups(batch,lambda r:r['account'])
        repeat=set()
        for cid,posts in channels.items():
            n=len(posts);h=sum(r['hit'] for r in posts);subs=max(r['followers'] for r in posts)
            status=('Above cap' if subs>a.cap else 'Short sample' if n<a.minimum else
                    'Repeat' if h>=a.hits and h/n>=a.rate else 'Below threshold')
            if status=='Repeat':repeat.add(cid)
            baseline=median(r['views'] for r in posts)
            for r in posts:
                r.update(status=status,vs_median=round(r['views']/baseline,2) if baseline else '')
            accounts.append(dict(platform=platform,account=cid,creator=posts[0]['creator'],followers=subs,
              posts=n,hits=h,rate=round(h/n,4),median_views=baseline,status=status,
              dated=sum(bool(r.get('published')) for r in posts)))
        for field in ('format','style'):
            for name,posts in groups(batch,lambda r:r.get(field,'')).items():
                if not name or name==UNKNOWN:continue
                supply=groups(posts,lambda r:r['account'])
                winners=[r for r in posts if r['hit'] and r['account'] in repeat]
                matched=Counter(r['account'] for r in winners)
                replicated=sum(v>=2 for v in matched.values())
                grade=('Cross-channel' if replicated>=2 else 'Single-channel' if replicated==1 else 'Explore')
                formats.append(dict(platform=platform,dimension=field,name=name,posts=len(posts),creators=len(supply),
                  share=round(len(posts)/len(batch),4),hits=len(winners),repeat_creators=replicated,
                  median_views=median(r['views'] for r in posts),evidence=grade,
                  example=max(winners or posts,key=lambda r:r['views'])['url']))
        for cid in sorted(repeat):
            posts=sorted(channels[cid],key=lambda r:r['views'],reverse=True)
            hits=[r for r in posts if r['hit']]
            control=[r for r in posts if not r['hit'] and r['format']==hits[0]['format']] or [r for r in posts if not r['hit']]
            queue.extend(hits[:2]+control[:1])
    accounts.sort(key=lambda r:(r['status']!='Repeat',-r['hits'],-r['rate']))
    formats.sort(key=lambda r:(-r['repeat_creators'],-r['hits'],r['share']))
    return accounts,formats,queue

def render(out,a,rows,dropped,accounts,formats):
    e=lambda x:esc(str(x),quote=True)
    def link(url,t):return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(t)}</a>'
    def table(labels,records):
        return '<div class="grid"><table><thead><tr>'+''.join('<th>'+e(k)+'</th>' for k in labels.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+x+'</td>' for x in rec)+'</tr>' for rec in records)+'</tbody></table></div>'
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Format Scout</title>
<style>body{margin:0;background:#f6f5ef;color:#172e2c;font:16px/1.55 system-ui}main{max-width:1140px;margin:auto;padding:30px 5%}header{background:#103632;color:white;border-radius:17px;padding:30px}small{letter-spacing:2px;color:#99f6cb;font-weight:700}h1{font-size:clamp(30px,5vw,56px);line-height:1.05;margin:20px 0}h2{margin:32px 0 6px;line-height:1.18}p{max-width:80ch}a{color:#086e61;text-underline-offset:3px}.grid{max-height:490px;overflow:auto;border:1px solid #d8ded7;border-radius:12px}table{width:100%;border-collapse:collapse;text-align:left;font-size:14px;background:white}th,td{padding:11px 14px;border-bottom:1px solid #e7ebe6}th{position:sticky;top:0;background:#dcebe3;white-space:nowrap}tr:hover{background:#f3fbec}article{background:white;border-left:5px solid #009570;padding:12px 22px;margin:18px 0;border-radius:6px}input{padding:12px;width:min(90%,420px);border:1px solid #8da59b;border-radius:7px;margin:14px 0}b{color:#086e61}header b{color:#abf7bc}</style><main>'''
    page+=f'<header><small>FORMAT SCOUT &nbsp; / &nbsp; {dt.date.today()}</small><h1>{e(a.topic)}</h1><b>{len(rows):,} posts</b> &nbsp; · &nbsp; {len(accounts)} accounts &nbsp; · &nbsp; {sum(x["status"]=="Repeat" for x in accounts)} repeat performers</header>'
    page+=f'<p>Screening rule: up to {a.cap:,} followers, at least {a.minimum} posts, {a.hits} hits and a {a.rate:.0%} hit rate. Each hit needs {a.floor:,}+ views and {a.multiple:g}× followers. {sum(bool(r.get("published")) for r in rows)} posts have dates. Excluded rows: {e(dict(dropped) or "none")}.</p>'
    if a.brief:
        brief=json.loads(a.brief.read_text(encoding='utf-8-sig'))
        page+='<h2>What to test</h2><p>'+e(brief['summary'])+'</p>'
        for card in brief['ideas']:
            page+='<article><b>'+e(card['label'])+'</b><h3>'+e(card['title'])+'</h3>'
            for k in ('evidence','shoot','measure'):page+='<p>'+e(card[k])+'</p>'
            page+=' · '.join(link(r['url'],r['platform']+' · '+r['creator']+' · '+format(r['views'],',')) for vid in card['ids'] for r in rows if r['url'].rstrip('/').split('/')[-1]==vid)+'</article>'
    page+='<h2>Supply and demand by format</h2><p>Supply is the count of creators and share of sampled posts. Demand is approximated by hits on qualifying accounts. Each confirming creator needs two hits in that format. Low supply can reflect sparse search coverage. Titles are provisional. Unclassified posts stay in the denominator.</p>'
    page+=table('Pattern|Platform|Posts|Creators|Share|Hits|Confirming creators|Evidence',(
        [link(r['example'],r['name'])+' · '+e(r['dimension']),e(r['platform']),str(r['posts']),str(r['creators']),f"{r['share']:.1%}",str(r['hits']),str(r['repeat_creators']),e(r['evidence'])] for r in formats))
    page+='<h2>Account screen</h2><p>Repeat performance can come from unrelated topics. Check the actual posts below. Public counts are rounded. Older posts have had more time to accumulate views.</p>'
    page+=table('Creator|Platform|Followers|Posts|Hits|Hit rate|Median views|Status',(
        [e(r['creator']),e(r['platform']),f"{r['followers']:,}",str(r['posts']),str(r['hits']),f"{r['rate']:.0%}",f"{r['median_views']:,.0f}",e(r['status'])] for r in accounts))
    page+='<h2>Post evidence</h2><input aria-label="Filter posts" placeholder="Search creators, formats or titles…" oninput="for(const r of document.querySelectorAll(&quot;main .grid:last-of-type tbody tr&quot;))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">'
    page+=table('Post|Creator|Views|Reach / followers|Format|Basis|Date',(
        [link(r['url'],r['title'] or 'Open post'),e(r['creator']),f"{r['views']:,}",f"{r['ratio']:g}×"+(' ✓' if r['hit'] else ''),e(r['format']),e(r['basis']),e(r.get('published') or '—')] for r in sorted(rows,key=lambda r:-r['views'])))
    (out/'report.html').write_text(page+'</main></html>',encoding='utf8')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True)
    p.add_argument('--topic',default='Video format research');p.add_argument('--brief',type=Path)
    for k,v in dict(cap=25000,minimum=8,hits=3,rate=.20,floor=10000,multiple=3.0,days=0).items():p.add_argument('--'+k,type=type(v),default=v)
    a=p.parse_args()
    if not 0<=a.rate<=1 or min(a.cap,a.minimum,a.hits,a.floor,a.multiple)<=0 or a.days<0:p.error('Check thresholds')
    rows,dropped=load(a.inputs,a)
    if not rows: p.error('No usable observations '+str(dropped))
    accounts,formats,queue=analyze(rows,a)
    a.out.mkdir(parents=True,exist_ok=True)
    for name,batch in [('posts',rows),('accounts',accounts),('patterns',formats),('review',queue)]:
        fields=list(dict.fromkeys(k for r in batch for k in r))
        if batch:write(a.out/(name+'.csv'),[{k:r.get(k,'') for k in fields} for r in batch])
        else:(a.out/(name+'.csv')).write_text('url,title,creator,views\n',encoding='utf8')
    render(a.out,a,rows,dropped,accounts,formats)
    print(len(rows),'posts,',len(accounts),'accounts,',len(queue),'review candidates.',dict(dropped))
if __name__=='__main__':main()
