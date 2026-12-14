# Round 3 roadmap

These capabilities are proposals. They are outside the implemented Round 2 workflow.

## 1. Semantic evidence validation

Move beyond matching exact quotations and English patterns. Examine whether the full surrounding context actually supports the proposed interpretation, including exceptions, units, competing statements and conditional wording. Keep a human review route for uncertain decisions.

**Acceptance target** — Evaluate against a human-labeled set of client requests. Report unsupported confirmations, missed requirements and failures by ambiguity type. Every proposed requirement must retain traceable source evidence.

## 2. Risk and dependency analysis

Model dependencies between requirements and identify blockers such as a missing integration decision or a launch milestone that precedes a prerequisite. Separate risks inferred by the system from explicit client constraints.

**Acceptance target** — Every proposed dependency links to evidence or is clearly labeled as a hypothesis. Reviewers can reject it without changing source facts.

## 3. Multi-round clarification and sign-off

Preserve successive client responses, show a before-and-after brief comparison and track which decisions require a new approval. Define reviewer identities, permissions and retention rules before supporting collaboration.

**Acceptance target** — A reviewer can trace a changed requirement through its evidence, answers and decisions. Prior approvals do not silently carry forward onto changed evidence. Export identifies the reviewed version and unresolved questions.

## Operational prerequisites

Before public access, design authentication, quotas, confidential storage, expiry and deletion policies, parser isolation, accessibility testing, backups and recovery. Evaluate quality and latency with live Gemini access and a controlled test corpus.
