# AI assistance disclosure

## Development assistance

OpenAI Codex assisted with planning, implementing and revising the Flask application, HTML/CSS/JavaScript interface, source checks, Gemini adapter, readiness scoring, document handling, SQLite history and PDF export. It also created fictional examples, wrote automated tests, ran local commands and browser checks, investigated failures and drafted the submission documentation.

The project owner supplied the objectives, technology choices, Round 2 priorities and Round 3 boundaries. This disclosure does not attest to independent human review, approval or compliance with any particular competition rules.

## AI inside the application

When configured and selected, Google Gemini classifies source segments into six categories. The server validates the structure and exact quotations. Application code calculates scores, checks basic conflicts and constructs the draft. Human reviewers control priority approvals, answers, manual edits and optional saving.

Local rules mode runs English pattern matching without Gemini. The interface identifies the active mode. A provider failure is surfaced to the user. A local result is never labeled as a Gemini response. Codex also assisted with the browser-only GitHub Pages demonstration, its tests and preparation of the Round 2 report.

## Testing disclosure

No Gemini API key was configured during verification. Tests used synthetic inputs and simulated provider responses, including malformed data, quota errors and timeouts. The demonstrated browser results came from Local rules. No production deployment or live model performance evaluation was performed.
