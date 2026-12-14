"use strict";
const $ = id => document.getElementById(id);
const tabs = Array.from(document.querySelectorAll("[data-tab]"));
const example = [
  "We need a website for our pottery studio.",
  "Our target users are students and local artists.",
  "Visitors must be able to book classes online.",
  "Include a modern gallery and a simple checkout.",
  "We want to launch soon.",
  "Our budget is $8,000."
].join("\n");
let analysis = null;
let answers = {};
let busy = false;
let toastTimeout;
const completed = new Set();
let approved = {};
const importHint = $("file-note").textContent;

// All client and provider strings enter the DOM as plain text.
function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function toast(message) {
  clearTimeout(toastTimeout);
  $("toast").textContent = message;
  $("toast").hidden = false;
  toastTimeout = setTimeout(() => $("toast").hidden = true, 3400);
}

function error(message) {
  $("notice").textContent = message;
  $("notice").hidden = !message;
  if (message) $("notice").scrollIntoView({block:"nearest"});
}

function updateInput() {
  const length = $("request").value.length;
  $("counter").textContent = length.toLocaleString("en-US") + " / 8,000";
  $("paste").hidden = length > 0;
  $("clear").hidden = !length;
  $("privacy").textContent = $("mode").value === "local"
    ? "Local rules only. No data sent to Gemini."
    : "Your request will be sent to Gemini for analysis.";
  error("");
}

$("request").oninput = () => { $("file-note").textContent = importHint; updateInput(); };
$("mode").onchange = updateInput;
$("clear").onclick = () => {
  $("request").value = "";
  $("file-note").textContent = importHint;
  updateInput();
  $("request").focus();
};
$("paste").onclick = async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (text.length > 8000) return error("Clipboard text exceeds 8,000 characters. Paste a shorter request.");
    if (!busy && !$("request").value) $("request").value = text;
    updateInput();
  } catch {
    toast("Use Ctrl+V or your device’s Paste command in the request box.");
  }
  $("request").focus();
};

for (let i = 1; i < 40; i++) {
  const tick = document.createElementNS("http://www.w3.org/2000/svg","path");
  tick.setAttribute("d","M122 2v24");
  tick.setAttribute("transform","rotate(" + (4.5 * i - 90) + " 122 122)");
  $("ticks").append(tick);
}

function renderScore(data) {
  $("breakdown").hidden = !data;
  $("bars").replaceChildren();
  $("progress").setAttribute("stroke-dasharray", (data?.score ?? 0) + " 100");
  $("score").textContent = data?.score ?? "—";
  $("rating").textContent = !data ? "Awaiting analysis" :
    data.score === 100 ? "All topics covered" : data.score >= 70 ? "Nearly ready" : "Needs clarification";
  for (const status of ["Confirmed","Unclear","Missing"]) {
    $(status).textContent = data ? data.rows.filter(row => row.status === status).length : "—";
  }
  for (const row of (data || analysis)?.rows || []) {
    $("weight-" + row.key).textContent = (data ? row.points + " / " : "") + row.weight + " pts";
    if (data) {
      const line = element("div",undefined,"bar");
      const progress = element("progress");
      progress.max = row.weight;
      progress.value = row.points;
      progress.className = row.status;
      progress.setAttribute("aria-label",row.name + " · " + row.status);
      line.append(element("span",row.name),progress,element("b",row.points + "/" + row.weight));
      $("bars").append(line);
    }
  }
}

function activate(name) {
  for (const tab of tabs) {
    const active = tab.dataset.tab === name;
    tab.setAttribute("aria-pressed", String(active));
    $(tab.dataset.tab).hidden = !active;
  }
}
tabs.forEach(tab => tab.onclick = () => activate(tab.dataset.tab));

function clearHighlight() {
  $("source").textContent = $("request").value.trim();
  $("clear-mark").hidden = true;
  for (const el of document.querySelectorAll(".quote.selected")) el.classList.remove("selected");
}
$("clear-mark").onclick = clearHighlight;

function highlight(quote, button) {
  clearHighlight();
  const text = $("request").value.trim();
  const pos = text.indexOf(quote);
  if (pos < 0) return;
  const mark = element("mark",quote);
  $("source").replaceChildren(text.slice(0,pos),mark,text.slice(pos + quote.length));
  $("clear-mark").hidden = false;
  button.classList.add("selected");
  mark.scrollIntoView({block:"nearest"});
}

function priorityControls(ev, name) {
  const group = element("div",undefined,"priority");
  const state = element("span");
  const select = element("select");
  select.setAttribute("aria-label","Priority for " + name + " · " + ev.quote.slice(0,45));
  for (const value of ["High","Medium","Low"]) select.add(new Option(value,value));
  select.value = approved[ev.id] || ev.suggested;
  const button = element("button");
  function sync() {
    const done = Boolean(approved[ev.id]);
    state.textContent = done ? "Approved" : select.value === ev.suggested ? "Suggested" : "Proposed";
    button.textContent = done ? "Undo" : "Approve";
    button.setAttribute("aria-label",button.textContent + " priority for " + name + " · " + ev.quote.slice(0,45));
    group.classList.toggle("approved",done);
  }
  select.onchange = () => {
    delete approved[ev.id];
    sync();
    updateAppendix();
  };
  button.onclick = () => {
    if (approved[ev.id]) delete approved[ev.id];
    else approved[ev.id] = select.value;
    sync();
    updateAppendix();
    toast(approved[ev.id] ? "Priority approved for export" : "Approval removed");
  };
  sync();
  group.append(state,select,button);
  return group;
}

function renderRequirements(data) {
  const container = $("rows");
  container.replaceChildren();
  for (const row of data.rows) {
    const card = element("article",undefined,"row");
    const header = element("div",undefined,"row-head");
    const name = element("b",row.name);
    name.append(element("small",row.points + "/" + row.weight + " pts"));
    header.append(name, element("span",row.status,"pill " + row.status));
    card.append(header);
    if (row.conflict) card.append(element("p","Possible conflict · " + row.conflict,"conflict"));
    for (const ev of row.evidence) {
      if (ev.source === "Request") {
        const quote = element("button","“" + ev.quote + "”","quote");
        quote.title = "Highlight in the original request";
        quote.onclick = () => highlight(ev.quote,quote);
        card.append(quote);
      } else {
        card.append(element("div","Client answer · “" + ev.quote + "”","quote"));
      }
      card.append(priorityControls(ev,row.name));
    }
    if (!row.evidence.length) card.append(element("p","No verified detail found."));
    const issues = row.issues.filter(i => i !== row.conflict);
    if (issues.length) card.append(element("p","Review · " + issues.join(", "),"issues"));
    container.append(card);
  }
  const next = element("button",data.questions.length ? "Review clarification questions →" : "Review project brief →","primary");
  next.onclick = () => {
    activate(data.questions.length ? "clarifications" : "brief");
    $("results").scrollIntoView({block:"start"});
  };
  container.append(next);
}

function renderQuestions(data) {
  $("badge").textContent = data.questions.length;
  const container = $("questions");
  container.replaceChildren();
  const editable = [...data.questions];
  for (const row of data.rows) {
    if (answers[row.key] && !editable.some(item => item.key === row.key)) {
      editable.push({...row,priority:"Answered",question:"Edit the current client answer if needed."});
    }
  }
  if (!data.questions.length) container.append(element("p","No open questions. Verify the brief with the client before sharing."));
  for (const item of editable) {
    const section = element("div",undefined,"question");
    const header = element("div",undefined,"row-head");
    const level = {High:"Missing",Medium:"Unclear",Answered:"Confirmed"}[item.priority];
    header.append(element("b",item.name),element("span",item.priority,"pill " + level));
    const label = element("label",item.question);
    label.htmlFor = "answer-" + item.key;
    const field = element("textarea");
    field.rows = 2;
    field.maxLength = 700;
    field.autocomplete = "off";
    field.spellcheck = false;
    field.id = label.htmlFor;
    field.name = item.key;
    field.placeholder = "Enter client answer…";
    field.value = answers[item.key] || "";
    section.append(header,label);
    const issues = item.issues.filter(i => i !== item.question);
    if (issues.length) section.append(element("p","Review · " + issues.join(", "),"issues"));
    section.append(field);
    container.append(section);
  }
  $("refine").hidden = !editable.length;
}

function renderTasks(data) {
  const tasks = $("tasks");
  tasks.replaceChildren();
  if (!data.deliverables.length) tasks.append(element("p","No explicit deliverables found. Ask the client to define the scope."));
  for (const task of data.deliverables) {
    const label = element("label",undefined,"task");
    const check = element("input");
    check.type = "checkbox";
    check.checked = completed.has(task.text);
    check.onchange = () => check.checked ? completed.add(task.text) : completed.delete(task.text);
    label.append(check,element("span",task.text));
    if (task.unclear) label.append(element("span","Unclear","pill Unclear"));
    tasks.append(label);
  }
}

function showResults(data, refining) {
  analysis = data;
  const ids = new Set(data.rows.flatMap(row => row.evidence.map(ev => ev.id)));
  for (const id of Object.keys(approved)) if (!ids.has(id)) delete approved[id];
  for (const text of completed) if (!data.deliverables.some(task => task.text === text)) completed.delete(text);
  $("mode").disabled = true;
  $("analysis-title").textContent = "Request analysis";
  $("breakdown").open = window.matchMedia("(min-width: 831px)").matches;
  for (const id of ["input","hero"]) $(id).hidden = true;
  for (const id of ["results","source-panel","result-head"]) $(id).hidden = false;
  $("dashboard").classList.add("active");
  clearHighlight();
  $("warnings").hidden = !data.warnings.length;
  $("warnings").textContent = data.warnings.join(" ");
  renderScore(data);
  renderRequirements(data);
  renderQuestions(data);
  renderTasks(data);
  $("draft").value = data.brief;
  updateAppendix();
  draftStatus();
  activate("requirements");
  $("analysis-title").focus({preventScroll:true});
  window.scrollTo(0,0);
  if (refining) toast("Brief updated · Readiness " + data.score + "/100");
}

function reset(clear) {
  if (busy || !confirm("Leave this analysis? Unsaved edits, answers and checklist progress will be lost.")) return;
  renderScore(null);
  analysis = null;
  completed.clear();
  approved = {};
  answers = {};
  $("file-note").textContent = importHint;
  if ($("mode").selectedOptions[0]?.disabled) $("mode").value = "local";
  $("mode").disabled = false;
  $("dashboard").classList.remove("active");
  for (const id of ["input","hero"]) $(id).hidden = false;
  for (const id of ["results","source-panel","result-head"]) $(id).hidden = true;
  if (clear) $("request").value = "";
  updateInput();
  window.scrollTo(0,0);
  $("request").focus();
}

function getAnswers() {
  const values = {};
  for (const field of $("questions").querySelectorAll("textarea")) {
    if (field.value.trim()) values[field.name] = field.value.trim();
  }
  return values;
}

async function analyze(refining) {
  if (busy) return;
  const request = $("request").value.trim();
  if (request.length < 3 || request.length > 8000) {
    error("Please enter a client request between 3 and 8,000 characters.");
    $("request").focus();
    return;
  }
  const nextAnswers = refining ? getAnswers() : {};
  if (refining && Object.keys({...answers,...nextAnswers}).every(k => nextAnswers[k] === answers[k])) {
    return toast("Add or change an answer first.");
  }
  if (refining && $("draft").value !== analysis.brief &&
      !confirm("Refining replaces your manually edited draft. Continue?")) return;
  error("");
  busy = true;
  const action = refining ? $("refine") : $("analyze");
  const original = Array.from(action.childNodes);
  const controls = document.querySelectorAll("#input button, textarea, #mode, #refine, #edit, #new, #save, #history, .priority button, .priority select");
  controls.forEach(control => control.disabled = true);
  action.classList.add("busy");
  action.textContent = refining ? "Updating brief…" : "Analyzing request…";
  action.setAttribute("aria-busy","true");
  const abort = new AbortController();
  const timeout = setTimeout(() => abort.abort(),55000);
  try {
    const input = {request,answers:nextAnswers,mode:$("mode").value,receipt:analysis?.receipt};
    const response = window.briefReadyDemo && input.mode === "local"
      ? Response.json(window.briefReadyDemo.analyze(input))
      : await fetch(window.briefReadyDemo ? window.briefReadyDemo.endpoint : "/api/analyze",{
      credentials:"omit",redirect:"error",
      method:"POST", headers:{"Content-Type":"application/json"}, signal:abort.signal,
      body:JSON.stringify(input)
    });
    const data = await response.json();
    if (!response.ok) {
      error(data.error || "Unable to analyze this request.");
      if (!refining && $("mode").value === "gemini") {
        const fallback = element("button","Analyze using Local rules","secondary");
        fallback.onclick = () => { $("mode").value = "local"; updateInput(); analyze(false); };
        $("notice").append(fallback);
      }
      return;
    }
    answers = nextAnswers;
    showResults(data,refining);
  } catch (err) {
    error(err.name === "AbortError" ? "Analysis timed out. Try again." : "Could not process the response. Check your connection and retry.");
  } finally {
    clearTimeout(timeout);
    busy = false;
    controls.forEach(control => control.disabled = false);
    $("mode").disabled = Boolean(analysis);
    action.classList.remove("busy");
    action.removeAttribute("aria-busy");
    action.replaceChildren(...original);
  }
}

function draftStatus() {
  $("draft-note").textContent = $("draft").value === analysis.brief
    ? "Edit the text below. Manual edits do not change verified evidence or the score."
    : "Manually edited · Changes are unverified and do not affect readiness.";
}
$("draft").oninput = draftStatus;
function updateAppendix() {
  const lines = [];
  for (const row of analysis.rows) {
    for (const ev of row.evidence) {
      const value = approved[ev.id];
      if (value) lines.push("- [" + value + "] " + row.name + " (" + row.status + ") · " + ev.quote);
    }
  }
  $("appendix").textContent = lines.length ? "APPROVED PRIORITIES\n" + lines.join("\n") : "";
}

function exportText() {
  const appendix = $("appendix").textContent;
  return $("draft").value + (appendix ? "\n\n" + appendix : "");
}

$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(exportText());
    toast("Brief copied");
  } catch {
    toast("Clipboard unavailable. Use TXT to keep all edits and approved priorities.");
  }
};
function downloadFile(blob,extension) {
  const link = element("a");
  link.href = URL.createObjectURL(blob);
  link.download = "BriefReady-project-brief." + extension;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),10000);
}
$("download").onclick = () => downloadFile(new Blob([exportText()],{type:"text/plain;charset=utf-8"}),"txt");
$("new").onclick = () => reset(true);
$("edit").onclick = () => reset(false);
$("analyze").onclick = () => analyze(false);
$("refine").onclick = () => analyze(true);
$("help").onclick = $("info").onclick = event => {
  $("intro").hidden = event.currentTarget.id === "info";
  $("guide-title").textContent = $("intro").hidden ? "Project readiness" : "How it works";
  $("guide").showModal();
};
$("close").onclick = () => $("guide").close();
updateInput();
