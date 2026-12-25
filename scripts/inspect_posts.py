"""Review public YouTube storyboard frames without loading audio or downloading videos."""
import csv,io,json,re,urllib.request,urllib.parse,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from visuals import sheet,Image
from discover import write,fetch

def inspect(row):
    row=dict(row,published='',seconds='',description='',preview='unavailable')
    images=[]
    try:
        vid=re.fullmatch(r'https://www.youtube.com/shorts/([\w-]{11})',row['url'])[1]
        req=urllib.request.Request('https://www.youtube.com/watch?v='+vid,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US'})
        with fetch(req,timeout=12) as res:s=res.read(8000000).decode()
        d=json.JSONDecoder().raw_decode(s.split('var ytInitialPlayerResponse = ')[1])[0]
        v=d['videoDetails']
        if v['videoId']!=vid or v['channelId']!=row['account']: raise ValueError()
        row.update(seconds=v['lengthSeconds'],description=v.get('shortDescription','')[:1000],
            published=d.get('microformat',{}).get('playerMicroformatRenderer',{}).get('publishDate','')[:10])
        specs=d['storyboards']['playerStoryboardSpecRenderer']['spec'].split('|')
        level=len(specs)-2
        fields=specs[-1].split('#')
        w,h,n,cols,lines,interval=map(int,fields[:6])
        if not 0<n<100000 or not 0<w*h*cols*lines<24000000:raise ValueError()
        tiles={};times=[]
        for index in sorted(set(round((n-1)*f) for f in [0,.12,.3,.55,.77,.97])):
            tile,idx=divmod(index,cols*lines)
            if tile not in tiles:
                url=specs[0].replace('$L',str(level)).replace('$N',fields[6]).replace('$M',str(tile))+'&sigh='+fields[7]
                parts=urllib.parse.urlparse(url)
                if parts.scheme!='https' or not parts.hostname.endswith('.ytimg.com'):raise ValueError()
                with urllib.request.urlopen(url,timeout=10) as r:tiles[tile]=Image.open(io.BytesIO(r.read(4000000)))
            x,y=idx%cols*w,idx//cols*h
            images.append(tiles[tile].crop((x,y,x+w,y+h)))
            times.append(str(round(index*(interval/1000 or int(row['seconds'])/n),1)))
        row['preview']='approx seconds '+', '.join(times)
    except Exception as e:row['preview']='unavailable '+type(e).__name__+' '+str(getattr(e,'code',''))
    return row,images

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--limit',type=int,default=18)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with a.source.open(encoding='utf-8-sig',newline='') as f:batch=list(csv.DictReader(f))[:min(60,max(1,a.limit))]
    reviews=[];details=[]
    with ThreadPoolExecutor(3) as pool:
        for r,images in pool.map(inspect,batch):
            details.append(r)
            reviews.append((f"{r['url'].split('/')[-1]} | {r['published']} | {r['views']} | {r['seconds']}s | {r['preview']} | {r['title']}",images))
    write(a.out/'details.csv',details)
    for k in range(0,len(reviews),7):sheet(reviews[k:k+7],a.out/f'board-{k//7+1}.jpg')
    print(len(details),'posts inspected;',sum(bool(x[1]) for x in reviews),'storyboards')
if __name__=='__main__':main()
