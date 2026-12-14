"""Local question log, learner feedback (thumbs up/down) and the 'what can't the guide answer yet?' report.

Logs question, the answer given, whether it was answered, the cited sections, which engine and the tokens used to
logs/questions.jsonl; thumbs go to logs/feedback.jsonl (both git-ignored). No learner identity is stored: questions
are free text, so a real deployment should also warn learners not to type personal details.

    python -m assistant.qlog            # report
"""
import json, re, sys, time, uuid
from collections import Counter
from pathlib import Path

PRICE_IN, PRICE_OUT = 1.0, 5.0     # USD per million tokens: an ASSUMPTION, check current pricing
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG = LOG_DIR / "questions.jsonl"
FEEDBACK = LOG_DIR / "feedback.jsonl"
ID_RE = re.compile(r"^[0-9a-f]{12}$")


def _clean(text: str, limit: int = 200) -> str:
    """One printable line: drop control characters (newlines, ANSI escapes) so a logged question cannot forge report rows."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f]+", " ", str(text)).strip()[:limit]


def _append(path: Path, row: dict) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def record(question: str, ans, engine: str, path: Path | None = None) -> str:
    """Append one question/answer row and return its id (so a thumbs-down can point at it)."""
    rid = uuid.uuid4().hex[:12]
    _append(path or LOG, {"id": rid, "t": time.strftime("%Y-%m-%dT%H:%M:%S"), "q": question,
                          "answer": ans.text[:600], "covered": ans.covered, "sections": ans.sections,
                          "reason": ans.reason, "engine": engine, "not_covered": getattr(ans, "not_covered", ""),
                          "usage": getattr(ans, "usage", {})})
    return rid


def record_feedback(rid, vote, path: Path | None = None, log_path: Path | None = None) -> bool:
    """Store a thumbs up/down for a logged answer. False (and nothing stored) for a bad vote or unknown id."""
    if vote not in ("up", "down") or not isinstance(rid, str) or not ID_RE.match(rid):
        return False
    if not any(r.get("id") == rid for r in _rows(log_path or LOG)):
        return False
    if any(v.get("id") == rid for v in _rows(path or FEEDBACK)):
        return True                      # one vote per answer: repeats are accepted but ignored
    _append(path or FEEDBACK, {"id": rid, "vote": vote, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return True


def report(path: Path | None = None, feedback_path: Path | None = None) -> str:
    rows = _rows(path or LOG)
    if not rows:
        return "No questions logged yet."
    declined = [r for r in rows if not r["covered"]]
    partial = [r for r in rows if r["covered"] and r.get("not_covered")]
    out = [f"{len(rows)} questions, {len(declined)} declined ({100*len(declined)//len(rows)}%), "
           f"{len(partial)} only partly answered."]
    used = [r["usage"] for r in rows if r.get("usage", {}).get("input")]
    if used:
        n = len(used)
        tin, tout = sum(u["input"] for u in used) / n, sum(u["output"] for u in used) / n
        out.append(f"Model calls: {n}. Average {tin:.0f} input + {tout:.0f} output tokens "
                   f"= ${(tin * PRICE_IN + tout * PRICE_OUT) / 1e6:.4f} per answer "
                   f"(at an assumed ${PRICE_IN:g}/${PRICE_OUT:g} per million tokens).")
    secs = Counter(s for r in rows for s in r["sections"])
    out.append("Sections cited: " + ", ".join(f"{s} x{n}" for s, n in sorted(secs.items())))
    votes = _rows(feedback_path or FEEDBACK)
    if votes:
        up = sum(1 for v in votes if v["vote"] == "up")
        out.append(f"\nLearner feedback: {up} thumbs up, {len(votes) - up} thumbs down.")
        by_id = {r.get("id"): r for r in rows}
        down = [by_id[v["id"]] for v in votes if v["vote"] == "down" and v["id"] in by_id]
        if down:
            out.append("Answers a learner marked wrong (review these first):")
            for r in down:
                out.append(f"  - Q: {_clean(r['q'])}\n    A: {_clean(r.get('answer', ''))}")
    out.append("\nQuestions the guide could not answer (candidates for new guide text or a human):")
    for q, n in Counter(_clean(r["q"]).lower() for r in declined).most_common():
        out.append(f"  {n}x  {q}")
    if partial:
        out.append("\nPartly answered (the guide is missing this part):")
        for r in partial:
            out.append(f"  - {_clean(r['q'])}  ->  missing: {_clean(r['not_covered'])}")
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(report())
