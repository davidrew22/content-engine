"""Edge-aware cleanup and pixel-preserving camera sampling for recorded gameplay."""
import os
from pathlib import Path

def font_path(name):
    return str(Path(__file__).resolve().parents[2] / 'fonts' / name)

from PIL import Image,ImageFilter
import numpy as np
def twice(pts):
    return [(x*2,y*2) for x,y in pts]
CUDA=os.getenv('SCORCERY_GPU')=='1'
if CUDA:
    import torch
    import torch.nn.functional as F
    from functools import lru_cache
    @lru_cache(maxsize=8)
    def pixel_centers(w,h):
        return (torch.arange(w,device='cuda')+.5)/w,(torch.arange(h,device='cuda')+.5)/h
def read_frame(src):
    rgb=src.convert('RGB')
    if not CUDA:
        return rgb.filter(ImageFilter.UnsharpMask(radius=1,percent=22,threshold=8))
    a=torch.from_numpy(np.array(rgb)).to(device='cuda',dtype=torch.float32).permute(2,0,1)[None]
    # Smooth JPEG ringing within flat colors, leaving strong edges alone.
    b=F.pad(a,(1,1,1,1),mode='replicate')
    total=a*2.
    weight=2.
    for v in range(3):
        for u in range(3):
            if v==u==1:continue
            s=b[:,:,v:v+854,u:u+480]
            w=torch.exp(-((s-a)**2).mean(1,keepdim=True)/156.)*(.72 if u!=1 and v!=1 else 1)
            total+=w*s
            weight=weight+w
    base=.32*a+.68*total/weight
    detail=base-F.avg_pool2d(base,3,1,1,count_include_pad=False)
    return (base+.2*detail.clamp(-25,25)).clamp(0,255)
def shot(src,size,box,ui=False):
    if not CUDA:return src.resize(size,Image.Resampling.BICUBIC,box)
    x,y=pixel_centers(*size)
    left,top,right,bottom=box
    x=x*(right-left)+left
    y=y*(bottom-top)+top
    if not ui:
        # Keep the square pixels crisp with a narrow, antialiased transition.
        def sharp(p):
            return p-.119*torch.sin(6.28318530718*(p-.5))
        x,y=sharp(x),sharp(y)
    gy,gx=torch.meshgrid(y/427-1,x/240-1,indexing='ij')
    grid=torch.stack((gx,gy),dim=-1)
    out=F.grid_sample(src,grid[None],mode='bicubic' if ui else 'bilinear',padding_mode='border',align_corners=False)
    return Image.fromarray(out[0].permute(1,2,0).round_().clamp_(0,255).byte().contiguous().cpu().numpy())
