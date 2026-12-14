# Business note: course assistant

*(A) = my assumption. Tokens measured on `claude-haiku-5-5` (`python tests/measure_tokens.py`); prices assumed.*

**1. Who is it for?** Learners on self-paced corporate programmes, and the HR/L&D teams who pay for completion.
The repeat questions (deadline, certificate, quiz failure) are answerable from one page but arrive when the learner
is stuck, often out of hours. Mentors reply within 2 working days (§6), so learners wait and mentors spend time on
FAQs instead of marking. It helps most near an access deadline, and where cohorts are many and mentors few.

**2. Is it good enough?** Not yet. My 46-question set is a smoke test I wrote myself (Claude: no wrong answers in
three runs; offline retriever 33/42). Before real learners: (a) 300+ real, human-labelled questions from past support
tickets, including typos, other languages and adversarial prompts; (b) **zero** wrong answers on deadlines,
certificates and pass rules, and every price, refund or credit question declined, each miss reviewed by a person;
(c) citations spot-checked. The worst mistake is the **confident wrong answer** (wrong certificate timing, missed
deadline, lost trust); a needless decline costs one human reply, so I tune towards declining. The offline engine
(wrong on 8 of 42) is demo-only; production runs model-only.

**3. What does it cost, and what is it worth?** About 1,100 input + 90 output tokens ≈ **$0.0016 (~₹0.13)** per
answer at assumed (A) $1 / $5 per million tokens, against (A) ~₹15 for a human reply (3 minutes at ₹300/hour):
roughly 100× cheaper. At (A) 10,000 questions a month, 40% repeat FAQs: 4,000 deflected × ₹15 ≈ ₹60,000 saved,
minus model ≈ ₹1,300 and review ≈ ₹6,000 ((A) 2,000 declines or partial answers at ~30 seconds each, plus a weekly
sample, ~20 hours) = **≈ ₹53,000 a month**; ≈ ₹23,000 at 20% deflection. Declines still reach a person, so the real
cost is review time.

**4. What happens when it is wrong?** Learners see the cited section and can press thumbs up/down on every answer
(built; thumbs-down answers are listed first by `python -m assistant.qlog`). Every question and answer is logged; a
person reviews a weekly random sample plus every decline and partial answer, and we alert if the decline rate jumps
(the guide changed or the model drifted). The guard rejects uncited, malformed or truncated answers but checks form,
not truth, so human review is the real safety net. Response: fix the guide or prompt the same day, add the question
to the test set so it cannot regress, and have support contact affected learners.

**5. What next?** **Shadow mode first:** for two weeks the assistant only drafts replies and a mentor approves or
edits them; go live only if mentors accept ≥95% of drafts unchanged and none is a high-stakes error. That is cheap,
builds the labelled set for point 2, and measures the true deflection for point 3. Then wire the access panel to
real enrolment data and test whether it raises extension requests made in time. Not yet: more languages, a bigger
model, a dashboard.
