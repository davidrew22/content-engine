from pixels import font_path, read_frame,shot,twice
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from math import sin,pi
ink='#110f21'
gold='#ffcd44'
white='#fffaee'
accents=('#ffc872','#63f0c6','#d0a5ff')
cast=(61,56,60)
impact=(90,89,82)
scores=(60,70,84)
labels=('Uncluckify','Enforce photosynthesis','Teleport avalanche sunward')
goals=('Fix the king','Survive the flowers','Stop the avalanche')
@lru_cache(132)
def source(r,i):
    return read_frame(Image.open(f'round{r+1}/{i:03d}.jpg'))
@lru_cache(140)
def font(s,heavy):
    return ImageFont.truetype(font_path('Bungee-Regular.ttf') if heavy else font_path('BarlowCondensed-ExtraBold.ttf'),s)
def write(d,txt,x,y,maxw,sz,color=white,block=False,left=False,edge=0):
    x*=2;y*=2;maxw*=2;sz*=2;edge*=2
    f=font(sz,block)
    if f.getlength(txt)>maxw:f=font(int(sz*maxw/f.getlength(txt)),block)
    a,b,c,h=f.getbbox(txt)
    d.text((round(x-(a if left else (a+c)/2)),round(y-(b+h)/2)),txt,font=f,fill=color,stroke_width=edge,stroke_fill=ink)
def frame(n):
    im=Image.new('RGB',(2160,3840),ink)
    d=ImageDraw.Draw(im)
    for x in range(-60,1200,60):
        d.line((2*x-400,600,2*x+320,-120),fill='#1e1a32',width=38)
    write(d,'MORE WORDS,' if n<301 else '3 WORDS',540,117,890,108,white,True)
    write(d,'MORE DAMAGE?' if n<301 else '84 DAMAGE!',540,224,890,114,gold,True)
    for r in range(3):
        k=n-30-90*r
        y=309+r*423
        active=0<=k<90
        col=accents[r]
        if k<0: idx=(n//2)%25+3
        elif k<28:idx=5+int(k*.7)
        elif k<60:idx=cast[r]+int((impact[r]-cast[r])*(k-28)/32)
        else: idx=impact[r]+min(38,int((k-60)*.7))
        clip=source(r,idx)
        top=(239,218,232)[r]-(9 if r==1 and 56<=idx<89 else 0)
        z=(sin(pi*min(1,max(0,k/83)))**2)*9
        bg=shot(clip,(2160,826),(29+z,top+z*.35,437-z,top+156-z*.35))
        if not active and 30<=n<300:bg=bg.point(lambda v:v*(.55 if k<0 else .76))
        im.paste(bg,(0,2*y))
        d.rectangle((0,2*y,2159,2*y+826),outline=col if active else ink,width=14)
        d.polygon(twice([(0,y),(308,y),(280,y+79),(0,y+79)]),fill=col)
        write(d,str(r+1)+(' WORD' if r==0 else ' WORDS'),146,y+39,246,52,ink,True)
        if k>=60:
            sz=106+int(24*sin(pi*min((k-60)/9,1)))
            write(d,str(scores[r]),877,y+63,183,sz,col,True,edge=7)
        else:
            write(d,'?',877,y+65,130,106,white,True,edge=7)
        caption=goals[r] if k<0 else labels[r]
        d.rounded_rectangle((152,2*y+632,2008,2*y+812),34,fill=ink)
        write(d,caption,528,y+358,860,80,white if k<0 else col)
        if active:d.rectangle((0,2*y+810,int(2160*min(1,k/60)),2*y+824),fill=col)
    write(d,'CAN YOU BEAT 84?' if n>=270 else 'SCORCERY.IO',540,1660,842,79,gold if n>=270 else white,True)
    if n>=270:write(d,'scorcery.io',540,1750,640,76)
    return im
def render():
    for i in range(360):yield frame(i)
