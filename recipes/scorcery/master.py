import os,subprocess,json,zipfile,time
from pathlib import Path
import torch,numpy as np
root = Path(__file__).resolve().parents[2]
work = root / 'runs' / 'scorcery'
for folder, count in [('round1',139),('round2',130),('round3',130)]:
    for i in range(count):
        frame = work / folder / f'{i:03}.jpg'
        if not frame.is_file():
            raise SystemExit(f'Missing {frame}. See recipes/scorcery/README.md for capture instructions.')
os.chdir(work)
if Path("Scorcery-4K.zip").exists() or list(work.glob("Scorcery-*-4K.mp4")):
    raise SystemExit("Move earlier exports out of runs/scorcery before rendering.")

os.environ['SCORCERY_GPU']='1'
import quiz,reaction,story,one
device=torch.cuda.get_device_name(0)

print('Gameplay restoration and 4K compositing on',device,flush=True)
m=torch.tensor([[.2126,.7152,.0722],[-.114572,-.385428,.5],[.5,-.454153,-.045847]],device='cuda').T.contiguous()
def finish(im):
    assert im.size==(2160,3840) and im.mode=='RGB'
    rgb=torch.from_numpy(np.asarray(im).copy()).to('cuda',dtype=torch.float32)
    yuv=rgb@m
    uv=yuv[:,:,1:].reshape(1920,2,1080,2,2).mean((1,3)).permute(2,0,1)
    out=torch.cat(((yuv[:,:,0]*(219/255)+16).flatten(),(uv*(224/255)+128).flatten()))
    return out.round_().byte().cpu().numpy().tobytes()
raw=['ffmpeg','-n','-loglevel','error','-f','rawvideo','-pix_fmt','yuv420p','-s','2160x3840','-r','30','-i','-','-an']
nv=['-c:v','h264_nvenc','-preset','p6','-rc','constqp','-qp','13','-profile:v','high','-bf','3']
sw=['-c:v','libx264','-preset','veryfast','-crf','12','-profile:v','high']
end=['-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
test=subprocess.run(raw+nv+['-f','null','-'],input=bytes(2160*3840*3//2),stderr=subprocess.PIPE)
encoder=nv if test.returncode==0 else sw
print('Encoder',encoder[1],flush=True)
with zipfile.ZipFile('Scorcery-4K.zip','x') as z:
    for mod,slug,n in [(one,'One-Word',225),(quiz,'Play-Along',270),(reaction,'Reaction',240),(story,'Spell-Ladder',360)]:
        name='Scorcery-'+slug+'-4K.mp4'
        start=time.time()
        with subprocess.Popen(raw+encoder+end+[name],stdin=subprocess.PIPE) as proc:
            for i in range(n):
                proc.stdin.write(finish(mod.frame(i)))
                if i and i%100==0:print(slug,i,round(time.time()-start),flush=True)
            proc.stdin.close()
            assert proc.wait()==0
        stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',name]))['streams'][0]
        assert int(stream['nb_frames'])==n and stream['pix_fmt']=='yuv420p'
        print(name,n,'frames',Path(name).stat().st_size,flush=True)
        z.write(name)
print('Ready',Path('Scorcery-4K.zip').stat().st_size,flush=True)
