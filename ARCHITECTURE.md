# BriefReady AI architecture

## Public browser demo

GitHub Pages serves the contents of `docs/`. The static build reuses the dashboard, samples, Python topic definitions and regular expressions. A JavaScript adapter performs local analysis, UTF-8 TXT import, consent-based browser storage and PDF export without sending the client request to a backend. The following architecture describes the full Flask project.

## Request path

```text
Paste or example ---------------------> Editable request
TXT / PDF / DOCX -> POST /api/upload -> Editable request
                                              |
                                       POST /api/analyze
                                              |
                                  Pydantic + source segmentation
                                       /               \
                               Local regex        Gemini JSON
                                       \               /
                                    Source verification
                                              |
                               Ambiguity and conflict rules
                                              |
                             Weighted score + questions + brief
                                              |
                       Browser review, priorities and checklist
                          |             |                 |
                    Copy or TXT   POST /api/pdf    Opt-in SQLite history
```

The UI holds the working request, answer fields, checklist, priority approvals and draft. Flask serves HTML and static files and handles same-origin API requests. No client-side API key, persistent browser document store or third-party frontend resources are required.

## Components

| Module | Responsibility |
| --- | --- |
| `app.py` | Load environment settings and expose the Flask app to Gunicorn |
| `briefready/__init__.py` | App factory, security headers, per-route limits and routes |
| `schema.py` | Strict input, Gemini finding, snapshot and PDF models |
| `imports.py`, `pdf_reader.py` | Validate one upload, extract plain text and isolate PDFium in a timed subprocess |
| `gemini.py` | Structured output, quotation verification, signed receipts and safe provider errors |
| `engine.py` | Topic rules, scoring, clarifications, checklist and extractive brief |
| `review.py` | Possible contradictions, priority suggestions and stable evidence identifiers |
| `history.py` | Consent validation, scoped queries, saved copies and deletion |
| `export.py` | Paginated ReportLab PDF with embedded TrueType fonts |
| `templates/index.html`, `static/` | Responsive UI, client-side state, dialogs, exports and local artwork |

## Evidence and refinement

1. Pydantic accepts a request of 3–8,000 trimmed characters, a mode and up to six topic answers of 1–700 characters. Unknown fields are rejected. The browser explicitly selects Local rules or Gemini.
2. The engine segments at line breaks and punctuation followed by whitespace. It screens common instructions aimed at the analyzer. Local rules select whole segments. Gemini receives a JSON array of segments, a separate system instruction and a schema for category, quote and an uncertainty flag.
3. Gemini must return a recognized category, strict boolean and exact complete segment. The adapter discards altered or partial quotations. It rebuilds accepted evidence from the original segment indexes. Exact duplicate evidence is merged, retaining uncertainty. Up to 60 initial findings are accepted. Hybrid conflict checks can add overlooked source segments for review.
4. The adapter signs category, segment index and uncertainty data with a signature bound to the filtered request. A valid receipt lets the browser submit answers for deterministic refinement without a second model call. The receipt contains no raw source quotes. A changed key or changed input invalidates it.
5. A supplied answer replaces that topic and is labeled **Client answer**. The original request stays visible. The system trusts the user to accurately relay answers. It cannot verify who wrote them. Manual draft edits stay separate from classification.
6. Each finding gets an identifier derived from category, provenance and exact text. Priority suggestions use wording such as “must” or “optional”. Reviewers can change and approve them. Only approved priorities are appended to exports. Changing the priority revokes its approval. Superseded identifiers are removed after refinement. A checked task tracks review progress independently of the score.

## Scoring and conflicts

| Topic | Maximum | Unclear | Default question priority |
| --- | ---: | ---: | --- |
| Project objective | 20 | 10 | High |
| Scope and deliverables | 24 | 12 | High |
| Timeline | 16 | 8 | High |
| Target audience | 14 | 7 | Medium |
| Budget | 12 | 6 | Medium |
| Acceptance criteria | 14 | 7 | Medium |

Sum one contribution per topic. Confirmed earns the maximum, unclear earns half and missing earns zero. A vague or contradictory statement can lower the entire topic. The score is deterministic for fixed findings and answers. It does not measure project feasibility or approval.

The rules compare recognized budget amounts and deadline expressions and look for common features in positive and negative clauses. Multiple values can represent milestones, ranges or alternatives. These are flagged for review without choosing a winner. Possible conflicts appear before other high-priority questions, followed by medium-priority questions. Replacing the topic with a clear client answer triggers recalculation.

## HTTP contract

| Method and route | Input and result |
| --- | --- |
| GET /health | Process status only |
| POST /api/upload | Multipart field `file` returns extracted `text` for review |
| POST /api/analyze | JSON `request`, `mode`, optional `answers` and `receipt` return rows, questions, score, warnings, checklist, draft and receipt |
| POST /api/pdf | Text, mode and edited flag return an attachment. This formats draft text, it does not certify evidence |
| POST /api/history | Explicit consent, title, analysis input, draft, approvals and completed tasks create a new snapshot |
| GET /api/history | Current browser’s titles, IDs, UTC timestamps and scores |
| GET or DELETE /api/history/&lt;id&gt; | Retrieve or delete a browser-scoped copy |

Validation failures use 400, 413 or 415. Gemini quota and timeout failures use 429 and 504 when identifiable. Other invalid provider output uses 502. Missing configuration and unavailable storage use 503. No automatic provider substitution occurs.

## Trust boundaries

- Same-origin content policy, plain-text DOM insertion, strict models and sanitized provider errors reduce exposure. No model tool calls are enabled. Prompt filtering cannot fully prevent adversarial classification. Exact evidence checks do not prove semantic relevance.
- Multipart handling stays in memory. The server checks extension, declared MIME, format structure and byte count. DOCX extraction uses bounded ZIP inspection and defused XML, ignores links, and never unpacks files to disk. The PDF reader has a 12-second timeout, a 20-page limit and additional Linux resource limits. It does not perform OCR or run JavaScript. Process separation is not a complete security sandbox. See the [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) for further hardening.
- A random 256-bit cookie is HttpOnly and SameSite Strict. The database stores its hash. Queries use bound parameters and match both owner hash and project ID. Access is scoped to a browser profile. Cookie loss can orphan records. SQLite uses secure deletion for application records. Backups, synced folders and downloaded copies have separate lifecycles.
- The server reconstructs the analysis before saving and checks that priority IDs and completed tasks exist. It stores the editable draft separately. Browser approval is a reviewer action, with no identity verification or signature by a client.
