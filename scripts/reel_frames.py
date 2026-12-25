"""Read only visual samples from an Instagram public embed. No sign-in, audio, or media files."""
import base64
import http.client
import io
import json
import re
import time
import urllib.parse
from contextlib import closing
from struct import unpack_from

import av
import numpy as np

UA = {'User-Agent':'Mozilla/5.0', 'Accept-Language':'en-US'}
LIMIT = 48_000_000


def public_source(url):
    m = re.fullmatch(r'https://www\.instagram\.com/([\w.]+)/reel/([\w-]+)/?',url,re.ASCII)
    if not m:
        raise ValueError("Use a creator's public Instagram Reel.")
    with closing(http.client.HTTPSConnection('www.instagram.com', timeout=14)) as client:
        client.request('GET','/reel/'+m[2]+'/embed/',headers=UA)
        response=client.getresponse()
        if response.status != 200:
            raise ValueError(f'Embed unavailable ({response.status})')
        data=response.read(3000000).decode('utf-8').replace('\\"','"')
    match=re.search(r'"video_url":"(https:[^"]+)"',data)
    if not match or f'"shortcode":"{m[2]}"' not in data or f'"username":"{m[1].lower()}"' not in data.lower():
        raise ValueError('No matching public embed with video.')
    raw=json.loads('"'+match[1].replace('\\\\','\\')+'"')
    parsed=urllib.parse.urlsplit(raw.replace('\\/','/').replace('\\u0026','&'))
    if parsed.scheme!='https' or not (parsed.hostname or '').endswith('.cdninstagram.com') or parsed.port or parsed.username:
        raise ValueError('Unsupported media host.')
    return parsed


def u32(b, i=0):
    return unpack_from('>I',b,i)[0]


def children(b):
    pos=0
    while pos+8<=len(b):
        n=u32(b,pos)
        if n<8 or pos+n>len(b):
            raise ValueError('Unsupported box size')
        yield b[pos+4:pos+8], b[pos+8:pos+n]
        pos+=n


def visual_ranges(moov):
    """Translate MP4 chunk and sample tables into video-only byte ranges."""
    for typ,track in children(moov):
        if typ!=b'trak':
            continue
        media=dict(children(dict(children(track))[b'mdia']))
        if media[b'hdlr'][8:12]!=b'vide':
            continue
        table=dict(children(dict(children(media[b'minf']))[b'stbl']))
        sizes, offsets, runs = (table[k] for k in (b'stsz',b'stco',b'stsc'))
        ns,nc,nr=u32(sizes,8),u32(offsets,4),u32(runs,4)
        if not (0<nr<=nc<=ns<=7200 and nc<=2400):
            raise ValueError('Only short clips are supported.')
        starts=[unpack_from('>III',runs,8+i*12) for i in range(nr)]
        ranges=[]
        si=ri=0
        for i in range(nc):
            if ri+1<nr and i+1>=starts[ri+1][0]:
                ri+=1
            number=starts[ri][1]
            if number<1 or si+number>ns:
                raise ValueError('Invalid chunk count')
            length=u32(sizes,4)*number or sum(u32(sizes,12+4*k) for k in range(si,si+number))
            pos=u32(offsets,8+4*i)
            if ranges and sum(ranges[-1])==pos:
                ranges[-1][1]+=length
            else:
                ranges.append([pos,length])
            si+=number
        if si!=ns:
            raise ValueError('Incomplete sample table')
        return ranges, ns
    raise ValueError('Missing video track')


def visual_buffer(url, progress):
    src=public_source(url)
    with closing(http.client.HTTPSConnection(src.hostname,timeout=15)) as conn:
        def read(pos,n):
            if n<=0 or n+pos>LIMIT:
                raise ValueError('Clip exceeds the analysis limit')
            end=pos+n-1
            conn.request('GET',src.path+'?'+src.query,headers={**UA,'Range':f'bytes={pos}-{end}'})
            resp=conn.getresponse()
            if resp.status!=206 or not resp.getheader('Content-Range','').startswith(f'bytes {pos}-{end}/'):
                raise ValueError(f'Video-only range unavailable ({resp.status})')
            data=resp.read(n+1)
            if len(data)!=n:
                raise ValueError('Incomplete range')
            return data
        pos=0
        buf=io.BytesIO()
        ranges=None
        for _ in range(12):
            head=read(pos,8)
            n=u32(head)
            if not 8<=n<=LIMIT-pos:
                raise ValueError('Unsupported media size')
            buf.write(head)
            if head[4:]==b'mdat':
                break
            if head[4:] not in (b'moov',b'ftyp',b'free') or n>2000000:
                raise ValueError('Unsupported MP4 metadata')
            data=read(pos+8,n-8) if n>8 else b''
            if head[4:]==b'moov':
                ranges,ns=visual_ranges(data)
            buf.write(data)
            pos+=n
        if not ranges or head[4:]!=b'mdat':
            raise ValueError('Need a public, indexed video')
        buf.truncate(pos+n)
        buf.seek(pos+n-1)
        buf.write(b'\0')
        previous=pos+8
        for idx,(start,length) in enumerate(ranges):
            if start<previous or start+length>pos+n:
                raise ValueError('Out of range sample')
            buf.seek(start)
            buf.write(read(start,length))
            previous=start+length
            if idx%50==0:
                progress(idx,len(ranges))
            time.sleep(.075)
        buf.seek(0)
        return buf,ns


def review(buf,expected):
    samples,series,changes=[],[],[]
    last=None
    with av.open(buf,format='mp4') as source:
        track=source.streams.video[0]
        if not 0<track.width*track.height<=4096*2160 or not .2<=track.width/track.height<=5:
            raise ValueError('Unsupported resolution')
        duration=float(track.duration*track.time_base)
        if not 0<duration<=180:
            raise ValueError('Only clips up to three minutes are supported')
        for i,frame in enumerate(source.decode(track)):
            if i==0:
                origin=frame.time
            t=round(frame.time-origin,4)
            pix=frame.reformat(width=72,height=128,format='gray').to_ndarray().astype(np.int16)
            score=0 if last is None else round(float(np.abs(pix-last).mean()/255),5)
            last=pix
            series.append([t,score])
            if not samples or t>=len(samples)*max(.25,duration/140) or i+1==expected:
                out=io.BytesIO()
                frame.reformat(width=180,height=round(180*track.height/track.width),format='rgb24').to_image().save(out,'JPEG',quality=80)
                samples.append(dict(t=t,frame=i,thumb='data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()))
    if len(series)!=expected:
        raise ValueError('Incomplete decode')
    threshold=max(.115,float(np.median([x[1] for x in series]))*3)
    for i in sorted(range(len(series)),key=lambda k:-series[k][1]):
        t,score=series[i]
        if score<threshold or len(changes)>=32:
            break
        if all(abs(t-c['t'])>.22 for c in changes):
            changes.append(dict(frame=i,t=t,score=score))
    return dict(duration=round(duration,4),frames=len(series),method='reel',samples=samples,
                series=series,changes=sorted(changes,key=lambda c:c['t']))


def analyze(row, progress=lambda done,total:None):
    return review(*visual_buffer(row['url'],progress))
