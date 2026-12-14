const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");

const stored = new Map();
const context=vm.createContext({
  window:{}, crypto:globalThis.crypto, Blob,
  localStorage:{getItem:key=>stored.get(key),setItem:(key,value)=>stored.set(key,value)},
  document:{createElement:()=>({getContext:()=>({measureText:s=>({width:6*s.length})})})}
});
for(const name of ["rules","demo"]) vm.runInContext(fs.readFileSync("docs/"+name+".js","utf8"),context);
const demo=context.window.briefReadyDemo;
const request="Build an event booking portal for students. Include online payments. Do not include online payments. The project budget is $6,000. The budget is $9,000. Launch by March 10. Launch by April 15.";
const input={request,answers:{scope:"Include online payments.",timeline:"Launch by April 15.",budget:"USD 9,000"}};
test("event demo detects conflicts, refines and keeps missing criteria",()=>{
  const result=demo.analyze({request});
  assert.equal(result.score,60);
  assert.equal(result.rows.filter(row=>row.conflict).length,3);
  assert.ok(result.rows.every(r=>r.evidence.every(ev=>request.includes(ev.quote))));
  const after=demo.analyze(input);
  assert.equal(after.score,86);
  assert.equal(after.questions.length,1);
  assert.equal(after.questions[0].key,"acceptance");
});
test("the two other sample scores match the reference engine",()=>{
  assert.equal(demo.analyze({request:"We need a website for our pottery studio. Our target users are students and local artists. Visitors must be able to book classes online. Include a modern gallery and a simple checkout. We want to launch soon. Our budget is $8,000."}).score,66);
  assert.equal(demo.analyze({request:"Build an inventory dashboard. The target audience is warehouse managers. Users must be able to search products by SKU. Include CSV export. Delivery is due in 6 weeks. The budget is USD 12,000. Acceptance requires all 20 stock reconciliation tests to pass."}).score,100);
});
test("browser history requires consent and supports deletion",async()=>{
  const save=consent=>demo.api("history",{method:"POST",body:JSON.stringify({title:"Demo",input,consent})});
  await assert.rejects(save(false));
  const {id}=await save(true);
  assert.equal((await demo.api("history/"+id,{})).score,86);
  await demo.api("history/"+id,{method:"DELETE"});
  assert.equal((await demo.api("history",{})).projects.length,0);
});
test("PDF contains a cross-reference table and plain-text draft",async()=>{
  const pdf=await demo.api("pdf",{body:JSON.stringify({text:demo.analyze(input).brief,edited:false})});
  const content=await pdf.text();
  assert.ok(content.startsWith("%PDF-"));
  assert.ok(content.includes(Buffer.from("USD 9,000").toString("hex")));
  assert.equal(content.slice(Number(content.match(/startxref\s+(\d+)/)[1]),-1).slice(0,4),"xref");
});
