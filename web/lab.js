(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const el = (name, text) => {
    const node=document.createElement(name);
    if (text != null) node.textContent=text;
    return node;
  };
  const format = n => new Intl.NumberFormat("en-US").format(n);
  const time = t => Number(t).toFixed(2)+"s";
  const params=new URLSearchParams(location.search);
  const job=params.get("job") || "";
  const ids=[...new Set((params.get("ids") || "").split(",").filter(s=>/^[\w-]{1,64}$/.test(s)))].slice(0,5);
  const valid=ids.length>0 && /^[\w-]{1,64}$/.test(job);
  let selected=ids.includes(params.get("selected")) ? params.get("selected") : ids[0];
  let items=[], request=0, timer, activeFile, localTask, seekTask, data, sampleIndex, frameIndex, strip, busy=false;
  const remoteCache=new Map();
  const states={ready:"Ready",analyzing:"Analyzing",queued:"Queued",unavailable:"Unavailable"};
  const active=()=>items.find(item=>item.id===selected);
  const preview=()=>data.method==="storyboard";
  const stamp=t=>(preview()?"≈ ":"")+time(t);
  const local=()=>data?.method==="local";
  const text=(id,s)=>{ $(id).textContent=s || ""; };
  if (valid) $("back").href+="#"+job+"/picks/outliers";

  async function api(path, options={}) {
    const response=await fetch(path,{cache:"no-store",signal:AbortSignal.timeout(30000),...options});
    const result=await response.json().catch(()=>null);
    if (!response.ok || !result) throw new Error(result?.error || "Frame Lab could not reach the analyzer.");
    return result;
  }
  function waiting(title,info="",retry=false) {
    data=null;
    $("workspace").hidden=true;
    $("export").disabled=true;
    $("waiting").hidden=false;
    text("stateTitle",title);
    text("stateInfo",info);
    $("retry").hidden=!retry;
  }
  function reveal(container,child) {
    if (!child) return;
    const delta=child.getBoundingClientRect().left-container.getBoundingClientRect().left;
    if (delta<0 || delta+child.offsetWidth>container.clientWidth) {
      container.scrollLeft+=delta-(container.clientWidth-child.offsetWidth)/2;
    }
  }
  function tabs() {
    const nav=$("clips");
    if (nav.children.length!==items.length) nav.replaceChildren(...items.map(item=>{
      const b=el("button");
      b.append(el("strong"),el("span"));
      b.onclick=()=>select(item.id);
      return b;
    }));
    items.forEach((item,i)=>{
      const b=nav.children[i];
      b.firstChild.textContent=item.creator || item.id;
      b.lastChild.className=item.status;
      b.lastChild.textContent=item.platform+" · "+(states[item.status] || "Checking");
      b.title=item.title || item.creator;
      b.setAttribute("aria-pressed",String(!activeFile && item.id===selected));
    });
    reveal(nav,nav.querySelector('[aria-pressed="true"]'));
  }
  function select(id) {
    localTask?.abort();
    seekTask?.abort();
    activeFile=null;
    $("local").hidden=true;
    selected=id;
    if (valid) {
      const url=new URL(location.href);
      url.searchParams.set("selected",id);
      history.replaceState(null,"",url);
    }
    tabs();
    load();
  }
  async function poll() {
    clearTimeout(timer);
    if (!valid) {
      waiting("Choose a reference or an MP4","Open Frame Lab from the Scorcery picks dashboard, or inspect a file from this device.");
      return;
    }
    if (busy) return;
    busy=true;
    try {
      const old=active();
      const result=await api("/api/analyze",{
        method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({job,ids})
      });
      if (!Array.isArray(result.items) || !result.items.length) throw new Error("The scan returned no videos.");
      items=result.items;
      if (!active()) selected=items[0].id;
      $("notice").hidden=true;
      tabs();
      if (!activeFile && (!old || old.id!==selected || old.status!==active().status ||
          (active().status!=="ready" && old.message!==active().message))) load();
      if (items.some(r=>["queued","analyzing"].includes(r.status))) timer=setTimeout(poll,5000);
    } catch (e) {
      text("notice",e.message+" Local MP4 inspection is still available.");
      $("notice").hidden=false;
      if (!activeFile && !data) waiting("Could not check the scan","Retry or select a local MP4.",true);
    } finally { busy=false; }
  }
  async function load() {
    const seq=++request, item=active();
    if (!item) return waiting("Choose a reference or an MP4","Local inspection runs in the browser.",valid);
    if (item.status!=="ready") {
      const unavailable=item.status==="unavailable";
      waiting(unavailable ? "Reference unavailable" : (states[item.status] || "Checking")+" · "+item.creator,
        [item.message,unavailable?"":"The other videos are checked automatically."].filter(Boolean).join(" "));
      return;
    }
    waiting("Loading samples…");
    try {
      if (!remoteCache.has(item.id)) {
        const result=await api("/api/result/"+encodeURIComponent(item.id));
        if (!result?.samples?.length) throw new Error("This source has no displayable samples.");
        remoteCache.set(item.id,result);
      }
      if (seq===request) render(remoteCache.get(item.id),item);
    } catch(e) {
      if (seq===request) waiting("Could not open samples",e.message,true);
    }
  }
  $("retry").onclick=()=>{ if (active()?.status==="ready") load(); else poll(); };
  $("choose").onclick=()=>$("file").click();
  $("reset").onclick=()=>select(selected);
  // Local files have no associated editorial notes. Use only their own
  // measured RGB changes, keeping the interpretation explicitly conditional.
  function localPacing(result) {
    const gap=Math.max(.45,result.duration*.09), peaks=[];
    for (const change of [...result.changes].sort((a,b)=>b.score-a.score)) {
      if (change.t>gap && change.t<result.duration-gap && peaks.every(p=>Math.abs(p.t-change.t)>gap))
        peaks.push(change);
      if (peaks.length===5) break;
    }
    peaks.sort((a,b)=>a.t-b.t);
    const beats=[{t:0,frame:0,observed:"First decoded frame.",
      shoot:peaks.length ? "Show the problem and ask for a spell." : "Hold one crop while you type the spell and reveal the actual score."}];
    peaks.forEach((p,i)=>beats.push({
      t:p.t,frame:p.frame,
      observed:"Average RGB change of "+(p.score*100).toFixed(1)+"% from the previous frame. Check for a cut, movement or flash.",
      shoot:i===peaks.length-1 ? "Hold on the result and invite a higher score." : "Reveal a word or tighten the crop on the spell."
    }));
    return {
      title:"Suggested pacing from this file",
      summary:"These suggestions use visual change measurements. The analysis does not identify the subject, dialogue or exact cuts.",
      beats,hook:"What would you cast here?",
      plan:beats.map((b,i)=>({time:b.t.toFixed(2)+"–"+time(beats[i+1]?.t ?? result.duration),shot:b.shoot})),
      test:"Compare game starts per 1,000 views with a continuous take of the same scene."
    };
  }
  $("file").onchange=async event=>{
    const file=event.target.files[0];
    event.target.value="";
    if (!file) return;
    const seq=++request;
    localTask?.abort();
    seekTask?.abort();
    localTask=new AbortController();
    activeFile=file;
    tabs();
    $("local").hidden=false;
    text("filename",file.name);
    $("progress").hidden=false;
    text("reset","Cancel");
    waiting("Inspecting the video track…","Looking for visual changes across decoded frames.");
    try {
      const result=await globalThis.analyzeLocalFrames(file,p=>{
        if (seq!==request) return;
        $("progress").value=p;
        text("progressText",Math.floor(100*p)+"% analyzed");
      },localTask.signal);
      if (seq===request) {
        render({...result,review:localPacing(result)},null);
        text("progressText","Local inspection complete. Reference notes are hidden.");
      }
    } catch(e) {
      if (seq===request) {
        text("progressText","Inspection stopped.");
        waiting("Could not inspect this file",e.message);
      }
    } finally {
      if (seq===request) {
        $("progress").hidden=true;
        text("reset",valid?"Back to references":"Close file");
      }
    }
  };

  function render(result,item) {
    data=result;
    $("workspace").hidden=false;
    $("waiting").hidden=true;
    $("export").disabled=false;
    $("original").hidden=!item || !/^https:\/\//i.test(item.url);
    if (item) $("original").href=item.url;
    text("source",item ? item.creator+" · "+item.platform : "Local file");
    text("reach",item ? format(item.views)+" views" : "On this device");
    text("method",preview()?"YouTube storyboard":local()?"Local MP4":"Instagram Reel");
    text("title",data.review?.title || item?.title || activeFile?.name);
    text("summary",data.review?.summary || "Automated visual measurements only. A scene description has not been added.");
    const metrics=[
      ["Duration",time(data.duration)],
      [preview()?"Preview images":"Frames analyzed",format(data.frames)],
      [preview()?"Preview interval":"Change candidates",preview()?time(data.interval || data.duration/data.frames):format(data.changes?.length || 0)]
    ];
    $("metrics").replaceChildren(...metrics.map(([label,value])=>{
      const group=el("div"); group.append(el("dt",label),el("dd",value)); return group;
    }));
    text("basis",preview()
      ?"Public scrub previews have approximate timestamps. Motion and cuts between images may be missing. Use a local MP4 to check individual frames."
      :local()?"Every frame was decoded locally. Use the frame controls to step through the clip."
      :"The analysis measured each decoded frame. The viewer shows selected stills. Use a local MP4 to inspect individual frames.");
    strip=[...data.samples];
    for (const detail of data.detail || []) {
      const index=strip.findIndex(s=>Math.abs(s.t-detail.t)<.001);
      if (index<0) strip.push(detail);
      else strip[index]={...strip[index],...detail};
    }
    strip.sort((a,b)=>a.t-b.t);
    $("scrub").max=strip.length-1;
    $("strip").replaceChildren(...strip.map((s,i)=>{
      const button=el("button"),img=el("img");
      img.alt="";
      img.loading="lazy";
      img.src=s.thumb;
      button.setAttribute("aria-label","Sample "+(i+1)+" at "+stamp(s.t));
      button.append(img,stamp(s.t));
      button.onclick=()=>show(i);
      return button;
    }));
    $("stepper").hidden=!local();
    $("frame").max=data.frames;
    text("frameCount","of "+format(data.frames));
    $("prev").setAttribute("aria-label","Previous sample");
    $("next").setAttribute("aria-label","Next sample");
    renderNotes(data.review);
    renderChanges();
    show(0);
  }
  function renderNotes(review) {
    $("review").hidden=!review?.beats?.length;
    $("plan").hidden=!review?.plan?.length;
    $("fallback").hidden=true;
    text("copy","Copy plan");
    text("beatHint","Select a timestamp to see "+(local()?"that frame":"the nearest sample")+". The second line suggests what to film.");
    $("beats").replaceChildren(...(review?.beats || []).map(beat=>{
      const button=el("button"), block=el("span"), idea=el("em");
      idea.append(el("strong","Scorcery"),beat.shoot);
      block.append(el("b",beat.observed),idea);
      button.append(el("time",stamp(beat.t)),block);
      button.onclick=()=>jump(beat.t,beat.frame);
      return button;
    }));
    text("hook",review?.hook?"“"+review.hook+"”":"");
    $("hook").hidden=!review?.hook;
    $("shots").replaceChildren(...(review?.plan || []).map(step=>{
      const li=el("li");li.append(el("time",step.time),el("span",step.shot));return li;
    }));
    text("test",review?.test);
  }
  function closest(t) {
    return strip.reduce((best,s,i)=>Math.abs(s.t-t)<Math.abs(strip[best].t-t)?i:best,0);
  }
  function jump(t,frame) {
    if (local() && frame!=null) inspect(frame);
    else show(closest(t));
    const rect=$("still").getBoundingClientRect();
    if (rect.bottom<80 || rect.top>innerHeight-80) $("still").scrollIntoView({block:"center"});
  }
  function show(i,exact) {
    if (!data || !strip[i]) return;
    if (!exact) seekTask?.abort();
    sampleIndex=i;
    const s=exact || strip[i];
    frameIndex=s.frame;
    $("still").src=s.thumb;
    $("still").alt="Reference at "+stamp(s.t);
    text("stamp",stamp(s.t)+(s.frame!=null && !preview()?" · Frame "+format(s.frame+1):""));
    text("position",exact ? "Individual frame" : "Sample "+(i+1)+" of "+strip.length);
    $("scrub").value=i;
    $("scrub").setAttribute("aria-valuetext",stamp(strip[i].t));
    $("prev").disabled=i===0;
    $("next").disabled=i===strip.length-1;
    for (const [k,button] of Array.from($("strip").children).entries())
      button.setAttribute("aria-pressed",String(k===i && s.t===strip[k].t));
    reveal($("strip"),$("strip").children[i]);
    const beats=data.review?.beats || [];
    let beat=-1;
    beats.forEach((b,k)=>{if (b.t<=s.t || (!local() && closest(b.t)===i)) beat=k;});
    Array.from($("beats").children).forEach((b,k)=>b.setAttribute("aria-pressed",String(k===beat)));
    Array.from($("changes").children).forEach((b,k)=>{
      const c=data.changes[k];
      b.setAttribute("aria-pressed",String(local()?c.frame===s.frame:closest(c.t)===i));
    });
    if (local()) {
      $("frame").value=frameIndex+1;
      $("minus").disabled=frameIndex===0;
      $("plus").disabled=frameIndex===data.frames-1;
    }
    text("inspection","");
    draw(s.t);
  }
  $("prev").onclick=()=>show(sampleIndex-1);
  $("next").onclick=()=>show(sampleIndex+1);
  $("scrub").oninput=e=>show(Number(e.target.value));
  async function inspect(frame) {
    if (!local()) return;
    if (!Number.isInteger(frame) || frame<0 || frame>=data.frames) {
      $("frame").value=frameIndex+1;
      text("inspection","Choose a frame between 1 and "+format(data.frames)+".");
      return;
    }
    seekTask?.abort();
    seekTask=new AbortController();
    const signal=seekTask.signal;
    text("inspection","Decoding frame "+format(frame+1)+"…");
    try {
      const exact=await globalThis.inspectLocalFrame(activeFile,frame,signal);
      if (!signal.aborted) show(closest(exact.t),exact);
    } catch(e) {
      if (!signal.aborted) text("inspection",e.message);
    }
  }
  $("minus").onclick=()=>inspect(frameIndex-1);
  $("plus").onclick=()=>inspect(frameIndex+1);
  $("frame").onchange=e=>inspect(Number(e.target.value)-1);
  $("frame").onkeydown=e=>{if (e.key==="Enter") e.target.blur();};

  function renderChanges() {
    const values=data.changes || [];
    $("motion").hidden=preview();
    $("chart").hidden=!data.series?.length;
    text("motionHint",(data.series?.length ? "The graph shows brightness differences between consecutive frames. Select a point to see the nearest sample. " : "") +
      (values.length ? "These peaks may be cuts, flashes or quick movement." : "No large changes were flagged. Gradual transitions may still be present."));
    $("changes").replaceChildren(...values.map(c=>{
      const b=el("button",time(c.t));
      b.title="Frame "+(c.frame+1)+" · "+(c.score*100).toFixed(1)+"% difference";
      b.onclick=()=>jump(c.t,c.frame);
      return b;
    }));
  }
  function draw(t) {
    if (!data.series?.length) return;
    const chart=$("chart"),ctx=chart.getContext("2d"),w=chart.width,h=chart.height;
    const x=s=>Math.min(w-1,Math.round(s/data.duration*w));
    const peak=Math.max(.01,...data.series.map(p=>p[1]));
    ctx.clearRect(0,0,w,h);
    ctx.fillStyle="#85b598";
    for (const [at,score] of data.series) {
      const height=Math.max(1,score/peak*(h-8));
      ctx.fillRect(x(at),h-height,Math.max(1,w/data.series.length),height);
    }
    ctx.fillStyle="#36744a";
    for (const c of data.changes || []) ctx.fillRect(x(c.t),h-8,3,8);
    ctx.fillStyle="#7648ba";
    ctx.fillRect(x(t)-1,0,4,h);
  }
  function chartFrame(e) {
    const rect=$("chart").getBoundingClientRect();
    const t=(e.clientX-rect.left)*data.duration/rect.width;
    return data.series.reduce((k,v,i)=>Math.abs(v[0]-t)<Math.abs(data.series[k][0]-t)?i:k,0);
  }
  $("chart").onmousemove=e=>{
    const i=chartFrame(e),[t,score]=data.series[i];
    $("chart").title=time(t)+" · Frame "+(i+1)+" · "+(100*score).toFixed(1)+"% difference";
  };
  $("chart").onclick=e=>jump(data.series[chartFrame(e)][0]);
  $("copy").onclick=async()=>{
    const r=data.review;
    const plan=["Scorcery · "+r.title,r.hook,...r.plan.map(s=>s.time+"   "+s.shot),r.test,local()?null:active()?.url].filter(Boolean).join("\n");
    try {
      await navigator.clipboard.writeText(plan);
      text("copy","Copied");
    } catch {
      $("fallback").hidden=false;
      $("fallback").value=plan;
      $("fallback").select();
      text("copy","Select and copy");
    }
  };
  $("export").onclick=()=>{
    if (!data) return;
    const report={source:local()?{file:activeFile.name}:active(),...data,
      notes:"Time values are seconds. Frame indices start at zero. Storyboard timestamps are approximate. Change scores measure visual differences. Audio was excluded."};
    const json=JSON.stringify(report,(key,value)=>key==="thumb"?undefined:value,2);
    const a=el("a");
    a.href=URL.createObjectURL(new Blob([json],{type:"application/json"}));
    a.download="frame-lab-"+(local()?"local":selected)+".json";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),5000);
  };
  poll();
})();
