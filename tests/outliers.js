const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");
const source = fs.readFileSync(require.resolve("../web/app.js"), "utf8");
const compute = vm.runInNewContext(source.slice(source.indexOf("function findOutliers"), source.indexOf("let outlierSource")) + "; findOutliers");
const find = (sample, cap) => compute(sample, cap, new Date(2026,11,24,12));
const {scorceryPicks, isScorcery} = vm.runInNewContext(source.slice(source.indexOf("function isScorcery"), source.indexOf("let outlierSource")) + ";({scorceryPicks,isScorcery})");
test("Scorcery picks favor repeatable formats over unrelated viral posts",()=>{
  assert.ok(isScorcery({url:"https://scorcery.io/"}));
  assert.ok(!isScorcery({url:"https://scorcery.io.example.org/"}));
  const post = {platform:"Instagram",creator:"@wizard",account:"demo",outliers:2,lift:7,views:120000};
  const picks = scorceryPicks([
    {...post,title:"Caption not inspected",query:"spellcasting",lift:500},
    {...post,title:"Fast driving game",lift:200},
    {...post,title:"Can you solve this daily puzzle?",account:"other",outliers:1,lift:100},
    {...post,title:"Can you solve a daily puzzle?",account:"repeat"},
    {...post,title:"We made a wizard game"},
    {...post,title:"Draw a spell"},
  ]);
  assert.deepEqual(Array.from(picks,r=>r.account),["demo","repeat"]);
  assert.equal(picks[0].angle,"Creative constraint");
  assert.ok(picks.every(r=>r.hook && r.shoot));
});
test("Scorcery picks exclude expired examples before selecting a format",()=>{
  const sample=rows([1,2,3,4,5,6,7,100000]);
  sample[7].title="We made a wizard game";
  assert.equal(scorceryPicks(find(sample,25000)).length,1);
  sample[7].published="2026-12-10";
  assert.equal(scorceryPicks(find(sample,25000)).length,0);
});
function rows(views, platform="Instagram") {
  return views.map((v,i)=>({account:"demo",platform,views:v,followers:25000,published:"2026-12-24",url:"post-"+i}));
}
test("100K inclusive, minimum sample, leave-one-out median and control",()=>{
  const sample=rows([1,2,3,20000,85000,91000,94000,100000]);
  const [hit]=find(sample,25000);
  assert.equal(hit.baseline,20000);
  assert.equal(hit.typical_url,"post-3");
  assert.equal(hit.lift,5);
  assert.equal(find(sample.slice(1),25000).length,0);
  assert.equal(find(sample,24999).length,0);
  assert.equal(find(rows([1,2,3,4,5,6,7,99999]),25000).length,0);
});
test("publication window includes today and 13 prior days, using older posts as controls only",()=>{
  const sample=rows([1,2,3,4,5,6,7,100000,200000]);
  sample.forEach(r=>{r.published="2026-12-10";r.observed="2026-12-24";});
  sample[7].published="2026-12-11";
  const [hit]=find(sample,25000);
  assert.equal(hit.baseline,4.5);
  assert.equal(hit.outliers,1);
  for (const date of ["2026-12-10","2026-12-25","",undefined,"2026-12-2","2026-12-24T00:00:00Z"]) {
    sample[7].published=date;
    assert.equal(find(sample,25000).length,0);
  }
});
test("window rolls through month and year boundaries in local time",()=>{
  const sample=rows([1,2,3,4,5,6,7,100000]);
  assert.equal(compute(sample,25000,new Date(2027,0,6,23,59)).length,1);
  assert.equal(compute(sample,25000,new Date(2027,0,7,0,0)).length,0);
  sample[7].published="2026-02-29";
  assert.equal(compute(sample,25000,new Date(2026,2,4)).length,0);
});
test("accounts stay separate and repeats use only qualifying hits",()=>{
  const sample=rows([1,2,3,30000,50000,90000,110000,120000,210000]);
  const hits=find([...sample,...rows([1,2,3,4,5,6,900000],"TikTok")],25000);
  assert.equal(hits.length,2);
  assert.equal(hits[0].baseline,40000);
  assert.equal(hits[1].lift,3);
  assert.equal(hits[0].outliers,2);
  assert.equal(find(rows([0,0,0,0,0,0,0,900000]),25000).length,0);
});
