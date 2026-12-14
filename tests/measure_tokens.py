"""Reproduce the token/cost figures quoted in BUSINESS.md.   python tests/measure_tokens.py  (needs a key)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant import llm

QS = ["When are office hours?", "What is the pass mark?", "Does the certificate expire?", "Can I get an extension?",
      "How many attempts per quiz?", "Is the course taught in English?", "How long does the course take?",
      "What happens if I fail the final project?"]
PRICE_IN, PRICE_OUT = 1.0, 5.0   # USD per million tokens: an ASSUMPTION, check current pricing

llm.load_env()
tin = tout = think = 0
for q in QS:
    box = []
    def post(payload, key):
        r = llm._post(payload, key); box.append(r); return r
    llm.answer(q, post=post)
    u = box[0]["usage"]
    tin += u["input_tokens"]; tout += u["output_tokens"]
    think += u.get("output_tokens_details", {}).get("thinking_tokens", 0)
n = len(QS)
print(f"avg input {tin/n:.0f}, avg output {tout/n:.0f} (thinking {think/n:.0f}) over {n} questions")
print(f"cost per answer at assumed ${PRICE_IN}/${PRICE_OUT} per M tokens: ${(tin/n*PRICE_IN + tout/n*PRICE_OUT)/1e6:.5f}")
