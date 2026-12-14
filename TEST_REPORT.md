# Round 2 test report

**Run dates** — 13 and 14 December 2026, India time

**Environment** — Windows, Python 3.14.0, project virtual environment, pytest 9.2.0, Node.js syntax checks and an in-app Chromium browser against local Flask.

## Automated checks

| Check | Observed outcome |
| --- | --- |
| Baseline before the update | 25 passed |
| Initial expanded suite | 51 passed, 3 failed |
| Expanded suite on 13 December | 59 passed in 19.83 seconds |
| Public demo safeguards on 14 December | **60 passed in 18.49 seconds** with an additional check that public mode disables live provider calls |
| Python dependency consistency | pip check reported no broken requirements |
| JavaScript parsing | node --check completed for app.js and projects.js |
| Browser demo adapter | 4 passed via `node --test tests/demo.test.cjs` on 14 December. Covers three sample scores, refinement, opt-in storage, deletion and PDF byte structure |

The three failures had one cause. A generic high-priority question could precede a conflict about payment scope, budget or a deadline. The sort now puts conflicts first, then other high-priority items, then medium-priority items. The original assertions passed after the correction. Five additional cases cover unassigned vague wording, full coverage, malformed Unicode, PDF worker timeout and unavailable history storage.

Run the suite from the project root.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m pip check
node --check briefready/static/app.js
node --check briefready/static/projects.js
```

### Coverage

- `tests/test_app.py` checks validation and byte limits, missing information, priority ordering, deterministic arithmetic, source integrity, contradictory constraints, exclusions, instruction filtering, signed receipts and sanitization. A transport stub exercises the installed SDK’s structured request and response conversion.
- `tests/test_round2.py` imports synthetic TXT, DOCX and PDF documents through Flask, analyzes their content, refines the result, renders an edited PDF and reads the output back. Other cases cover malformed or oversized documents, binary text, ZIP safety, prohibited XML, PDF pagination, consent, owner isolation, deletion, stale approvals, provider quota and timeout errors, and wrong-topic evidence.
- Tests use temporary SQLite databases and synthetic requests. The tests never require a real Gemini key.

## Browser checks

On 14 December, the public GitHub Pages demo loaded without authentication. The event example produced 60 points, three possible conflicts and a highlighted April 15 quotation. Applying scope, timeline and budget answers raised the score to 86. Acceptance criteria remained missing. The downloaded PDF was rendered and visually checked. The table below records the earlier Flask browser checks.

| Scenario | Observed outcome |
| --- | --- |
| Fictional TXT import | The first chooser session was interrupted. A fresh session imported the file, showed a preview, scored 66 and downloaded TXT |
| Event booking example | Initial 60/100, three possible conflicts, one missing topic and six labeled bars |
| Evidence | Selecting the April 15 quote highlighted the sentence in the request |
| Priorities | Approved the objective and a timeline item. Replacing the timeline cleared its old approval and retained the objective |
| Refinement | Payment scope, April delivery and USD 9,000 increased the score to 86. Acceptance stayed missing |
| Editing and export | Clipboard contained the edit and approved objective. PDF downloaded. Poppler rendering showed the edited-draft label, six topic headings, remaining question and priority appendix |
| History | Saved a fictional project with consent. Reloaded and restored its draft, approved priority, 86-point score and checked task |
| Complete example | Inventory dashboard reached 100 with zero open questions |
| Responsive checks | Inspected desktop at 1280 pixels and phone widths of 320 and 375 pixels. No page-wide horizontal overflow was observed in the measured states |

## What remains unverified

No live Gemini call, Gunicorn Linux runtime, external Render deployment, high-concurrency test, formal accessibility audit or independent security assessment was performed. PDF and DOCX upload paths were exercised through Flask tests. The browser file picker was exercised with TXT. Deletion was verified against temporary databases. Real-world fonts, complex document layouts, protected files and scans have additional constraints described in the README.
