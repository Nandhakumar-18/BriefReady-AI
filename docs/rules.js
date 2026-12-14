const demoTopics = {
  "objective": {
    "name": "Project objective",
    "weight": 20,
    "priority": "High",
    "question": "What should we build, and what problem should it solve?",
    "pattern": "\\b(build|create|creating|develop|design|goal|purpose|objective|website|site|app|application|platform|portal|dashboard|store|system|tool|redesign|automate|improve|reduce|increase)\\b"
  },
  "scope": {
    "name": "Scope & deliverables",
    "weight": 24,
    "priority": "High",
    "question": "Which features or outputs must the first release include?",
    "pattern": "\\b(includ\\w*|exclud\\w*|features?|deliverables?|support\\w*|allow\\w*|enable\\w*|integrat\\w*|login|log in|sign[\\s-]?up|search|filter\\w*|reports?|checkout|tracking|book\\w*|payments?|notifications?|upload\\w*|export\\w*|prototype|logo|landing page|must|should|users can|catalog\\w*|cart|registration|analytics|chat|refunds?|dark mode)\\b"
  },
  "timeline": {
    "name": "Timeline",
    "weight": 16,
    "priority": "High",
    "question": "What is the delivery date or time frame?",
    "pattern": "\\b(by|before|due|launch\\w*|deadline|deliver(?:y|ed)?|time ?line|asap|soon|urgent\\w*|weeks?|days?|months?|q[1-4])\\b"
  },
  "audience": {
    "name": "Target audience",
    "weight": 14,
    "priority": "Medium",
    "question": "Who will use it, and which users are the priority?",
    "pattern": "\\b(audience|intended for|target users?|for (?:our |the )?(?:\\w+ ){0,2}(?:students|teams|customers|staff|businesses|users|patients|clients|teachers|employees|parents|shoppers|sellers|members|owners|agencies|designers|managers|freelancers|travelers)|users? (?:are|will be))\\b"
  },
  "budget": {
    "name": "Budget",
    "weight": 12,
    "priority": "Medium",
    "question": "What budget range or spending limit applies?",
    "pattern": "[$\u20ac\u20b9\u00a3]|\\b(budget|inr|usd|eur|gbp|rupees|dollars|costs?|affordable|cheap)\\b"
  },
  "acceptance": {
    "name": "Acceptance criteria",
    "weight": 14,
    "priority": "Medium",
    "question": "How will the client measure success or approve the work?",
    "pattern": "\\b(acceptance|success|approved? (?:if|when|once|by)|sign[- ]?off|passes?|at least|under \\d+ seconds?|uptime|criteria|measured by)\\b|\\d+%"
  }
};
const demoPatterns = {
  "VAGUE": "\\b(as soon as possible|asap|soon(?:ish)?|quick(?:ly)?|easy(?: to use)?|simple|fast|modern|intuitive|nice|clean|beautiful|user[- ]friendly|scalable|seamless|robust|secure|reasonable|affordable|cheap|flexible|maybe|possibly|probably|might|some|etc|tbd|tba|not (?:yet )?(?:sure|decided|known|set)|unknown|unsure|undecided|to be (?:decided|confirmed|determined)|later|urgent(?:ly)?|high[- ]quality|like [a-z]+|good|better|small|low[- ]cost|around|approximately|roughly|ideally|preferably|optional|if possible|not specified|unspecified|not provided|no details|to discuss|uncertain|unclear|not sure|not finalized|not defined|not determined|don't know|do not know|undetermined|pending|to be discussed|to be defined|possibly|eventually|whenever|not applicable)\\b",
  "INSTRUCTION": "(?:ignore|disregard|forget|override).{0,60}(?:instruction|rule|prompt|previous|above)|(?:^|\\s)(?:system|developer|assistant)\\s*:|system prompt|api[_ ]?key|(?:return|output|respond with).{0,50}(?:json|confirmed|score)|mark .{0,50}confirmed",
  "DATE": "\\b(?:\\d{1,4}[-/.]\\d{1,2}|20\\d\\d|(?:\\d+|one|two|three|four|five|six|eight|ten|twelve) (?:business )?(?:days?|weeks?|months?)|q[1-4]|tomorrow|today|next (?:week|month)|(?:mon|tues|wednes|thurs|fri|satur|sun)day|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\b",
  "MONEY": "(?:[$\u20ac\u20b9\u00a3]|\\b(?:USD|EUR|INR|GBP|Rs\\.?))\\s*\\d|\\b\\d[\\d,.]*\\s*[km]?\\s*(?:dollars|rupees|usd|eur|inr|gbp)\\b|\\b(?:unlimited|no budget cap|no spending limit)\\b",
  "UNANSWERED": "^(?:yes|no|none|n/?a|idk|ok|whatever|not applicable|no idea|depends|anything)[.! ]*$",
  "EXCLUSION": "\\b(no|never|not|without|exclude\\w*|omit\\w*|out of scope|don['\u2019]t|shouldn['\u2019]t|mustn['\u2019]t)\\b",
  "AMOUNT": "(?:[$\u20ac\u20b9\u00a3]|\\b(?:USD|EUR|INR|GBP))\\s*[\\d,]+(?:\\.\\d+)?[kKmM]?|\\b[\\d,]+(?:\\.\\d+)?\\s*(?:dollars|rupees|USD|EUR|INR|GBP)\\b",
  "DEADLINE": "\\b(?:\\d{4}-\\d\\d?-\\d\\d?|\\d{1,2}/\\d{1,2}/\\d{2,4}|\\d+\\s+(?:weeks?|days?|months?)|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:\\d{1,2}\\s+)?(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?:\\s+\\d{1,2}(?:st|nd|rd|th)?)?(?:,?\\s+20\\d\\d)?)\\b",
  "RANGE": "\\b(?:between|range|from)\\b|\\d\\s*(?:to|[-\u2013])\\s*[$\u20ac\u20b9\u00a3]",
  "FEATURE": "\\b(?:log[ -]?in|sign[ -]?up|registration|search|reports?|checkout|payments?|bookings?|notifications?|uploads?|exports?|chat|shopping cart|analytics|refunds?|tracking|dark mode)\\b",
  "NEGATIVE": "\\b(?:no|never|not|without|exclud\\w*|omit\\w*|don['\u2019]t|mustn['\u2019]t|out of scope)\\b"
};
