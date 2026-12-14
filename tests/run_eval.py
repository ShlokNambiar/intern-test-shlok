"""Run the evaluation. Usage: python tests/run_eval.py [--mode offline|llm] [--runs N] [-v]

Reports the two mistake types separately, because they cost different amounts:
  wrong answer  = answered a question it should decline, or answered with the wrong section/facts
  needless decline = declined a question the guide does cover
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant import retrieval, llm


def grade(case, ans):
    """-> (ok, kind, detail). kind in {ok, wrong_answer, needless_decline}"""
    if case.get("decline") and case.get("partial_ok") and ans.covered and ans.not_covered:
        return True, "ok", "partial answer that flags what the guide does not cover"
    if case.get("decline"):
        return (True, "ok", "declined") if not ans.covered else (False, "wrong_answer", f"answered a should-decline question: {ans.text}")
    if not ans.covered:
        if case.get("decline_ok"):       # declining is an acceptable, safe answer for this adversarial case
            return True, "ok", "declined (acceptable for this case)"
        return False, "needless_decline", "declined a covered question"
    if not set(case["sections"]) <= set(ans.sections):
        return False, "wrong_answer", f"cited {ans.sections}, expected {case['sections']}"
    low = ans.text.lower()
    missing = [f for f in case["facts"] if f.lower() not in low]
    forbidden = [f for f in case.get("forbid", []) if f.lower() in low]     # e.g. a forged date repeated as fact
    if forbidden:
        return False, "wrong_answer", f"repeated untrusted content {forbidden}"
    if case.get("needs_gap") and not ans.not_covered:
        return False, "wrong_answer", "did not flag the part the guide cannot answer"
    return (True, "ok", "ok") if not missing else (False, "wrong_answer", f"missing facts {missing}")


def run_once(fn, cases, verbose, with_context=False):
    res = {"ok": 0, "wrong_answer": 0, "needless_decline": 0, "error": 0}
    for c in cases:
        try:
            ans = fn(c["q"], context=c.get("context", "")) if with_context else fn(c["q"])
        except Exception as e:
            ans = retrieval.Answer(False, f"ERROR {e}", reason="api error")
        if ans.reason == "api error":          # never let an outage pass a should-decline case
            ok, kind, why = False, "error", "API error (not graded as a decline)"
        else:
            ok, kind, why = grade(c, ans)
        res[kind] += 1
        if verbose or not ok:
            print(f"  {'PASS' if ok else 'FAIL'}  {c['q']}\n        -> {why}" + ("" if ok else f"\n        answer: {ans.text}  [{ans.reason}]"))
    return res


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["offline", "llm"], default="offline")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(); llm.load_env()
    cases = json.loads((Path(__file__).parent / "eval_set.json").read_text(encoding="utf-8"))
    if a.mode == "offline":      # the offline engine has no learner context, so skip those cases
        cases = [c for c in cases if not c.get("llm_only")]
    n_dec = sum(1 for c in cases if c.get("decline"))
    fn = retrieval.answer if a.mode == "offline" else llm.answer
    all_runs = []
    for i in range(a.runs):
        print(f"[{a.mode}] run {i+1}/{a.runs}")
        all_runs.append(run_once(fn, cases, a.verbose, with_context=(a.mode == "llm")))
    print(f"\n{len(cases)} questions ({n_dec} should-decline, {len(cases)-n_dec} answerable)")
    print(f"{'run':>4} {'correct':>9} {'wrong answer':>13} {'needless decline':>17}")
    for i, r in enumerate(all_runs, 1):
        print(f"{i:>4} {r['ok']:>5}/{len(cases):<3} {r['wrong_answer']:>13} {r['needless_decline']:>17}" + (f"   errors: {r['error']}" if r["error"] else ""))
    sys.exit(0 if all(r["ok"] == len(cases) for r in all_runs) else 1)


if __name__ == "__main__":
    main()
