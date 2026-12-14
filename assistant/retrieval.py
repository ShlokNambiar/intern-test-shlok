"""Offline answerer: keyword retrieval over guide sentences, with an explicit decline path.

No model needed. Deliberately conservative: when unsure it declines, because a wrong
answer about a deadline or certificate is worse than no answer.
"""
import math, re
from collections import Counter
from dataclasses import dataclass, field
from .guide import sentence_units

STOP = set("""a an the is are was were be been do does did can could i my me we our you your it its
of to in on at for from and or if what when how which who whom whose will would should this that
there their they them about any as by with get got have has had not no so than then""".split())

# map learner wording onto the guide's wording
SYNONYMS = {
    "deadline": ["access", "week", "enrolment"], "expire": ["access", "end"], "expires": ["access", "end"],
    "extend": ["extension"], "extra": ["extension"], "longer": ["extension"],
    "fail": ["pass", "mark"], "failed": ["pass", "mark"], "failing": ["pass", "mark"],
    "retake": ["attempt", "resubmitted"], "retry": ["attempt", "resubmitted"], "resit": ["attempt"],
    "score": ["mark", "pass"], "grade": ["mark", "pass"], "passing": ["pass", "mark"],
    "cert": ["certificate"], "diploma": ["certificate"], "proof": ["verify", "certificate"],
    "employer": ["employers", "verify"], "long": ["week", "hours"], "duration": ["week", "hours"],
    "time": ["hours", "week"], "hours": ["hours", "week"],
    "support": ["learner", "support"], "broken": ["technical"], "bug": ["technical"],
    "video": ["video", "technical"], "forum": ["forum"], "question": ["forum", "mentors"],
    "language": ["english", "taught"], "order": ["order", "any"], "topics": ["module"],
    "syllabus": ["module"], "curriculum": ["module"], "project": ["project", "final"],
    "quiz": ["quiz"], "quizzes": ["quiz"], "attempts": ["attempt"],
}

# Topics the guide explicitly does not cover. Matching one of these and nothing strong in
# scope => decline. Patterns are word-boundary regexes.
OUT_OF_SCOPE = {
    "price": r"\b(price|prices|cost|costs|fee|fees|pay|paid|payment|pricing|discount|free|how much)\b",
    "refund": r"\b(refund|refunds|money back|cancel|cancellation)\b",
    "university credit": r"\b(credit|credits|ects|accredited|accreditation|degree|transfer)\b",
    "mentor names": r"\b(name|names|named)\b.*\bmentors?\b|\bmentors?\b.*\b(name|names|named)\b|\bwho (is|are)\b.*\b(mentor|mentors|instructor|teacher|tutor)\b",
}


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def tokens(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def expand(question: str) -> set[str]:
    toks = set(tokens(question))
    for w in re.findall(r"[a-z]+", question.lower()):
        for syn in SYNONYMS.get(w, []):
            toks.add(_stem(syn))
    return toks


@dataclass
class Answer:
    covered: bool
    text: str
    sections: list[str] = field(default_factory=list)
    reason: str = ""
    engine: str = ""
    not_covered: str = ""   # part of a mixed question the guide cannot answer
    log_id: str = ""        # id of the logged row, so feedback can point at this answer
    usage: dict = field(default_factory=dict)   # tokens used by the model call, if any


DECLINE = "I can't find that in the course guide, so I won't guess."


def answer(question: str, min_score: float = 1.5) -> Answer:
    q = question.strip()
    if not q:
        return Answer(False, "Please type a question.", reason="empty")

    oos = [t for t, pat in OUT_OF_SCOPE.items() if re.search(pat, q.lower())]
    qt = expand(q)
    units = sentence_units()
    df = Counter(w for _, sent in units for w in set(tokens(sent)))
    scored = []
    for sec, sent in units:
        st = set(tokens(sent))
        overlap = qt & st
        # IDF weight: words that appear in few sentences are the informative ones
        score = sum(math.log(1 + len(units) / df[w]) for w in overlap)
        scored.append((score, sec, sent))
    scored.sort(key=lambda x: -x[0])
    best = scored[0][0]

    if oos and best < 4.5:  # an out-of-scope word with only weak in-scope support
        return Answer(False, DECLINE, reason=f"out-of-scope topic: {', '.join(oos)}")
    if best < min_score:
        return Answer(False, DECLINE, reason=f"no sentence scored above {min_score} (best {best:.1f})")

    chosen = [s for s in scored[:2] if s[0] >= max(min_score, 0.6 * best)]
    secs = sorted({s[1] for s in chosen})
    body = " ".join(s[2] for s in sorted(chosen, key=lambda x: x[1]))
    return Answer(True, f"{body} ({', '.join(secs)})", secs, reason=f"best score {best:.1f}")
