// Local, silent H.264 inspection. Only the video sample table is decoded.
// Nothing is played, sent to a service or written to disk.
(() => {
  "use strict";
  const MAX_BYTES = 240 * 1024 * 1024, MAX_FRAMES = 15000;
  const invalid = "Use a complete, non-fragmented H.264 MP4. Export the clip as a standard MP4 and try again.";
  function check(condition, message = invalid) {
    if (!condition) throw new Error(message);
  }

  function demux(bytes) {
    check(bytes.byteLength <= MAX_BYTES, "Choose a video up to 240 MiB.");
    const view = new DataView(bytes);
    const root = {start: 0, end: bytes.byteLength};
    function number(box, pos, width = 4, signed = false) {
      const at = box.start + pos;
      check(pos >= 0 && at + width <= box.end);
      if (width === 8) {
        const n = Number(view.getBigUint64(at));
        check(Number.isSafeInteger(n));
        return n;
      }
      if (width === 2) return view.getUint16(at);
      return signed ? view.getInt32(at) : view.getUint32(at);
    }
    const tag = (box, at) => String.fromCharCode(...new Uint8Array(bytes,box.start + at,4));
    function boxes(parent, offset = 0) {
      const result = [];
      for (let pos = offset; pos < parent.end-parent.start;) {
        check(result.length <= MAX_FRAMES && parent.start + pos + 8 <= parent.end);
        let size = number(parent, pos), header = 8;
        if (size === 1) { header = 16; size = number(parent, pos+8, 8); }
        else if (!size) size = parent.end-parent.start-pos;
        const start = parent.start + pos, end = start + size;
        check(size >= header && end <= parent.end);
        result.push({type: tag(parent, pos+4), start: start+header, end});
        pos += size;
      }
      return result;
    }
    function get(list, type) {
      const box = list.find(b => b.type === type);
      check(box);
      return box;
    }
    function entries(box, stride, max = MAX_FRAMES) {
      const n = number(box,4);
      check(n <= max && 8+n*stride <= box.end-box.start);
      return n;
    }
    const file = boxes(root), movie = boxes(get(file, "moov"));
    check(!file.some(b => b.type === "moof") && !movie.some(b => b.type === "mvex"));
    let media, track;
    for (const entry of movie.filter(b => b.type === "trak")) {
      const children = boxes(entry), mdia = boxes(get(children,"mdia"));
      const handler = get(mdia,"hdlr");
      check(handler.end-handler.start >= 12);
      if (tag(handler,8) === "vide") { media = mdia; track = children; break; }
    }
    check(media, "This file has no video track.");
    const edits = track.find(b => b.type === "edts");
    if (edits) {
      const list = get(boxes(edits),"elst"), v1 = number(list,0) >>> 24;
      check(entries(list, v1 ? 20 : 12) === 1 && number(list, v1 ? 24 : 16) === 65536,
        "Export a flattened MP4 first. Multiple edits and speed changes are unsupported.");
    }
    const tk = get(track,"tkhd"), matrix = number(tk,0) >>> 24 ? 52 : 40;
    const a = number(tk,matrix,4,true), b = number(tk,matrix+4,4,true);
    const angle = Math.round(Math.atan2(b,a)/(Math.PI/2)) * Math.PI/2;
    const md = get(media,"mdhd"), scale = number(md, number(md,0) >>> 24 ? 20 : 12);
    check(scale > 0);
    const table = boxes(get(boxes(get(media,"minf")),"stbl"));
    const desc = boxes(get(table,"stsd"),8);
    check(desc.length === 1 && ["avc1","avc3"].includes(desc[0].type),
      "Choose H.264 (AVC) video in MP4. HEVC, AV1 and protected files are unsupported.");
    const avc = get(boxes(desc[0],78),"avcC");
    check(avc.end-avc.start >= 7 && avc.end-avc.start <= 65536);
    const description = new Uint8Array(bytes.slice(avc.start,avc.end));
    const codec = "avc1." + Array.from(description.slice(1,4), n=>n.toString(16).padStart(2,"0")).join("");
    const width = number(desc[0],24,2), height = number(desc[0],26,2);
    check(width && height && width*height <= 4096*2160 && Math.max(width,height)<=4096,
      "Use a video up to 4K resolution.");

    const sizes = get(table,"stsz"), constant = number(sizes,4), count = number(sizes,8);
    check(count > 0 && count <= MAX_FRAMES, "Choose a video with 1 to 15,000 frames.");
    const chunks = table.find(x => x.type === "co64") || get(table,"stco");
    const stride = chunks.type === "co64" ? 8 : 4, chunkCount = entries(chunks,stride,count);
    const sc = get(table,"stsc"), runs = entries(sc,12,count);
    check(runs && number(sc,8)===1);
    const samples = [];
    let run = 0;
    for (let i=1; i<=chunkCount; i++) {
      if (run+1<runs && i===number(sc,8+12*(run+1))) run++;
      const n = number(sc,12+12*run);
      check(number(sc,16+12*run)===1 && n && samples.length+n<=count);
      let offset = number(chunks,8+(i-1)*stride,stride);
      for (let k=0; k<n; k++) {
        const size = constant || number(sizes,12+samples.length*4);
        check(size > 0 && size <= 32000000 && offset+size<=bytes.byteLength);
        samples.push({offset, size, key:false});
        offset += size;
      }
    }
    check(samples.length===count && run+1===runs);
    const sync = table.find(x=>x.type==="stss");
    if (sync) {
      const n = entries(sync,4,count);
      for (let i=0;i<n;i++) {
        const key = number(sync,8+i*4);
        check(key && key<=count);
        samples[key-1].key = true;
      }
    } else samples.forEach(s=>s.key=true);
    check(samples[0].key);
    // stts is decode order. ctts restores display order for B-frames.
    let clock = 0;
    function timing(box, composition) {
      const n=entries(box,8,count), signed=composition && (number(box,0)>>>24)===1;
      let pos = 0;
      for (let i=0;i<n;i++) {
        const len = number(box,8+i*8), delta=number(box,12+i*8,4,signed);
        check(len>0 && pos+len<=count);
        for (let j=0;j<len;j++) {
          const s=samples[pos++];
          if (composition) s.pts+=delta;
          else { s.pts=clock; s.span=delta; clock+=delta; }
        }
      }
      check(pos===count);
    }
    timing(get(table,"stts"),false);
    const ctts=table.find(b=>b.type==="ctts");
    if (ctts) timing(ctts,true);
    const timeline = [...samples].sort((x,y)=>x.pts-y.pts);
    const first = timeline[0].pts;
    timeline.forEach((s,frame)=>{
      s.frame=frame;
      s.timestamp=Math.round((s.pts-first)*1e6/scale);
      check(!frame || timeline[frame-1].timestamp<s.timestamp, "The video has overlapping frame timestamps. Export it at a constant frame rate.");
    });
    const last=timeline[count-1], duration=(last.pts-first+last.span)/scale;
    check(duration>0 && duration<=180.05,"Choose a clip no longer than 180 seconds.");
    return {config:{codec,description,codedWidth:width,codedHeight:height}, samples,timeline,duration,angle,bytes};
  }

  const files = new WeakMap();
  async function open(file) {
    check(file?.size && file.size<=MAX_BYTES,"Choose an MP4 up to 240 MiB.");
    check(typeof VideoDecoder !== "undefined" && typeof EncodedVideoChunk !== "undefined",
      "Local frame analysis requires a current WebCodecs browser. Open Format Scout in Chrome on localhost.");
    if (!files.has(file)) files.set(file, file.arrayBuffer().then(demux));
    return files.get(file);
  }

  async function decode(movie, receive, signal, target) {
    const {config,samples,bytes,timeline} = movie;
    signal?.throwIfAborted();
    const support=await VideoDecoder.isConfigSupported(config);
    check(support.supported,"This browser cannot decode this H.264 profile. Try Chrome or export an 8-bit H.264 MP4.");
    let failure;
    const decoder=new VideoDecoder({
      output(frame) {
        try { if (!failure) receive(frame); }
        catch(e) { failure=e; }
        finally { frame.close(); }
      },
      error(e) { failure=e; }
    });
    try {
      decoder.configure(config);
      let start=0, end=samples.length;
      if (target!==undefined) {
        start=samples.indexOf(timeline[target]);
        end=start+1;
        while (start && !samples[start].key) start--;
      }
      let tick=performance.now();
      for (let i=start;i<end;i++) {
        signal?.throwIfAborted();
        if (failure) throw failure;
        const s=samples[i];
        decoder.decode(new EncodedVideoChunk({
          timestamp:s.timestamp, type:s.key ? "key" : "delta",
          data:new Uint8Array(bytes,s.offset,s.size)
        }));
        while (!failure && (decoder.decodeQueueSize>8 || performance.now()-tick>25)) {
          await new Promise(r=>setTimeout(r,5));
          signal?.throwIfAborted();
          tick=performance.now();
        }
      }
      if (failure) throw failure;
      await decoder.flush();
      if (failure) throw failure;
      signal?.throwIfAborted();
    } catch (e) {
      throw failure || e;
    } finally {
      if (decoder.state!=="closed") decoder.close();
    }
  }

  function painter(angle, edge, frequent=false) {
    const canvas=document.createElement("canvas");
    canvas.width=canvas.height=1;
    const ctx=canvas.getContext("2d",{alpha:false,willReadFrequently:frequent});
    return frame => {
      const scale=Math.min(1,edge/Math.max(frame.displayWidth,frame.displayHeight));
      const w=Math.max(1,Math.round(frame.displayWidth*scale)), h=Math.max(1,Math.round(frame.displayHeight*scale));
      const swap=Math.abs(Math.sin(angle))>0.5;
      if (canvas.width!==(swap?h:w) || canvas.height!==(swap?w:h)) {
        canvas.width=swap?h:w;
        canvas.height=swap?w:h;
        ctx.translate(canvas.width/2,canvas.height/2);
        ctx.rotate(angle);
      }
      ctx.drawImage(frame,-w/2,-h/2,w,h);
      return frequent ? ctx.getImageData(0,0,canvas.width,canvas.height).data : canvas.toDataURL("image/jpeg",0.8);
    };
  }
  function difference(a,b) {
    if (!a) return 0;
    if (a.length!==b.length) return 1;
    let sum=0;
    for (let i=0;i<a.length;i+=4) {
      sum+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
    }
    return sum/(a.length/4*3*255);
  }
  // Suppress sustained motion. A flash or a camera jump may still appear here.
  function candidate(score, history) {
    const sorted=[...history].sort((a,b)=>a-b);
    const background=sorted[Math.floor(sorted.length/2)] || 0;
    return score>=Math.max(0.105,background*2.5+0.035);
  }
  async function analyzeLocalFrames(file,onProgress=()=>{},signal) {
    onProgress(0);
    const movie=await open(file), frames=movie.timeline.length;
    const raster=painter(movie.angle,80,true), thumbnail=painter(movie.angle,280);
    const anchors=new Map(), changes=[], history=[];
    // Keep the first and final frames, denser coverage of the hook and a
    // regular reference grid even when there are no apparent hard cuts.
    const targets=new Set();
    for (let k=0;k<40;k++) targets.add(Math.round((frames-1)*k/39));
    for (const t of [0.15,0.3,0.5,0.75,1,1.5,2,3]) {
      const i=movie.timeline.findIndex(s=>s.timestamp>=t*1e6);
      if (i>=0) targets.add(i);
    }
    let frame=0, previous, next=0;
    await decode(movie,video=>{
      check(movie.timeline[frame]?.timestamp===video.timestamp,
        "The decoder returned incomplete or reordered frames. Export a standard H.264 MP4.");
      const t=video.timestamp/1e6, pixels=raster(video), score=difference(previous,pixels);
      previous=pixels;
      if (targets.has(frame)) anchors.set(frame,{t,frame,thumb:thumbnail(video)});
      if (candidate(score,history)) {
        const prior=changes.at(-1);
        if (!prior || t-prior.t>=0.16 || score>prior.score) {
          if (prior && t-prior.t<0.16) changes.pop();
          changes.push({t,frame,score,thumb:anchors.get(frame)?.thumb || thumbnail(video)});
          // Limit retained JPEGs even for rapid flashes.
          if (changes.length>70) changes.splice(changes.reduce((m,c,i)=>c.score<changes[m].score?i:m,0),1);
        }
      }
      history.push(score);
      if (history.length>12) history.shift();
      frame++;
      if (frame/frames>=next && frame<frames) { onProgress(frame/frames); next=frame/frames+0.01; }
    },signal);
    check(frame===frames,"Some frames were missing. Export a standard H.264 MP4 and try again.");
    for (const c of [...changes].sort((a,b)=>b.score-a.score)) {
      if (anchors.size>=70) break;
      anchors.set(c.frame,{t:c.t,frame:c.frame,thumb:c.thumb});
    }
    onProgress(1);
    return {method:"local",duration:movie.duration,frames,
      samples:[...anchors.values()].sort((a,b)=>a.frame-b.frame),
      changes:changes.map(({t,frame,score})=>({t,frame,score}))};
  }
  async function inspectLocalFrame(file,frame,signal) {
    const movie=await open(file);
    check(Number.isInteger(frame) && frame>=0 && frame<movie.timeline.length,"Choose a valid frame number.");
    const paint=painter(movie.angle,960);
    let result;
    await decode(movie,video=>{
      if (video.timestamp===movie.timeline[frame].timestamp)
        result={t:video.timestamp/1e6,frame,thumb:paint(video)};
    },signal,frame);
    check(result,"That frame could not be decoded from its nearest keyframe.");
    return result;
  }

  if (typeof module!=="undefined" && module.exports)
    module.exports={demux,difference,candidate,analyzeLocalFrames,inspectLocalFrame};
  else Object.assign(globalThis,{analyzeLocalFrames,inspectLocalFrame});
})();
