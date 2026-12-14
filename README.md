# BriefReady AI · Round 2

[Live project](https://nandhakumar-18.github.io/BriefReady-AI/) · [Round 2 project report (PDF)](docs/BriefReady-AI-Round-2.pdf) · [Completed features](COMPLETED_FEATURES.md) · [Test report](TEST_REPORT.md)

Turn a client message or document into a reviewable project brief. Each extracted requirement points to supplied wording. Unknowns become clarification questions. A reviewer can approve priorities, edit the draft, export PDF or TXT and optionally save a project.

**[Try the working demo](https://nandhakumar-18.github.io/BriefReady-AI/)** · Select **Examples → Event booking platform → Analyze request**. No login or API key is needed.

### Public demo and full project

The public GitHub Pages demo uses browser-side English rules, the shared dashboard and the same scoring weights. It supports paste, samples, TXT upload, clarification, priorities, a checklist, local browser history and PDF/TXT export. Use fictional data. Its PDF writer supports a limited character set. Choose TXT for other scripts.

Run Flask for Gemini integration, PDF and DOCX input, SQLite history and ReportLab export. The Python engine is the reference implementation. The browser demo ports its rules to JavaScript and can differ on edge cases. Run `python build_demo.py` with the project environment to regenerate the static template, patterns and assets after changes. The browser adapter is maintained in `docs/demo.js`. Check it with `node --test tests/demo.test.cjs`.

## Start the demo

After setting up a virtual environment, run this from the project root in PowerShell and visit [the workspace](http://127.0.0.1:5050/).

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5050
```

On a fresh checkout, create the environment first. Python 3.14 was used for development. Use the path to your installed interpreter if the Windows launcher does not find Python.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For macOS or Linux use the following commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app run --host 127.0.0.1 --port 5050
```

### Enable Gemini

1. Copy `.env.example` to `.env` in the project root if you do not already have one. In PowerShell use `Copy-Item .env.example .env`.
2. Set `GEMINI_API_KEY` privately in that file or the server environment. Never paste it into the request form. Set `GEMINI_MODEL` if your project needs a different [Gemini model](https://ai.google.dev/gemini-api/docs/models) supporting [structured output](https://ai.google.dev/gemini-api/docs/structured-output). The configured default is `gemini-3.1-flash-lite`.
3. Restart Flask, refresh the page and check the engine selector. With a key, Gemini is selected by default. Without a key, only **Local rules** is available. A configured key does not guarantee access or available quota.
4. Choose a fictional request from **Examples** to check the live provider. Errors are displayed and never silently replaced with local results.

Both engines use the Flask server. File import only extracts text. Reviewing the imported text before analysis lets you redact client details. Gemini receives the filtered request when you analyze in Gemini mode. Answers are processed by Flask using the original signed classifications. A quota error, timeout or invalid provider response leaves your input in place. You can explicitly retry with Local rules.

## Demo walkthrough

1. Analyze **Event booking platform** in Local rules. It scores **60/100**. Show the six category bars and select “Launch by April 15.” to highlight the quotation. Review the possible conflicts in scope, budget and delivery date.
2. Change the project objective priority to **High** and choose **Approve**. This is a human planning choice. The source status and score stay unchanged.
3. Open **Clarifications**. For this fictional demo only, enter `Include online payments.`, `Launch by April 15.` and `USD 9,000` for scope, timeline and budget. Select **Refine brief**. The new score is **86/100** and acceptance criteria are still missing.
4. Check the payment deliverable, edit the project brief, then copy it or download PDF or TXT. The approved priority appears at the end of the export.
5. For a non-sensitive demo, use **Save project**, enter a name and consent. Reload and open **History** to restore the copy. Each save creates a separate entry. To remove one, choose **Delete** and confirm **Delete permanently**.

Two more examples demonstrate ambiguous language and full coverage. **Pottery studio website** starts at 66. A timeline of `Within 6 weeks` and acceptance of `All 12 booking tests must pass.` bring it to 88. **Inventory dashboard** scores 100 with no open questions. These are reproducible Local rules scores. Gemini classifications can vary.

## Inputs and evidence

- Paste 3–8,000 characters or upload one UTF-8 TXT, text PDF or macro-free DOCX up to 2 MiB. PDFs are limited to 20 pages. Scans need OCR elsewhere. Word extraction uses main-document text and PDF reading order may vary. Verify the imported text.
- An exact quote verifies wording only. Confirm classifications with the client. Missing means the system found no usable evidence. The local engine uses English patterns, so synonyms, mixed clauses, ranges and dates can be misclassified.
- Each clarification replaces its entire topic. Retain all relevant details when answering. Clearing an answer restores the original topic. Changing the evidence clears associated priority approvals. Manual draft edits are separate from the verified analysis. Refining prompts before replacing manual changes.
- Select the information button next to readiness to see weights and earned points. Each category earns full points when confirmed, half when unclear and zero when missing. The total measures coverage only.

## Data and privacy

The app processes uploaded files in memory. Analysis, upload and export do not create project history. **Save project** requires explicit consent. SQLite stores request text, applied answers, analysis, manual edits, checklist state and approved priorities in plain text. Original upload bytes and the API key are excluded. The default database is `instance/projects.sqlite3`. Use `HISTORY_PATH` for a private location outside any synced folder, especially if working in OneDrive.

A browser cookie scopes saved projects. There are no accounts. Anyone with access to the same browser profile or database may access stored data. Clearing or losing the cookie removes browser access, not the records. Delete entries first. Removing a record does not delete downloads, backups or an already open draft. Do not store sensitive client data on a shared machine.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

See [the test report](TEST_REPORT.md) for executed checks and limitations. Tests use synthetic fixtures and stub Gemini transport. No billable API call is needed.

## Render deployment configuration

`render.yaml` specifies the free plan, Python runtime, dependencies, Gunicorn, HTTPS-only history cookies and `/health`. Automatic deploys are off. [Deploy to Render](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2FNandhakumar-18%2FBriefReady-AI) and enter a restricted replacement `GEMINI_API_KEY` in the Render secret field. `PUBLIC_DEMO=0` permits Gemini. Set it to 1 to disable provider access. The one-worker configuration limits new Gemini analyses to 30 per rolling hour in memory. Restarts reset this limit. Set provider usage restrictions too.

Pages defaults to Local rules and checks the configured Render service at `/api/capabilities`. Only after it reports a key can the user choose Gemini. Pages then sends the request and clarification data through Flask. A configured key does not prove quota or model access. If Render assigns a different hostname, update the server constant in `docs/demo.js` with the verified HTTPS origin and republish. No keys belong in the browser or repository.

Render’s default filesystem is ephemeral. To preserve history across restarts and deploys, use a single service instance with a [persistent disk](https://render.com/docs/disks) and set `HISTORY_PATH` to a writable database path under its mount. The blueprint does not provision paid storage. See [Render’s Flask guide](https://render.com/docs/deploy-flask). Use Gunicorn on Linux and the Flask development server for local Windows testing.

Before opening access publicly, add authentication, request and spend limits, file sandboxing, retention controls and operational monitoring.

## Submission notes

- [Architecture](ARCHITECTURE.md)
- [Implementation summary](IMPLEMENTATION_SUMMARY.md)
- [Completed features](COMPLETED_FEATURES.md)
- [Changes from the available starting version](CHANGES_FROM_ROUND_1.md)
- [Round 3 roadmap](ROUND_3_ROADMAP.md)
- [AI assistance disclosure](AI_ASSISTANCE_DISCLOSURE.md)
