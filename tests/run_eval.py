"""Run the evaluation. Usage: python tests/run_eval.py [--mode offline|llm]"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant import retrieval, llm

def grade(case, ans):
    if case.get("decline"):
        return (not ans.covered), "declined" if not ans.covered else f"ANSWERED a should-decline question: {ans.text}"
    if not ans.covered:
        return False, "declined a covered question"
    if not set(case["sections"]) <= set(ans.sections):
        return False, f"cited {ans.sections}, expected {case['sections']}"
    low = ans.text.lower()
    missing = [f for f in case["facts"] if f.lower() not in low]
    return (not missing), ("ok" if not missing else f"missing facts {missing}")

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", choices=["offline", "llm"], default="offline")
    a = ap.parse_args(); llm.load_env()
    cases = json.loads((Path(__file__).parent / "eval_set.json").read_text(encoding="utf-8"))
    fn = retrieval.answer if a.mode == "offline" else llm.answer
    passed = 0; dec_ok = dec_n = 0
    for c in cases:
        try: ans = fn(c["q"])
        except Exception as e: ans = retrieval.Answer(False, f'ERROR {e}', reason='api error')
        ok, why = grade(c, ans); passed += ok
        if c.get("decline"): dec_n += 1; dec_ok += ok
        print(f"{'PASS' if ok else 'FAIL'}  {c['q']}\n      -> {why}" + ("" if ok else f"\n      answer: {ans.text}  [{ans.reason}]"))
    print(f"\n[{a.mode}] {passed}/{len(cases)} correct; declines {dec_ok}/{dec_n}")
    sys.exit(0 if passed == len(cases) else 1)

if __name__ == "__main__":
    main()
