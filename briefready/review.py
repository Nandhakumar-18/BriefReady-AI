"""Conservative English review rules. No generated facts enter the brief."""

import hashlib
import re

AMOUNT = re.compile(
    r"(?:[$€₹£]|\b(?:USD|EUR|INR|GBP))\s*[\d,]+(?:\.\d+)?[kKmM]?"
    r"|\b[\d,]+(?:\.\d+)?\s*(?:dollars|rupees|USD|EUR|INR|GBP)\b", re.I)
DEADLINE = re.compile(
    r"\b(?:\d{4}-\d\d?-\d\d?|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"\d+\s+(?:weeks?|days?|months?)|(?:mon|tues|wednes|thurs|fri|satur|sun)day|"
    r"(?:\d{1,2}\s+)?(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"(?:\s+\d{1,2}(?:st|nd|rd|th)?)?(?:,?\s+20\d\d)?)\b", re.I)
NEGATIVE = re.compile(r"\b(?:no|never|not|without|exclud\w*|omit\w*|don['’]t|mustn['’]t|out of scope)\b", re.I)
FEATURE = re.compile(
    r"\b(?:log[ -]?in|sign[ -]?up|registration|search|reports?|checkout|payments?|bookings?|"
    r"notifications?|uploads?|exports?|chat|shopping cart|analytics|refunds?|tracking|dark mode)\b", re.I)
RANGE = re.compile(r"\b(?:between|range|from)\b|\d\s*(?:to|[-–])\s*[$€₹£]", re.I)


def conflict(key, evidence):
    texts = [ev["quote"] for ev in evidence]
    if key in ("budget", "timeline"):
        pattern = AMOUNT if key == "budget" else DEADLINE
        found = {re.sub(r"[\s,]", "", v.lower()) for text in texts
                 if not RANGE.search(text) for v in pattern.findall(text)}
        if len(found) > 1:
            return ("Different amounts appear in the budget. Which limit applies?" if key == "budget"
                    else "Different delivery targets appear. Which deadline applies?")
    if key == "scope":
        positive, negative = set(), set()
        for text in texts:
            for part in re.split(r"[,;.\n]|\b(?:but|however|and)\b", text, flags=re.I):
                features = {re.sub(r"[ -]", "", f.lower()).removesuffix("s") for f in FEATURE.findall(part)}
                (negative if NEGATIVE.search(part) else positive).update(features)
        if positive & negative:
            return "The same feature appears included and excluded. Which scope is correct?"
    return None


def annotate(key, item):
    original = "\n".join((key, item["source"], item["quote"]))
    item["id"] = hashlib.sha256(original.encode()).hexdigest()[:16]
    if re.search(r"\b(optional|nice to have|could|if possible)\b", item["quote"], re.I):
        item["suggested"] = "Low"
    elif re.search(r"\b(must|required|essential|mandatory|critical|deadline)\b", item["quote"], re.I):
        item["suggested"] = "High"
    else:
        item["suggested"] = "Medium"
