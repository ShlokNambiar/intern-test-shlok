import argparse, os, sys
from datetime import date
from . import retrieval, llm, deadline, qlog


def ask(question: str, mode: str, log: bool = True, context: str = ""):
    engine, ans = "offline", None
    if mode != "offline":
        try:
            engine, ans = "llm", llm.answer(question, context=context)
        except Exception as e:
            if mode == "llm":
                raise
            if os.environ.get("ANTHROPIC_API_KEY"):
                # A key is set but the call failed. The keyword fallback is less accurate (it answered
                # 7 of 40 test questions wrongly), so do not quietly guess: say it is unavailable.
                print(f"[llm failed: {e}]", file=sys.stderr)
                engine, ans = "none", retrieval.Answer(
                    False, "The assistant is temporarily unavailable. Please try again in a moment.",
                    reason="llm unavailable")
            else:
                print("[no ANTHROPIC_API_KEY set: using the offline keyword retriever, which is less accurate]",
                      file=sys.stderr)
    if ans is None:
        engine, ans = "offline", retrieval.answer(question)
    ans.engine = engine
    if log:
        ans.log_id = qlog.record(question, ans, engine)
    return ans


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Data Literacy for Managers: course assistant")
    p.add_argument("question", nargs="*", help="omit for interactive mode")
    p.add_argument("--mode", choices=["auto", "llm", "offline"], default="auto")
    p.add_argument("--enrolled", help="your enrolment date YYYY-MM-DD, to get deadline help")
    p.add_argument("--extension-used", action="store_true")
    a = p.parse_args(argv)
    llm.load_env()
    try:
        enrolled = deadline.parse_date(a.enrolled) if a.enrolled else None
    except ValueError:
        p.error("--enrolled must be a real past date like 2026-09-20")
    banner = deadline.message(enrolled, extension_used=a.extension_used) if enrolled else ""
    if banner:
        print(banner)

    def one(q):
        r = ask(q, a.mode, context=banner)
        print(r.text)
        if r.not_covered:
            print(f"Not covered by the guide: {r.not_covered}")
    if a.question:
        one(" ".join(a.question))
    else:
        print("Ask about the course (blank line to quit).")
        while (q := input("> ").strip()):
            one(q)


if __name__ == "__main__":
    main()
