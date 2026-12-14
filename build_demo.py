"""Generate the browser-only judging demo. Run from the repository root."""
import json
from dataclasses import asdict
from pathlib import Path
from shutil import copyfile

from briefready import create_app, engine, review

out = Path("docs")
(out / "static").mkdir(parents=True, exist_ok=True)
(out / ".nojekyll").touch()
source = Path("briefready/static")
for asset in ("style.css", "mark.svg", "blueprint.svg", "projects.js", "app.js"):
    copyfile(source / asset, out / "static" / asset)

rules = {key: asdict(topic) for key, topic in engine.TOPICS.items()}
patterns = {name: getattr(module, name).pattern
            for module, names in [(engine, ("VAGUE", "INSTRUCTION", "DATE", "MONEY", "UNANSWERED", "EXCLUSION")),
                                  (review, ("AMOUNT", "DEADLINE", "RANGE", "FEATURE", "NEGATIVE"))]
            for name in names}
(out / "rules.js").write_text("const demoTopics = " + json.dumps(rules, indent=2)
                              + ";\nconst demoPatterns = " + json.dumps(patterns, indent=2) + ";\n", encoding="utf-8")

app = create_app({"GEMINI_API_KEY": "", "PUBLIC_DEMO": True})
page = app.test_client().get("/").get_data(as_text=True)
replacements = {
    'href="/"': 'href="./"',
    '"/static/': '"./static/',
    '<script src="./static/app.js"': '<script src="./rules.js" defer></script>\n  <script src="./demo.js" defer></script>\n  <script src="./static/app.js"',
    "Public demo · Use fictional data only. Saved examples may reset.":
        'Browser demo · Use fictional data only. <a href="https://github.com/Nandhakumar-18/BriefReady-AI">View Flask source</a>',
    "TXT, PDF or DOCX · Up to 2 MB": "TXT up to 2 MB · PDF and DOCX import available in Flask",
    'accept=".txt,.pdf,.docx"': 'accept=".txt"',
    "Gemini · key required": "Gemini · Flask only",
    "This saves a separate copy of the request, analysis, applied answers, approved priorities, checklist and draft in SQLite on this server.":
        "This saves the request, analysis, applied answers, approved priorities, checklist and draft in browser storage.",
    "I agree to store this project on this server.": "I agree to save this example in this browser.",
    "Server storage may sync or be backed up. Delete saved copies in History before clearing cookies.":
        "Clearing site data deletes these copies. Use fictional examples only.",
    "Saved from this browser on this server. Opening a project does not contact Gemini.":
        "Saved only in this browser. Clearing site data removes saved copies.",
    "Local rules use English keywords on this server. Selecting Gemini sends request text to Google for classification.":
        "Local rules run in your browser. When Gemini is available, selecting it sends request text through the Flask server to Google. Use fictional data only.",
}
for old, new in replacements.items():
    assert old in page, old
    page = page.replace(old, new)
(out / "index.html").write_text(page, encoding="utf-8")
