"""Render the real Scorcery capture. Run from the folder containing round1/."""
from pathlib import Path
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pixels import font_path, read_frame,shot
W,H=2160,3840
sans=font_path('BarlowCondensed-ExtraBold.ttf')
bold=font_path('Bungee-Regular.ttf')
gold='#ffda67'
white='#fff8e9'
ink='#130d28'

def clamp(t):
    return min(1,max(0,t))
def ease(t):
    return 1-(1-clamp(t))**3
def pop(t):
    x=clamp(t)-1
    return 1+2.70158*x**3+1.70158*x**2
def box(t):
    if t<1.7:return min(30,int(31*t/1.7))
    if t<3.25:return 31+min(19,int(20*(t-1.7)/1.55))
    if t<3.55:return 51+min(9,int(10*(t-3.25)/.3))
    if t<5.25:return 61+min(28,int(29*(t-3.55)/1.7))
    return 90+min(48,int(49*(t-5.25)/2.25))

def titles(t,i):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    def text(parts,cy,size,face=bold,width=940,scale=1):
        cy*=2;size*=2;width*=2
        if isinstance(parts,str):parts=[(parts,white)]
        f=ImageFont.truetype(face,size)
        measure=lambda: sum(d.textlength(s,font=f) for s,c in parts)
        f=ImageFont.truetype(face,max(1,round(size*min(1,width/measure())*scale)))
        a,b,c,h=d.textbbox((0,0),'Ag',font=f)
        xx=(W-measure())/2
        yy=cy-(b+h)/2
        sw=max(6,f.size//16)
        for s,color in parts:
            d.text((round(xx),round(yy+sw+4)),s,font=f,fill='#533768',stroke_width=sw+1,stroke_fill=ink)
            d.text((round(xx),round(yy)),s,font=f,fill=color,stroke_width=sw,stroke_fill=ink)
            xx+=d.textlength(s,font=f)
    def spark(x,y,r,color):
        r=max(4,round(2*r)); x,y=int(2*x),int(2*y)
        for u,v in ((1,3),(2,2),(3,1)):
            d.rectangle((x-u*r,y-v*r,x+u*r,y+v*r),fill=color)
    # Fine, irregular starfield in the caption area.
    rng=random.Random(72)
    for j in range(96):
        x=rng.randrange(12,W-12)
        y=rng.randrange(408) if j<61 else rng.randrange(1630,1912)
        radius=1+int(1.7*(1+math.sin(3*t+j))*.5)
        d.rectangle((2*x-2*radius,2*y-2*radius,2*x+2*radius,2*y+2*radius),fill=['#726088','#63517a','#b08099'][j%3])
    for j,(x,y) in enumerate(((105,145),(960,192),(154,1690),(931,1690))):
        spark(x,y,4+1.6*math.sin(t*4+j),gold if j%2==0 else '#ab91eb')
    if i<31:
        text('HOW MANY POINTS CAN',187,87,sans,730)
        text([('ONE WORD',gold),(' EARN?',white)],313,108,scale=.96+.04*pop(t/.2))
    elif i<90:
        text('I CAST',182,85,sans)
        n=min(10,1+(i-31)//2)
        text([('UNCLUCKIFY'[:n],gold)],310,121,width=905,scale=1+.06*math.exp(-((t-3.55)/.11)**2))
    else:
        text('UNCLUCKIFY',160,74,sans)
        text([('60',gold),(' / 100',white)],300,142,width=810,scale=.84+.16*pop((t-5.25)/.29))
        for j in range(16):
            q=clamp((t-5.25-j%3*.032)/.72)
            if 0<q<1:
                theta=j*.63
                spark(540+(-1 if j%2 else 1)*(370+125*ease(q)+25*math.cos(theta)),275+110*math.sin(theta)+100*(q*q-q),6*(1-q),[gold,'#a5eaff',white][j%3])
    if i>=90:
        p=ease((t-5.55)/.19)
        if p:
            text('BEAT 60 WITH ONE WORD',1420+80*(1-p),92,sans,840)
            text([('scorcery.io',gold)],1540+80*(1-p),110,sans)
    else:
        text([('scorcery.io','#c4acee')],1690,69,sans)
    return im

from functools import lru_cache
@lru_cache(maxsize=1)
def matte():
    y,x=np.ogrid[:H,:W]
    r=np.exp(-((x-1080)/1140)**2-((y-880)/620)**2)
    return Image.fromarray(np.uint8([22,13,46]+r[...,None]*[36,19,46]))
@lru_cache(maxsize=1)
def feather():
    alpha=np.minimum(np.arange(1246)/90,np.arange(1246)[::-1]/86).clip(0,1)
    return Image.fromarray(np.uint8(255*alpha[:,None])).resize((W,1246))
def frame(n):
    t=n/30
    i=box(t)
    src=read_frame(Image.open('round1/%03d.jpg'%i))
    k=2.53+.19*ease(t/3.1)+.11*math.exp(-((t-3.63)/.15)**2)+.15*math.exp(-((t-5.36)/.13)**2)
    y=283 if i<90 else 274
    x=217+5*ease(t/3.5)
    rw,rh=540/k,311.5/k
    im=matte().copy()
    im.paste(shot(src,(W,1246),(x-rw,y-rh,x+rw,y+rh)),(0,818),feather())
    pivot,height=(500,1150) if i<90 else (490,496)
    im.paste(shot(src,(W,height),(0,pivot,480,pivot+height/4.5),ui=True),(0,2064))
    art=titles(t,i)
    im.paste(art,mask=art.getchannel('A'))
    return im
