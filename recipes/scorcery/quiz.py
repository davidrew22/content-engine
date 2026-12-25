"""Five seconds to cast. Real captured Scorcery footage, 9 s @ 30 fps."""
import math
from pixels import font_path, shot, read_frame, twice
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

W,H = 2160,3840
NAVY='#140e38'
PURPLE='#5041e5'
CREAM='#fff9e4'
YELL='#e6ff50'
PINK='#ff8e79'
FONT=font_path('BarlowCondensed-ExtraBold.ttf')
TITLE=font_path('Bungee-Regular.ttf')

def sat(t):
    return max(0,min(1,t))

def ease(t):
    return 1-(1-sat(t))**3

def bump(t):
    return 1+.13*math.exp(-17*t)*math.sin(t*23) if t>=0 else 1

@lru_cache(maxsize=128)
def _font(face,sz):
    return ImageFont.truetype(face,sz)

def word(d,s,x,y,size,limit,color=CREAM,face=TITLE,shadow=0,stretch=1):
    size*=2;limit*=2;x*=2;y*=2;shadow*=2
    f=_font(face,size)
    w=f.getlength(s)
    f=_font(face,max(1,round(size*min(1,limit/max(1,w))*stretch)))
    a,b,c,h=f.getbbox(s)
    xx,yy=round(x-(a+c)/2),round(y-(b+h)/2)
    if shadow:
        d.text((xx+shadow//2,yy+shadow),s,font=f,fill=NAVY,stroke_width=8,stroke_fill=NAVY)
    d.text((xx,yy),s,font=f,fill=color,stroke_width=6 if shadow else 0,stroke_fill=NAVY)

def bolt(d,x,y,size,color):
    shape=((-8,-17),(-19,4),(-3,4),(-8,23),(19,-6),(4,-6),(12,-17))
    d.polygon([(round(2*(x+u*size)),round(2*(y+v*size))) for u,v in shape],fill=color)

@lru_cache(maxsize=1)
def board():
    im=Image.new('RGB',(W,H),PURPLE)
    d=ImageDraw.Draw(im)
    for i in range(28):
        a=i*math.tau/28
        d.polygon(twice([(540,850)]+[(540+1510*math.cos(b),850+1510*math.sin(b)) for b in (a,a+.095)]),fill='#594aec')
    for y in range(0,H//2,19):
        for x in range((y//19%2)*10,W//2,20):
            r=round(4.5*max(0,abs(x-540)/540-.23))
            if r:
                d.ellipse((2*x-2*r,2*y-2*r,2*x+2*r,2*y+2*r),fill='#3e31c3')
    return im

def timer(img,seconds):
    # A supersampled dial with one hand sweeping continuously and five ticks.
    dsize=356
    tiles=Image.new('RGBA',(dsize*2,dsize*2))
    d=ImageDraw.Draw(tiles)
    for offset,r,c in [(15,165,NAVY),(0,165,CREAM),(0,151,NAVY)]:
        d.ellipse(tuple(2*a for a in (178-r,172-r+offset,178+r,172+r+offset)),fill=c)
    hue=YELL if seconds>1 else PINK
    d.ellipse((78,66,634,622),outline='#44376d',width=34)
    d.arc((78,66,634,622),start=-90,end=-90+72*seconds,fill=hue,width=34)
    for j in range(5):
        a=j*math.tau/5
        d.line([(356+math.sin(a)*r,344-math.cos(a)*r) for r in (234,282)],fill=NAVY,width=9)
    a=seconds*math.tau/5
    x,y=356+262*math.sin(a),344-262*math.cos(a)
    d.ellipse((x-22,y-22,x+22,y+22),fill=CREAM,outline=NAVY,width=5)
    word(d,str(math.ceil(seconds)),178,172,184,154,hue,stretch=bump((5-seconds)%1))
    dial=tiles
    img.paste(dial,(122,2192),dial)

@lru_cache(maxsize=10)
def source(i):
    with Image.open('round2/%03d.jpg'%i) as src:
        return read_frame(src)

PROMPT=('THESE FLOWERS WANT','TO EAT YOU!')
SPELL='ENFORCE PHOTOSYNTHESIS'
SCORE=70
TYPE,CAST,HIT,LAST=28,56,89,129

def movie_frame(t):
    if t<5:
        # Mirror the idle portion at the ends so only ambient motion repeats.
        p=int(t*18)%(2*TYPE)
        return min(p,2*TYPE-1-p)
    if t<6.18:
        return TYPE+int((t-5)/1.18*(CAST-TYPE))
    if t<7.4:
        return CAST+int((t-6.18)/1.22*(HIT-CAST))
    return HIT+int((t-7.4)/1.6*(LAST-HIT+1))

def frame(n):
    t=n/30
    im=board().copy()
    d=ImageDraw.Draw(im)
    i=movie_frame(t)
    src=source(i)
    # Headline angled like a competition poster. Text stays in the safe area.
    d.polygon(twice([(293,99),(809,99),(777,175),(261,175)]),fill=NAVY)
    word(d,'5 SECOND CHALLENGE',535,136,56,420,YELL,FONT)
    for side in (-1,1):
        bolt(d,535+side*320,135,1.43*bump(t%1),YELL)
    word(d,PROMPT[0],540,263,131,904,CREAM,FONT,8)
    word(d,PROMPT[1],540,404,140,929,YELL,TITLE,10)
    # Pull in on the live animation at cast time.
    zoom=1+.037*ease(t/5)+.026*math.exp(-((t-6.91)/.56)**2)
    cx=240
    cy=283-(9 if CAST<=i<HIT else 0)
    rw=480/zoom
    rh=242/zoom
    box=(max(0,cx-rw/2),cy-rh/2,cx+rw/2,cy+rh/2)
    image=shot(src,(2160,1104),box)
    d.rectangle((0,988,W,2180),fill=NAVY)
    d.rectangle((0,1006,W,2138),fill=CREAM)
    im.paste(image,(0,1020))
    if t<5:
        timer(im,5-t)
        word(d,'WHAT SPELL',688,1197,114,494,CREAM,FONT,8)
        word(d,'WOULD YOU',684,1303,111,494,CREAM,FONT,8)
        word(d,'CAST?',675,1425,122,454,YELL,TITLE,8)
    elif t<7.4:
        word(d,'MY SPELL',540,1160,67,636,CREAM,FONT)
        word(d,SPELL,540,1276,102,923,YELL,FONT,8,stretch=.92+.08*ease((t-5)/.13))
        # The card moves up 9 pixels while scoring. Keep its lower edge above the alert.
        y=622 if i<CAST else 613
        text=shot(src,(1980,556),(16,y,464,y+129),ui=True)
        im.paste(text,(90,2738))
    else:
        word(d,str(SCORE)+' / 100',540,1226,176,788,YELL,TITLE,10,stretch=bump(t-7.4))
        word(d,'CAN YOU BEAT IT?',540,1403,131,842,CREAM,FONT,7)
    word(d,'scorcery.io',540,1710 if 5<=t<7.4 else 1580,84,510,CREAM,FONT)
    return im

def render():
    for n in range(270):
        yield frame(n)
