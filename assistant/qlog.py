"""Local question log + 'what can't the guide answer yet?' report.

Logs question, whether it was answered, the cited sections and which engine, to
logs/questions.jsonl (git-ignored). No learner identity is stored: questions are free text,
so a real deployment should also scrub or warn about personal details typed into them.

    python -m assistant.qlog            # report
"""
import json, sys, time
from collections import Counter
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "logs" / "questions.jsonl"


def record(question: str, ans, engine: str, path: Path = LOG) -> None:
    path.parent.mkdir(exist_ok=True)
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "q": question, "covered": ans.covered,
           "sections": ans.sections, "reason": ans.reason, "engine": engine,
           "not_covered": getattr(ans, "not_covered", "")}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def report(path: Path = LOG) -> str:
    if not path.exists():
        return "No questions logged yet."
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    declined = [r for r in rows if not r["covered"]]
    partial = [r for r in rows if r["covered"] and r.get("not_covered")]
    out = [f"{len(rows)} questions, {len(declined)} declined ({100*len(declined)//len(rows)}%), "
           f"{len(partial)} only partly answered."]
    secs = Counter(s for r in rows for s in r["sections"])
    out.append("Sections cited: " + ", ".join(f"{s} x{n}" for s, n in sorted(secs.items())))
    out.append("\nQuestions the guide could not answer (candidates for new guide text or a human):")
    for q, n in Counter(r["q"].strip().lower() for r in declined).most_common():
        out.append(f"  {n}x  {q}")
    if partial:
        out.append("\nPartly answered (the guide is missing this part):")
        for r in partial:
            out.append(f"  - {r['q'].strip()}  ->  missing: {r['not_covered']}")
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(report())
