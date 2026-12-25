"""Convert compact browser observations to the shared CSV schema. No credentials."""
from discover import write,count
import argparse,json,re
from pathlib import Path

def normalize(profiles):
    rows=[]
    for p in profiles:
        name=p['account'];platform=p['platform']
        if platform not in ('TikTok','Instagram') or not re.fullmatch(r'[\w.]{1,50}',name):raise ValueError(name)
        for i,item in enumerate(p['posts'],1):
            vid,views,*notes=item
            if not re.fullmatch(r'[\w-]+',vid):raise ValueError(vid)
            url=f'https://www.tiktok.com/@{name}/video/{vid}' if platform=='TikTok' else f'https://www.instagram.com/{name}/reel/{vid}/'
            title,fmt,style,date=(notes+['']*4)[:4]
            rows.append(dict(platform=platform,account=name,creator='@'+name,followers=count(str(p['followers'])),
             views=count(str(views)),url=url,title=title or 'Caption not inspected',format=fmt,style=style,
             published=date,position=i,basis='reviewed' if fmt else 'grid only',observed=p.get('observed','')))
    return rows
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('profiles',type=Path);parser.add_argument('out',type=Path)
    args=parser.parse_args()
    data=normalize(json.loads(args.profiles.read_text(encoding='utf-8-sig')))
    if not data:parser.error('No posts')
    write(args.out,data)
    print(len(data),'social posts')
