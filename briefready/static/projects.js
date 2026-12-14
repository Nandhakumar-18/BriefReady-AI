"use strict";

// This module runs after app.js. All saved records are server-created snapshots.
for (const close of document.querySelectorAll("[data-close]")) {
  close.onclick = () => close.closest("dialog").close();
}

const samples = [
  ["Pottery studio website","Unclear scope and missing acceptance criteria",example],
  ["Event booking platform","Conflicting budgets, delivery dates and scope",[
    "Build an event booking portal for students.",
    "Include online payments.",
    "Do not include online payments.",
    "The project budget is $6,000.",
    "The budget is $9,000.",
    "Launch by March 10.",
    "Launch by April 15."
  ].join("\n")],
  ["Inventory dashboard","A complete request with measurable acceptance criteria",[
    "Build an inventory dashboard.",
    "The target audience is warehouse managers.",
    "Users must be able to search products by SKU.",
    "Include CSV export.",
    "Delivery is due in 6 weeks.",
    "The budget is USD 12,000.",
    "Acceptance requires all 20 stock reconciliation tests to pass."
  ].join("\n")]
];

$("sample").onclick = () => $("examples").showModal();
for (const [title,description,requestText] of samples) {
  const button = element("button",undefined,"sample");
  button.append(element("b",title),element("span",description));
  button.onclick = () => {
    if ($("request").value.trim() && !confirm("Replace the current request with this example?")) return;
    $("examples").close();
    $("request").value = requestText;
    $("file-note").textContent = "Sample · " + title;
    updateInput();
    $("request").focus();
  };
  $("sample-list").append(button);
}

async function api(path, options = {}) {
  if (window.briefReadyDemo) return window.briefReadyDemo.api(path,options);
  const response = await fetch("/api/" + path, {...options,signal:AbortSignal.timeout(30000)});
  if (response.status === 204) return null;
  if (response.ok && path === "pdf") return response.blob();
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Could not complete this action.");
  return result;
}

function post(path, body) {
  return api(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
}

$("upload").onclick = () => $("file").click();
$("file").onchange = async () => {
  const file = $("file").files[0];
  $("file").value = "";
  if (!file || busy) return;
  if (!/\.(txt|docx|pdf)$/i.test(file.name) || file.size > 2097152 || !file.size) {
    return error("Choose a nonempty TXT, PDF or DOCX file up to 2 MB.");
  }
  if ($("request").value.trim() && !confirm("Replace the current request with imported text?")) return;
  busy = true;
  const controls = document.querySelectorAll("#input button,#request,#history");
  controls.forEach(el => el.disabled = true);
  $("file-note").textContent = "Reading document…";
  const body = new FormData();
  body.append("file",file);
  try {
    const {text} = await api("upload",{method:"POST",body});
    $("request").value = text;
    $("file-note").textContent = "Imported " + file.name + " · Review the text before analysis.";
    updateInput();
  } catch (err) {
    error(err.message);
    $("file-note").textContent = importHint;
  } finally {
    busy = false;
    controls.forEach(el => el.disabled = false);
    $("request").focus();
  }
};

$("pdf").onclick = async () => {
  $("pdf").disabled = true;
  error("");
  try {
    const blob = await post("pdf",{text:exportText(),mode:analysis.mode,edited:$("draft").value !== analysis.brief});
    downloadFile(blob,"pdf");
  } catch (err) {
    error(err.message);
  } finally {
    $("pdf").disabled = false;
  }
};

$("save").onclick = () => {
  if (busy) return;
  const fields = getAnswers();
  if ([...new Set([...Object.keys(answers),...Object.keys(fields)])].some(k => answers[k] !== fields[k])) {
    activate("clarifications");
    $("results").scrollIntoView({block:"start"});
    return toast("Apply your changed answers with Refine brief before saving.");
  }
  $("save-form").reset();
  $("save-error").textContent = "";
  $("save-dialog").showModal();
  $("project-name").focus();
};

$("save-form").onsubmit = async event => {
  event.preventDefault();
  if (!$("consent").checked || busy) return;
  busy = true;
  $("confirm-save").disabled = true;
  $("save-error").textContent = "";
  try {
    await post("history",{
      title:$("project-name").value.trim(),consent:true,
      input:{request:$("request").value.trim(),answers,mode:analysis.mode,receipt:analysis.receipt},
      draft:$("draft").value,approved,completed:[...completed]
    });
    $("save-dialog").close();
    toast("Saved to project history");
  } catch (err) {
    $("save-error").textContent = err.message;
  } finally {
    busy = false;
    $("confirm-save").disabled = false;
  }
};

async function openProject(id) {
  if (busy) return;
  if ((analysis || $("request").value.trim()) &&
      !confirm("Open the saved project? This replaces any unsaved work on screen.")) return;
  busy = true;
  try {
    const project = await api("history/" + id);
    $("history-dialog").close();
    error("");
    $("request").value = project.input.request;
    $("mode").value = project.input.mode;
    answers = project.input.answers;
    approved = project.approved;
    completed.clear();
    project.completed.forEach(text => completed.add(text));
    showResults(project.analysis,false);
    $("analysis-title").textContent = project.title;
    $("draft").value = project.draft;
    draftStatus();
  } catch (err) {
    $("history-error").textContent = err.message;
  } finally {
    busy = false;
  }
}

async function loadHistory() {
  const container = $("history-items");
  container.textContent = "Loading projects…";
  $("history-error").textContent = "";
  try {
    const {projects} = await api("history");
    container.replaceChildren();
    if (!projects.length) container.textContent = "No saved projects yet.";
    for (const project of projects) {
      const row = element("div",undefined,"saved");
      const open = element("button",undefined,"saved-info");
      const time = new Date(project.saved.replace(" ","T") + "Z").toLocaleString();
      open.append(element("b",project.title),element("span",time + " · " + project.score + "/100"));
      open.onclick = () => openProject(project.id);
      const remove = element("button","Delete","remove");
      remove.setAttribute("aria-label","Delete " + project.title);
      remove.onclick = () => {
        const cancel = element("button","Cancel");
        const yes = element("button","Delete permanently","remove");
        cancel.onclick = () => { row.replaceChildren(open,remove); remove.focus(); };
        yes.onclick = async () => {
          yes.disabled = cancel.disabled = true;
          try {
            await api("history/" + project.id,{method:"DELETE"});
            await loadHistory();
          } catch (err) {
            $("history-error").textContent = err.message;
            yes.disabled = cancel.disabled = false;
          }
        };
        row.replaceChildren(element("span","Delete “" + project.title + "”?"),cancel,yes);
        cancel.focus();
      };
      row.append(open,remove);
      container.append(row);
    }
  } catch (err) {
    container.textContent = "";
    $("history-error").textContent = err.message;
  }
}

$("history").onclick = () => {
  if (busy) return;
  $("history-dialog").showModal();
  loadHistory();
};
