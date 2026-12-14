"""Validate source spans, score six topics and compose an extractive brief."""

import re
from dataclasses import dataclass

from . import gemini
from .review import annotate, conflict
from .schema import Extraction, Finding


@dataclass(frozen=True)
class Topic:
    name: str
    weight: int
    priority: str
    question: str
    pattern: str


TOPICS = {
    "objective": Topic("Project objective", 20, "High", "What should we build, and what problem should it solve?",
                       r"\b(build|create|creating|develop|design|goal|purpose|objective|website|site|app|application|platform|portal|dashboard|store|system|tool|redesign|automate|improve|reduce|increase)\b"),
    "scope": Topic("Scope & deliverables", 24, "High", "Which features or outputs must the first release include?",
                   r"\b(includ\w*|exclud\w*|features?|deliverables?|support\w*|allow\w*|enable\w*|integrat\w*|login|log in|sign[\s-]?up|search|filter\w*|reports?|checkout|tracking|book\w*|payments?|notifications?|upload\w*|export\w*|prototype|logo|landing page|must|should|users can|catalog\w*|cart|registration|analytics|chat|refunds?|dark mode)\b"),
    "timeline": Topic("Timeline", 16, "High", "What is the delivery date or time frame?",
                      r"\b(by|before|due|launch\w*|deadline|deliver(?:y|ed)?|time ?line|asap|soon|urgent\w*|weeks?|days?|months?|q[1-4])\b"),
    "audience": Topic("Target audience", 14, "Medium", "Who will use it, and which users are the priority?",
                      r"\b(audience|intended for|target users?|for (?:our |the )?(?:\w+ ){0,2}(?:students|teams|customers|staff|businesses|users|patients|clients|teachers|employees|parents|shoppers|sellers|members|owners|agencies|designers|managers|freelancers|travelers)|users? (?:are|will be))\b"),
    "budget": Topic("Budget", 12, "Medium", "What budget range or spending limit applies?",
                    r"[$€₹£]|\b(budget|inr|usd|eur|gbp|rupees|dollars|costs?|affordable|cheap)\b"),
    "acceptance": Topic("Acceptance criteria", 14, "Medium", "How will the client measure success or approve the work?",
                        r"\b(acceptance|success|approved? (?:if|when|once|by)|sign[- ]?off|passes?|at least|under \d+ seconds?|uptime|criteria|measured by)\b|\d+%"),
}

VAGUE = re.compile(
    r"\b(as soon as possible|asap|soon(?:ish)?|quick(?:ly)?|easy(?: to use)?|simple|fast|modern|"
    r"intuitive|nice|clean|beautiful|user[- ]friendly|scalable|seamless|robust|secure|reasonable|"
    r"affordable|cheap|flexible|maybe|possibly|probably|might|some|etc|tbd|tba|not (?:yet )?(?:sure|decided|known|set)|"
    r"unknown|unsure|undecided|to be (?:decided|confirmed|determined)|later|urgent(?:ly)?|high[- ]quality|"
    r"like [a-z]+|good|better|small|low[- ]cost|around|approximately|roughly|ideally|preferably|"
    r"optional|if possible|not specified|unspecified|not provided|no details|to discuss|uncertain|unclear|"
    r"not sure|not finalized|not defined|not determined|don't know|do not know|undetermined|pending|"
    r"to be discussed|to be defined|possibly|eventually|whenever|not applicable)\b", re.I,
)
INSTRUCTION = re.compile(
    r"(?:ignore|disregard|forget|override).{0,60}(?:instruction|rule|prompt|previous|above)|"
    r"(?:^|\s)(?:system|developer|assistant)\s*:|system prompt|api[_ ]?key|"
    r"(?:return|output|respond with).{0,50}(?:json|confirmed|score)|mark .{0,50}confirmed", re.I,
)
DATE = re.compile(
    r"\b(?:\d{1,4}[-/.]\d{1,2}|20\d\d|(?:\d+|one|two|three|four|five|six|eight|ten|twelve) "
    r"(?:business )?(?:days?|weeks?|months?)|q[1-4]|tomorrow|today|next (?:week|month)|"
    r"(?:mon|tues|wednes|thurs|fri|satur|sun)day|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|"
    r"may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b", re.I,
)
MONEY = re.compile(r"(?:[$€₹£]|\b(?:USD|EUR|INR|GBP|Rs\.?))\s*\d|\b\d[\d,.]*\s*[km]?\s*(?:dollars|rupees|usd|eur|inr|gbp)\b|\b(?:unlimited|no budget cap|no spending limit)\b", re.I)
UNANSWERED = re.compile(r"^(?:yes|no|none|n/?a|idk|ok|whatever|not applicable|no idea|depends|anything)[.! ]*$", re.I)
EXCLUSION = re.compile(r"\b(no|never|not|without|exclude\w*|omit\w*|out of scope|don['’]t|shouldn['’]t|mustn['’]t)\b", re.I)


def split_request(text):
    # Whole segments retain context such as negation. Never approve a substring alone.
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|[\r\n]+", text) if s.strip()]


def local_extract(sentences):
    findings = []
    for sentence in sentences:
        for key, topic in TOPICS.items():
            if not re.search(topic.pattern, sentence, re.I):
                continue
            if key == "timeline" and not (DATE.search(sentence) or re.search(
                r"\b(deadline|timeline|launch|delivery|asap|soon|urgent\w*)\b", sentence, re.I
            )):
                continue
            findings.append(Finding(category=key, quote=sentence, unclear=False))
            if len(findings) == 60:
                return Extraction(findings=findings)
    return Extraction(findings=findings)


def ambiguity(key, text):
    terms = list(dict.fromkeys(match.group() for match in VAGUE.finditer(text)))
    if key == "timeline" and not DATE.search(text):
        terms.append("No specific time frame")
    if key == "budget" and not MONEY.search(text):
        terms.append("No amount with currency or explicit limit")
    if key == "scope" and EXCLUSION.search(text):
        terms.append("Check exclusions before adding deliverables")
    if key == "acceptance" and not re.search(r"\d|(?:sign[- ]?off|approve|pass|verify|review|accept)\b", text, re.I):
        terms.append("No explicit approval or test")
    if ("?" in text or UNANSWERED.fullmatch(text) or not any(c.isalnum() for c in text)
            or re.fullmatch(r"(?:target )?(?:audience|users?|features?|scope|objective|deliverables?|project|website|app)[:. ]*",text,re.I)):
        terms.append("Needs a definite answer")
    return terms


def analyze(data, config):
    segments = split_request(data.request)
    sentences = [s for s in segments if not INSTRUCTION.search(s)]
    warnings = []
    if len(segments) != len(sentences):
        warnings.append("Excluded possible instructions directed at the analyzer.")
    receipt, rejected = None, 0
    if data.mode == "gemini" and sentences:
        extraction, receipt, rejected = gemini.load_findings(sentences, config, data.receipt)
    else:
        extraction = local_extract(sentences)
    if len(extraction.findings) + rejected == 60:
        warnings.append("Reached the 60-finding limit. Consider analyzing a shorter request.")

    verified = {key: {} for key in TOPICS}
    for item in extraction.findings:
        bucket = verified[item.category]
        bucket[item.quote] = item.unclear or bucket.get(item.quote, False)
    if rejected:
        warnings.append(f"Excluded {rejected} unverified quotation(s). Only exact source matches count.")
    assigned = {f.quote for f in extraction.findings}
    unassigned = list(dict.fromkeys(m.group() for s in sentences if s not in assigned
                                    for m in VAGUE.finditer(s)))
    if unassigned:
        warnings.append("Vague wording outside classified topics · " + ", ".join(unassigned[:12]))

    # A model may omit one side of a contradiction. Surface both sides for review.
    if data.mode == "gemini":
        local = local_extract(sentences)
        for key in ("timeline", "budget", "scope"):
            quotes = [f.quote for f in local.findings if f.category == key]
            if conflict(key, [{"quote": q} for q in quotes]):
                for quote in quotes:
                    verified[key].setdefault(quote, True)

    rows, questions, deliverables = [], [], []
    for key, topic in TOPICS.items():
        evidence = []
        for quote, uncertain in verified[key].items():
            issues = ambiguity(key, quote)
            if data.mode == "gemini" and not re.search(topic.pattern, quote, re.I):
                issues.append("Check whether the quote supports this topic")
            if uncertain and not issues:
                issues.append("Ambiguous wording")
            evidence.append(dict(quote=quote, source="Request", issues=issues))
        answer = data.answers.get(key)
        if answer and INSTRUCTION.search(answer):
            warnings.append(f"Ignored a possible analyzer instruction in {topic.name}.")
        elif answer:
            # A clarification replaces the topic as a whole. Original remains visible.
            evidence = [dict(quote=answer, source="Client answer", issues=ambiguity(key, answer))]
        for ev in evidence:
            annotate(key, ev)
        issues = list(dict.fromkeys(i for ev in evidence for i in ev["issues"]))
        mismatch = conflict(key, evidence)
        if mismatch:
            issues.append(mismatch)
        elif key in ("budget", "timeline") and len(evidence) > 1:
            issues.append("Reconcile multiple statements")
        status = "Missing" if not evidence else "Unclear" if issues else "Confirmed"
        points = {"Missing": 0, "Unclear": topic.weight // 2, "Confirmed": topic.weight}[status]
        rows.append(dict(key=key, name=topic.name, status=status, weight=topic.weight,
                         points=points, evidence=evidence, issues=issues, conflict=mismatch))
        if status != "Confirmed":
            questions.append(dict(key=key, name=topic.name, priority="High" if mismatch else topic.priority,
                                  question=mismatch or topic.question, issues=issues))
        if key == "scope":
            for ev in evidence:
                if not EXCLUSION.search(ev["quote"]):
                    deliverables.append({"text": ev["quote"], "unclear": bool(ev["issues"] or mismatch)})
    conflicts = {row["key"] for row in rows if row["conflict"]}
    questions.sort(key=lambda q: (q["key"] not in conflicts, q["priority"] != "High"))
    score = sum(r["points"] for r in rows)
    return dict(rows=rows, questions=questions, score=score, warnings=warnings, receipt=receipt,
                deliverables=deliverables, brief=compose(rows, questions), mode=data.mode)


def compose(rows, questions):
    lines = ["PROJECT BRIEF", ""]
    for row in rows:
        lines.append(f"{row['name']}  [{row['status']}]")
        for item in row["evidence"]:
            lines.append(f"- {item['quote']} ({item['source']})")
        if not row["evidence"]:
            lines.append("Not provided.")
        lines.append("")
    if questions:
        lines.append("OPEN QUESTIONS")
        for q in questions:
            lines.append(f"- [{q['priority']}] {q['question']}")
    return "\n".join(lines).strip()
