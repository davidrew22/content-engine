import csv,sys,json,subprocess,tempfile
from pathlib import Path
from types import SimpleNamespace
base=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(base))
from discover import write,count,shorts
from social import normalize
from scout import analyze,load
assert count('1.2 million')==1200000 and count('11.7K')==11700
assert list(shorts({'shortsLockupViewModel':dict(onTap=dict(videoId='abcdefghijk'),accessibilityText='A, B, 14 thousand views - play Short')}))==[('abcdefghijk','A, B',14000)]
a=SimpleNamespace(days=0,cap=25000,minimum=8,hits=3,rate=.2,floor=10000,multiple=3)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.csv'
    sample=normalize([dict(platform='Instagram',account=name,followers=n,posts=[[name+str(i),max(10000,n*3) if i<h else 40,'<script>','Guess'] for i in range(k)]) for name,n,h,k in [('one',1000,1,10),('tiny',100,3,5),('normal',2000,3,15),('big',25001,15,15),('edge',25000,3,15)]])
    write(path,sample+[sample[0]])
    rows,drop=load([path],a)
    acc,fmt,q=analyze(rows,a)
    assert drop['duplicates']==1 and len(rows)==60
    assert {r['account'] for r in acc if r['status']=='Repeat'}=={'normal','edge'}
    assert fmt[0]['repeat_creators']==2 and len(q)==6
    a.days=7
    assert not load([path],a)[0]
    a.days=0
    subprocess.run([sys.executable,str(base/'scout.py'),str(path),'--out',tmp],check=True)
    html=(Path(tmp)/'report.html').read_text(encoding='utf8')
    assert '&lt;script&gt;' in html and '<script>' not in html
    assert 'Cross-channel' in html
print('Smoke tests passed.')
