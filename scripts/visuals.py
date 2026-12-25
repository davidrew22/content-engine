"""Create review sheets from public preview images or explicitly supplied local videos."""
import argparse,csv,re,subprocess,urllib.request,io,math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps

def preview(pair):
    vid,n=pair
    try:
        with urllib.request.urlopen(f'https://i.ytimg.com/vi/{vid}/{n}.jpg',timeout=10) as r:
            data=r.read(1500000)
        return Image.open(io.BytesIO(data)).convert('RGB')
    except Exception:return None

def sheet(rows,path):
    canvas=Image.new('RGB',(900,len(rows)*167),'#121923')
    draw=ImageDraw.Draw(canvas)
    for i,(label,frames) in enumerate(rows):
        y=i*167
        draw.text((10,y+3),label.encode('ascii','replace').decode()[:125],fill='white')
        for j,frame in enumerate(frames):
            if frame is None:continue
            w=900//len(frames)
            pic=ImageOps.contain(frame,(w-3,141))
            canvas.paste(pic,(j*w+(w-pic.width)//2,y+21))
    canvas.save(path,quality=93)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--limit',type=int,default=12)
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    rows=[]
    if a.source.suffix.lower()=='.csv':
        with a.source.open(encoding='utf-8-sig',newline='') as f:
            samples=list(csv.DictReader(f))[:min(40,max(1,a.limit))]
        with ThreadPoolExecutor(4) as pool:
            for row in samples:
                match=re.fullmatch(r'https://www.youtube.com/shorts/([\w-]{11})',row['url'])
                if not match:continue
                vid=match[1]
                images=list(pool.map(preview,[(vid,i) for i in ('hqdefault',1,2,3)]))
                rows.append((f"{vid} | {row['views']} views | {row['creator']} | {row['title']}",images))
    else:
        src=str(a.source.resolve(strict=True))
        duration=float(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_entries','format=duration','-of','csv=p=0',src]))
        times=sorted(set(round(x,3) for x in [0,min(1,duration*.1),min(3,duration*.2)]+[duration*i/12 for i in range(1,12)]+[duration*.98]))
        for k in range(0,len(times),5):
            frames=[]
            for t in times[k:k+5]:
                data=subprocess.check_output(['ffmpeg','-loglevel','error','-protocol_whitelist','file','-ss',str(t),'-i',src,'-frames:v','1','-vf','scale=480:-2','-f','image2pipe','-vcodec','png','-'])
                frames.append(Image.open(io.BytesIO(data)) if data else None)
            rows.append(('Seconds   '+'   /   '.join(map(str,times[k:k+5])),frames))
    for k in range(0,len(rows),7):sheet(rows[k:k+7],a.out/f'review-{1+k//7}.jpg')
    print(len(rows),'rows;',sum(im is not None for _,ims in rows for im in ims),'images. Public previews are not timed frames.')
if __name__=='__main__':main()
