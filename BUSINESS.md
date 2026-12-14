# Business note: course assistant

*(A) = my assumption. Token counts measured on `claude-haiku-5-5` (`python tests/measure_tokens.py`); prices assumed.*

**1. Who is it for?** Learners on self-paced corporate programmes, and the customers (HR/L&D teams) who pay for
completion. The repeat questions (deadline, certificate, quiz failure) are answerable from one page but arrive when
the learner is stuck, often out of hours. Mentors reply within 2 working days (§6), so the learner waits, and
mentors spend time on FAQs instead of marking and real teaching questions. It helps most learners near their access
deadline, and customers with many cohorts and few mentors.

**2. Is it good enough?** Not yet. My 43-question set is a smoke test I wrote myself (Claude: no wrong answers
in three runs; offline retriever 32/40). Before real learners: (a) 300+ real questions from
past support tickets, labelled by a human, including typos, other languages and adversarial prompts; (b) **zero**
wrong answers on deadlines, certificates and quiz/pass rules; every price, refund or credit question declined,
with each miss reviewed by a person, because a missed decline is itself a confident wrong answer; (c) citations
spot-checked. The mistake that matters most is the **confident wrong answer** (wrong certificate timing → missed
deadline, complaint, lost trust). A needless decline costs one human reply, so I tune towards declining. The
offline keyword engine (wrong on 7 of 40) is for demos only; production runs model-only.

**3. What does it cost, and what is it worth?** ≈ 1,100 input + ~90 output tokens ≈ **$0.0016 (~₹0.13)** per
answer at assumed (A) $1 / $5 per million tokens. A human answer: (A) ~3 minutes at ~₹300/hour ≈ **₹15**, about
100× more. Worked example at 10,000 questions a month, where (A) 40% are repeat FAQs the guide answers: 4,000
deflected × ₹15 ≈ ₹60,000 saved, against ≈ ₹1,300 of model cost and (A) ~5 hours of review ≈ ₹1,500, so about
**₹57,000 a month net**. If only 20% deflect, about ₹27,000. Declines and partial answers still reach a person,
and the real running cost is review time, not tokens.

**4. What happens when it is wrong?** Detection: every answer shows its section so learners can check it, and has a 👍 / 👎
"was this right?" button (built; thumbs-downs are listed first in `python -m assistant.qlog`); I log every question and
answer, and a person reviews a weekly
random sample plus every decline and partial answer; alert if the decline rate jumps (the guide changed or the
model drifted). The guard rejects uncited, malformed or truncated answers, but it checks form, not truth, so the
human sample is the real safety net. Response: wrong answer on a high-stakes topic → fix the guide or prompt the
same day, add the question to the test set so it cannot regress, and let support contact affected learners.

**5. What next?** **Launch in shadow mode first:** for two weeks the assistant only drafts replies and a mentor
approves or edits them; go live only if mentors accept ≥95% of drafts unchanged and none is a high-stakes error.
That is cheap, builds the real labelled test set for point 2, and measures the true deflection rate in point 3.
Then wire the access panel to real enrolment data and test whether it raises extension requests made in time.
Not yet: more languages, a bigger model, a dashboard.
