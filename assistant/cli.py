import argparse, sys
from datetime import date
from . import retrieval, llm, deadline


def ask(question: str, mode: str):
    if mode == "offline":
        return retrieval.answer(question)
    try:
        return llm.answer(question)
    except Exception as e:  # network/API problem: fall back rather than guess
        if mode == "llm":
            raise
        print(f"[llm unavailable: {e}; using offline retriever]", file=sys.stderr)
        return retrieval.answer(question)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Data Literacy for Managers: course assistant")
    p.add_argument("question", nargs="*", help="omit for interactive mode")
    p.add_argument("--mode", choices=["auto", "llm", "offline"], default="auto")
    p.add_argument("--enrolled", help="your enrolment date YYYY-MM-DD, to get deadline help")
    p.add_argument("--extension-used", action="store_true")
    a = p.parse_args(argv)
    llm.load_env()
    enrolled = date.fromisoformat(a.enrolled) if a.enrolled else None
    if enrolled:
        print(deadline.message(enrolled, extension_used=a.extension_used))

    def one(q):
        r = ask(q, a.mode)
        print(r.text)
    if a.question:
        one(" ".join(a.question))
    else:
        print("Ask about the course (blank line to quit).")
        while (q := input("> ").strip()):
            one(q)


if __name__ == "__main__":
    main()
