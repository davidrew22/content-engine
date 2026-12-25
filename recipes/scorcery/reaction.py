"""Deadpan cut. Run from the capture folder. Uses only the recorded round and local fonts."""
import math
from pixels import font_path, read_frame,shot
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 2160, 3840
BG = '#110b21'
CREAM = '#fffaf0'
YELLOW = '#ffda52'
LIME = '#b8ff76'


def sat(t):
    return max(0., min(t, 1.))


def smooth(t):
    t = sat(t)
    return t*t*(3-2*t)


def popup(t):
    return 1 + .16 * math.sin(sat(t/8)*math.pi) * (1-sat(t/8))


@lru_cache(12)
def src(i):
    with Image.open(Path('round1') / f'{i:03}.jpg') as im:
        return read_frame(im)


def camera(i, x, y, w):
    h = w*H/W
    return shot(src(i),(W,H),
                         box=(x-w*.5,y-h*.5,x+w*.5,y+h*.5))


@lru_cache(48)
def letters(s, size, cap, color, font, tilt):
    size*=2;cap*=2
    typefile = (font_path('BarlowCondensed-ExtraBold.ttf') if font=='sans' else font_path('Bungee-Regular.ttf'))
    f = ImageFont.truetype(typefile, size)
    if f.getlength(s) > cap:
        f = ImageFont.truetype(typefile, max(1,int(size*cap/f.getlength(s))))
    l,t,r,b = f.getbbox(s)
    border = max(12, round(f.size*.072))
    pad = border*3
    title = Image.new('RGBA', (r-l+2*pad,b-t+2*pad))
    d = ImageDraw.Draw(title)
    for offset, fill in [(border,BG),(0,color)]:
        d.text((pad-l,pad-t+offset), s, fill, f,
               stroke_width=border,stroke_fill=BG)
    if tilt:
        title = title.rotate(tilt,Image.Resampling.BICUBIC,expand=True)
    return title


def cap(img, text, y, size, color=CREAM, tilt=0, font='sans', limit=800, scale=1., x=510):
    x*=2;y*=2
    art = letters(text,size,limit,color,font,tilt)
    if scale!=1.:
        art = art.resize((int(art.width*scale),int(art.height*scale)),Image.Resampling.BICUBIC)
    img.paste(art,(round(x-art.width/2),round(y-art.height/2)),art)


def rays(img, cx, cy, angle, t, color=YELLOW):
    # Three short comic ink marks just outside the character's head.
    d = ImageDraw.Draw(img)
    step=smooth(t/3)
    for k in (-1,0,1):
        a=math.radians(angle+k*25)
        u,v=math.cos(a),math.sin(a)
        reach=step*(130 if k else 172)
        if reach<2:
            continue
        for outline in [True,False]:
            pad=10 if outline else 0
            pts=[(2*(cx+u*r-v*l),2*(cy+v*r+u*l)) for r,l in
                 [(17-pad,0),(reach+pad,-21-pad),(reach+pad,21+pad)]]
            d.polygon(pts, fill=BG if outline else color)


def frame(n):
    if n<47:
        # Begin on the wizard, then reverse to the royal subject.
        s=round(30*n/46)
        if n<16:
            im=camera(s,94,284,128-8*smooth(n/16))
        else:
            z=smooth((n-16)/6)
            im=camera(s,330,281+7*z,133-18*z)
            if n<32:
                rays(im,285,830,-134,n-16)
        cap(im,'I turned the king',300,140)
        if n>=16:
            cap(im,'into a chicken.',480,139,YELLOW,3,limit=796,scale=popup(n-16))
    elif n<70:
        # 23-frame held reaction, hard smash cut, no optical morphing.
        im=ImageOps.grayscale(camera(14,91,315,91)).convert('RGB')
        cap(im,'I CAN',296,152,CREAM,0,'block')
        cap(im,'FIX THIS.',1444,174,CREAM,0,'block')
    elif n<112:
        # Enlarge the exact field contents from each captured keystroke.
        s=31+min(29,int((n-70)*.70))
        im=camera(s,97,283,130-5*smooth((n-70)/40))
        cap(im,'My spell?',239,144,CREAM,-3)
        # The field itself supplies the letters and caret, no retyped overlay.
        field=shot(src(s),(1568,544),(24,631,122,665),ui=True)
        surface=ImageDraw.Draw(im)
        surface.rounded_rectangle((216,730,1824,1324),radius=30,fill=BG)
        surface.rounded_rectangle((220,728,1820,1304),radius=24,fill='#c6a4ff')
        im.paste(field,(236,744))
        if 99<=n<112:
            rays(im,915,395,-58,n-99)
    elif n<147:
        s=61+round((n-112)*28/34)
        pan=smooth((s-63)/9)
        # The spell traverses the actual scene from left to right.
        im=camera(s,121+204*pan,280,131-9*smooth((n-128)/17))
        if 132<=n<147:
            for i in range(1+(n-132)//5):
                x=444+i*66
                ImageDraw.Draw(im).ellipse((2*x-46,614,2*x+46,706),fill=CREAM,outline=BG,width=16)
    elif n<190:
        s=90+round((n-147)*26/42)
        p=smooth((n-154)/5)
        # Follow the bob of the frog and preserve the original damage pop.
        im=camera(s,332,272+7*p,123-15*p)
        if n>=156:
            cap(im,'A FROG?!',1463,167,LIME,-5,'block',742,popup(n-156))
    else:
        s=117+round((n-190)*21/49)
        im=camera(s,330,274,132-3*smooth((n-190)/44))
        if n>=193:
            cap(im,'Still a chicken.',232,143,CREAM,2,scale=popup(n-193))
        if n>=201:
            cap(im,'60 / 100',430,149,YELLOW,0,'block',680,popup(n-201))
            cap(im,'scorcery.io',598,99)
    return im


def render():
    for n in range(240):
        yield frame(n)
