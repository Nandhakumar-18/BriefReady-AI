# Changes from Round 1

## Comparison basis

No official Round 1 submission, release tag or commit history was available in this workspace. This comparison uses the first working BriefReady AI snapshot available before the updated Round 2 instructions. The original `BriefReady-AI.zip` remains separate. This document makes no claim about features shown to Round 1 judges.

| Area | Starting workspace | Current Round 2 build |
| --- | --- | --- |
| Intake | Paste and one pottery example | Upload and review TXT, PDF and DOCX. Three sample requests |
| Evidence | Exact whole-segment checks and click-to-highlight | Added selected-quote feedback, clear highlight, and extra review for unsupported topic matches |
| Ambiguity | Vague terms and generic flags on multiple constraints | Added opposing scope statements, budget and deadline checks, plus specific conflict questions |
| Scoring | Weighted readiness and arithmetic guide | Preserved weights and added six labeled category bars |
| Priorities | Question priority only | Editable requirement priority suggestions with human approval and an export appendix |
| Refinement | One answer per topic and signed Gemini data | Existing approach retained, with stale approvals and checklist entries removed when evidence changes |
| Documents | Editable draft, copy and TXT | Added paginated PDF and edited-draft labeling |
| Storage | In-memory browser session | Optional SQLite snapshots, browser-scoped access and deletion |
| Provider failures | Generic safe errors | Specific quota and timeout responses and an explicit Local rules retry |
| Verification | 25 automated tests at baseline | 60 automated tests plus browser and rendered PDF checks |

The expanded build still uses Flask, Pydantic, google-genai, regular expressions, plain HTML/CSS/JavaScript, pytest and Gunicorn. SQLite comes from the Python standard library.
