const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const {execFileSync,spawnSync}=require("node:child_process");
const {demux,difference,candidate,analyzeLocalFrames,inspectLocalFrame}=require("../web/frame-file.js");

test("local visual change score separates a hard cut from motion",()=>{
  const blue=Uint8Array.from([0,0,255,255,0,0,255,255]);
  const red=Uint8Array.from([255,0,0,255,255,0,0,255]);
  assert.equal(difference(null,blue),0);
  assert.equal(difference(blue,blue),0);
  assert.equal(difference(blue,red),2/3);
  assert.ok(candidate(difference(blue,red),[0,0,0]));
  assert.ok(!candidate(.18,[.15,.16,.17]));
  assert.ok(!candidate(.08,[]));
});

test("truncated MP4 and oversized files are rejected",async()=>{
  assert.throws(()=>demux(new ArrayBuffer(4)),/H.264/);
  assert.throws(()=>demux(new ArrayBuffer(64)),/H.264/);
  await assert.rejects(analyzeLocalFrames({size:251658241}),/240 MiB/);
});

const haveFfmpeg=["ffmpeg","ffprobe"].every(exe=>spawnSync(exe,["-version"],{windowsHide:true}).status===0);
test("AVC sample offsets, keyframes and B-frame timing match ffprobe", {skip:!haveFfmpeg},async t=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"format-scout-frame-test-"));
  const file=path.join(dir,"fixture.mp4");
  t.after(()=>{ fs.rmSync(file,{force:true}); fs.rmdirSync(dir); });
  execFileSync("ffmpeg",["-v","error","-f","lavfi","-i","testsrc2=size=160x96:rate=30:duration=3",
    "-an","-c:v","libx264","-bf","3","-g","30","-pix_fmt","yuv420p","-movflags","+faststart",file],{windowsHide:true});
  const bytes=Uint8Array.from(fs.readFileSync(file)).buffer;
  const movie=demux(bytes);
  const probe=JSON.parse(execFileSync("ffprobe",["-v","error","-show_packets","-of","json",file],{windowsHide:true}));
  assert.equal(movie.samples.length,90);
  assert.equal(movie.duration,3);
  assert.equal(movie.config.codedWidth,160);
  assert.equal(movie.config.codedHeight,96);
  assert.match(movie.config.codec,/^avc1\.[a-f0-9]{6}$/);
  assert.ok(movie.samples.some((s,i)=>s.frame!==i));
  movie.samples.forEach((s,i)=>{
    const p=probe.packets[i];
    assert.equal(s.offset,+p.pos);
    assert.equal(s.size,+p.size);
    assert.equal(s.key,p.flags.includes("K"));
    assert.equal(s.timestamp,Math.round(Number(p.pts_time)*1e6));
  });
  assert.equal(movie.timeline[30].timestamp,1000000);
  assert.throws(()=>demux(bytes.slice(0,-5)),/H.264/);

  // Exercise the orchestration in Node with test doubles for browser-only APIs.
  const stub=(key,value)=>{
    const old=globalThis[key];
    t.after(()=>{ if(old===undefined) delete globalThis[key]; else globalThis[key]=old; });
    globalThis[key]=value;
  };
  stub("EncodedVideoChunk",class{constructor(opts){Object.assign(this,opts);}});
  stub("VideoDecoder",class {
    static async isConfigSupported(){return {supported:true};}
    constructor({output}){this.output=output;this.frames=[];this.decodeQueueSize=0;}
    configure(){} close(){}
    decode(chunk){this.frames.push(chunk);}
    async flush(){
      for (const {timestamp} of this.frames.sort((a,b)=>a.timestamp-b.timestamp))
        this.output({timestamp,displayWidth:160,displayHeight:96,close(){}});
    }
  });
  stub("document",{createElement:()=>{
    let timestamp;
    return {getContext:()=>({translate(){},rotate(){},drawImage(f){timestamp=f.timestamp;},
      getImageData:()=>({data:new Uint8Array(12).fill(timestamp>=1e6?255:0)})}),
      toDataURL:()=>"jpeg-"+timestamp};
  }});
  const local=new Blob([bytes]);
  const progress=[];
  const report=await analyzeLocalFrames(local,n=>progress.push(n));
  assert.equal(report.frames,90);
  assert.ok(report.samples.length<=70);
  assert.deepEqual(report.changes,[{t:1,frame:30,score:1}]);
  assert.equal(progress.at(-1),1);
  assert.deepEqual(await inspectLocalFrame(local,31),{frame:31,t:1.033333,thumb:"jpeg-1033333"});
  await assert.rejects(inspectLocalFrame(local,90),/valid frame/);
});
