# Completed features and verification

| Capability | Delivered behavior | Verification |
| --- | --- | --- |
| Client intake | Paste, import or choose one of three fictional examples | Browser and Flask tests |
| Document handling | TXT, selectable-text PDF, standard DOCX, one file up to 2 MiB | All three through Flask. TXT through the browser |
| Hybrid extraction | Local regex engine and structured google-genai adapter with Pydantic | Local flow verified. Gemini simulated |
| Source review | Select a request quotation to highlight the original text. Client answers carry separate labels | Browser and quote validation tests |
| Requirement status | Six categories labeled Confirmed, Unclear or Missing, with wording issues and exclusions | Automated fixtures and browser |
| Possible contradictions | Different budgets, deadlines and opposing statements for common features | Automated fixtures and event demo |
| Readiness | Gauge, counters, six progress bars, points and calculation guide | Browser and arithmetic tests |
| Clarification | Conflict-first questions and full-topic replacements recalculate scores and regenerate the brief | Browser and Flask tests |
| Human prioritization | High, Medium or Low suggestions, editable selection, approval and undo controls | Browser approval and superseded evidence check |
| Checklist | Checkable scope excerpts with ambiguity warnings and saved progress | Browser restore and API tests |
| Project brief | Editable plain text, clipboard, TXT and PDF with an approved-priority appendix | Browser downloads, clipboard and PDF readback |
| Project history | Explicit consent, SQLite save, list, restore, two-step delete control | Save and restore in browser. Deletion and cross-browser isolation via tests |
| Responsive interface | Keyboard-operable native controls, labels, focus outlines, status announcements, adaptive layouts and reduced motion CSS | Browser layouts and accessible names inspected. No independent accessibility audit |
| Error handling | Input limits, upload failures, rejected quotes, provider errors and recovery through local analysis | Automated error cases. Live Gemini unverified |

See [architecture](ARCHITECTURE.md) for limits and [test report](TEST_REPORT.md) for actual execution.
