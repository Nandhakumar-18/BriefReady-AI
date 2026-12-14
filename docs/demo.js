"use strict";

// Static-site adapter. The Flask edition remains the reference implementation.
// build_demo.py shares the topic definitions, weights and English regular expressions.
window.briefReadyDemo = (() => {
  const matches = (pattern, text) => new RegExp(demoPatterns[pattern], "i").test(text);
  const parts = (pattern, text) => text.match(new RegExp(demoPatterns[pattern], "ig")) || [];

  function conflict(key, evidence) {
    if (key === "budget" || key === "timeline") {
      const values = evidence.flatMap(({quote}) => matches("RANGE",quote) ? [] :
        parts(key === "budget" ? "AMOUNT" : "DEADLINE",quote).map(v => v.replace(/[\s,]/g,"").toLowerCase()));
      if (new Set(values).size > 1) return key === "budget"
        ? "Different amounts appear in the budget. Which limit applies?"
        : "Different delivery targets appear. Which deadline applies?";
    }
    if (key === "scope") {
      const pos = new Set(), neg = new Set();
      for (const {quote} of evidence) {
        for (const clause of quote.split(/[,;.\n]|\b(?:but|however|and)\b/i)) {
          for (const word of parts("FEATURE",clause)) {
            const feature = word.toLowerCase().replace(/[ -]/g,"").replace(/s$/,"");
            (matches("NEGATIVE",clause) ? neg : pos).add(feature);
            if (pos.has(feature) && neg.has(feature)) return "The same feature appears included and excluded. Which scope is correct?";
          }
        }
      }
    }
    return null;
  }

  function finding(key, quote, source) {
    const issues = parts("VAGUE",quote);
    if (key === "budget" && !matches("MONEY",quote)) issues.push("No amount with currency or explicit limit");
    if (key === "timeline" && !matches("DATE",quote)) issues.push("No specific time frame");
    if (key === "scope" && matches("EXCLUSION",quote)) issues.push("Check exclusions before adding deliverables");
    if (key === "acceptance" && !/\d|(?:sign[- ]?off|approve|pass|verify|review|accept)\b/i.test(quote)) issues.push("No explicit approval or test");
    if (matches("UNANSWERED",quote) || /\?/.test(quote) || !/[\p{L}\p{N}]/u.test(quote) ||
        /^(?:target )?(?:audience|users?|features?|scope|objective|deliverables?|project|website|app)[:. ]*$/i.test(quote))
      issues.push("Needs a definite answer");
    const suggested = /\b(optional|nice to have|could|if possible)\b/i.test(quote) ? "Low" :
      /\b(must|required|essential|mandatory|critical|deadline)\b/i.test(quote) ? "High" : "Medium";
    return {quote,source,issues,suggested,id:JSON.stringify([key,source,quote])};
  }

  function analyze({request, answers={}}) {
    const segments = request.split(/(?<=[.!?;])\s+|[\r\n]+/).map(v=>v.trim()).filter(Boolean);
    const sentences = segments.filter(s=>!matches("INSTRUCTION",s));
    const rows=[],questions=[],warnings=[],deliverables=[],lines=["PROJECT BRIEF",""];
    if (segments.length !== sentences.length) warnings.push("Excluded possible instructions directed at the analyzer.");
    const grouped = Object.fromEntries(Object.keys(demoTopics).map(key=>[key,new Set()]));
    let count=0;
    const vague=new Set();
    for (const sentence of sentences) {
      let matched=false;
      for (const [key,topic] of Object.entries(demoTopics)) {
        if (!new RegExp(topic.pattern,"i").test(sentence)) continue;
        if (key==="timeline" && !matches("DATE",sentence) && !/\b(deadline|timeline|launch|delivery|asap|soon|urgent\w*)\b/i.test(sentence)) continue;
        matched=true;
        if (count++ < 60) grouped[key].add(sentence);
      }
      if (!matched) parts("VAGUE",sentence).forEach(v=>vague.add(v));
    }
    if (count>=60) warnings.push("Reached the 60-finding limit. Consider analyzing a shorter request.");
    if (vague.size) warnings.push("Vague wording outside classified topics · "+[...vague].slice(0,12).join(", "));
    for (const [key,topic] of Object.entries(demoTopics)) {
      const {name,weight}=topic;
      let evidence=[...grouped[key]].map(q=>finding(key,q,"Request"));
      if (answers[key]) {
        if (matches("INSTRUCTION",answers[key])) warnings.push("Ignored a possible analyzer instruction in "+name+".");
        else evidence=[finding(key,answers[key],"Client answer")];
      }
      const issues=[...new Set(evidence.flatMap(ev=>ev.issues))];
      const problem=conflict(key,evidence);
      if (problem) issues.push(problem);
      else if (["timeline","budget"].includes(key) && evidence.length>1) issues.push("Reconcile multiple statements");
      const status=!evidence.length ? "Missing" : issues.length ? "Unclear" : "Confirmed";
      const points=!evidence.length ? 0 : issues.length ? weight/2 : weight;
      rows.push({key,name,weight,evidence,issues,conflict:problem,status,points});
      if (status!=="Confirmed") questions.push({key,name,issues,priority:problem?"High":topic.priority,
        question:problem||topic.question, rank:problem?0:topic.priority==="High"?1:2});
      lines.push(name+"  ["+status+"]");
      for (const ev of evidence) {
        lines.push("- "+ev.quote+" ("+ev.source+")");
        if (key==="scope" && !matches("EXCLUSION",ev.quote))
          deliverables.push({text:ev.quote,unclear:!!(ev.issues.length||problem)});
      }
      if (!evidence.length) lines.push("Not provided.");
      lines.push("");
    }
    questions.sort((a,b)=>a.rank-b.rank);
    if (questions.length) lines.push("OPEN QUESTIONS",...questions.map(q=>"- ["+q.priority+"] "+q.question));
    return {mode:"local",rows,questions,deliverables,warnings,brief:lines.join("\n").trim(),
      score:rows.reduce((n,row)=>n+row.points,0)};
  }

  async function api(path,options) {
    if (path==="upload") {
      const file=options.body.get("file");
      if (!/\.txt$/i.test(file.name)) throw Error("Select a UTF-8 TXT file. The Flask version also imports PDF and DOCX.");
      const text=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer()).trim();
      if (/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(text)||text.length<3||text.length>8000)
        throw Error("Choose a plain-text request with 3–8,000 characters.");
      return {text};
    }
    if (path==="pdf") return createPdf(JSON.parse(options.body));
    const storage="briefready:examples:v1";
    const projects=JSON.parse(localStorage.getItem(storage)||"[]");
    if (options.method==="POST") {
      const item=JSON.parse(options.body);
      if (!item.consent || !item.title) throw Error("Enter a project name and confirm consent.");
      item.analysis=analyze(item.input);
      item.saved=new Date().toISOString().slice(0,19);
      item.id=crypto.randomUUID();
      item.score=item.analysis.score;
      localStorage.setItem(storage,JSON.stringify([item,...projects]));
      return {id:item.id};
    }
    if (path==="history") return {projects};
    const index=projects.findIndex(p=>p.id===path.slice(8));
    if (index<0) throw Error("This example is no longer available.");
    if (options.method!=="DELETE") return projects[index];
    projects.splice(index,1);
    localStorage.setItem(storage,JSON.stringify(projects));
  }

  // Tiny dependency-free PDF writer. Dynamic strings are hex encoded as data.
  function createPdf({text,edited}) {
    const plain=text.trim().replace(/[‘’]/g,"'").replace(/[“”]/g,'"').replace(/[–—]/g,"-").replace(/₹/g,"INR ").replace(/€/g,"EUR ").replace(/\t/g,"    ");
    if(!plain||/[^\n\r\x20-\x7e\xa0-\xff]/.test(plain)) throw Error("Use TXT to preserve all characters or edit the draft for PDF.");
    const hex=s=>Array.from(s,c=>c.charCodeAt(0).toString(16).padStart(2,"0")).join("");
    const draw=(s,x,y,f=1,size=11,color="0.10 0.19 0.30") =>
      "BT "+color+" rg /F"+f+" "+size+" Tf "+x+" "+y+" Td <"+hex(s)+"> Tj ET\n";
    const canvas=document.createElement("canvas").getContext("2d");
    canvas.font="11px Arial";
    const pages=[];
    let y;
    function next() {
      y=721;
      pages.push("0.06 0.14 0.25 rg 0 755 595 87 re f\n0.04 0.70 0.61 rg 0 752 595 3 re f\n"+
        draw("BriefReady AI",42,811,2,12,"0.36 0.94 0.82")+draw("Project brief",42,775,2,24,"1 1 1")+
        draw(edited?"Edited draft | Local rules":"For review | Local rules",402,779,1,10,"1 1 1")+
        draw("BriefReady AI   /   "+(pages.length+1),42,30,1,9));
    }
    next();
    for(const [index,raw] of plain.split(/\r?\n/).entries()) {
      if(!index&&raw==="PROJECT BRIEF") continue;
      const heading=/^.{1,42}  \[(Confirmed|Missing|Unclear)\]$|^(OPEN QUESTIONS|APPROVED PRIORITIES)$/.test(raw);
      if(y<(heading?105:64)) next();
      if(!raw.trim()) {y-=10;continue;}
      if (heading) {pages[pages.length-1]+=draw(raw,42,y,2,12,"0 0.42 0.40");y-=22;continue;}
      let line="",width=0;
      function flush(){
        if (y<64) next();
        pages[pages.length-1]+=draw(line,42,y);
        y-=16;line="";width=0;
      }
      for(const word of raw.split(/(\s+)/)) {
        const amount=canvas.measureText(word).width;
        if(width+amount>492 && line) flush();
        if(amount>492) {
          for(const char of word) {
            const w=canvas.measureText(char).width;
            if(width+w>492) flush();
            line+=char;width+=w;
          }
        } else {line+=word;width+=amount;}
      }
      flush();
    }
    const objects=["<< /Type /Catalog /Pages 2 0 R >>","",
      "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
      "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"];
    const kids=[];
    for(const content of pages){
      kids.push((objects.length+1)+" 0 R");
      objects.push("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents "+(objects.length+2)+" 0 R >>",
        "<< /Length "+content.length+" >>\nstream\n"+content+"endstream");
    }
    objects[1]="<< /Type /Pages /Count "+kids.length+" /Kids [ "+kids.join(" ")+" ] >>";
    let pdf="%PDF-1.4\n", offsets="0000000000 65535 f \n";
    objects.forEach((obj,i)=>{
      offsets+=String(pdf.length).padStart(10,"0")+" 00000 n \n";
      pdf+=(i+1)+" 0 obj\n"+obj+"\nendobj\n";
    });
    const length=pdf.length;
    pdf+="xref\n0 "+(objects.length+1)+"\n"+offsets+"trailer\n<< /Size "+(objects.length+1)+" /Root 1 0 R >>\nstartxref\n"+length+"\n%%EOF";
    return new Blob([pdf],{type:"application/pdf"});
  }
  // Only enable the remote engine after the expected Flask service reports a key.
  // No request text is sent during this check. Local rules remain the default.
  const server = "https://briefready-ai-nk18-c42ed6.onrender.com";
  if (typeof location !== "undefined" && location.hostname === "nandhakumar-18.github.io") {
    const option = document.querySelector('#mode option[value="gemini"]');
    option.textContent = "Gemini · checking";
    async function connect(attempt) {
      try {
        const response = await fetch(server + "/api/capabilities",{
          credentials:"omit",redirect:"error",cache:"no-store",signal:AbortSignal.timeout(65000)
        });
        const info = await response.json();
        if (response.ok && info.app === "BriefReady-AI" && info.gemini === true) {
          option.disabled = false;
          option.textContent = "Gemini";
          return;
        }
      } catch { /* Keep the browser-only workflow available during startup. */ }
      option.textContent = "Gemini · offline";
      if (attempt < 8) setTimeout(()=>connect(attempt+1),20000);
    }
    connect(0);
  }
  return {analyze,api,endpoint:server+"/api/analyze"};
})();
