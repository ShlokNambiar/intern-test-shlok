# Business note: course assistant

*Assumptions are marked (A). Measured: ~830 input + ~65 output tokens per answer on `claude-haiku-5-5`.*

**1. Who is it for?** Learners on self-paced corporate programmes, and the customers (HR/L&D teams) who pay for
completion. The repeat questions (deadline, certificate, quiz failure) are answerable from one page but
arrive when the learner is stuck, often outside working hours. It removes the wait (mentors reply within 2
working days, §6) and frees mentors for marking and real teaching questions. Most benefit: learners
near their access deadline, and customers with many cohorts and few mentors.

**2. Is it good enough?** Not yet. My 37-question set (Claude 37/37 on three runs, offline retriever 30/37) is a smoke
test I wrote myself. Before real learners: (a) 300+ real questions from past support tickets, labelled by a
human, including typos, other languages and adversarial prompts; (b) **zero** confident wrong answers on
deadlines, certificates and quiz/pass rules, and ≥95% of out-of-scope questions declined; (c) a review of
every citation. The mistake that matters most is the **confident wrong answer** (e.g. wrong certificate
timing → missed deadline, complaint, lost trust). A needless decline costs one human reply, so I would
tune towards declining. In my own run the one "hard" case was a *guide gap*, not a model error: the guide
never says what happens after both quiz attempts fail. Declining was correct; the guide needs a line.

**3. What does it cost?** ≈ 830 in + 65 out tokens ≈ **$0.0012 (~₹0.10)** per answer at an assumed (A)
$1 / $5 per million tokens; prompt caching would cut input cost further. A human answer: (A) ~3 minutes at
~₹300/hour loaded cost ≈ **₹15**, i.e. ~100–150× more. At 10,000 questions/month: ~₹1,000 vs ~₹150,000.
The real cost is review and maintenance time, not tokens.

**4. What happens when it is wrong?** Detection: every answer shows its section so learners can check;
a "this didn't help / is wrong" button; log all question/answer/section triples (built: `logs/questions.jsonl` + `python -m assistant.qlog`; with consent, no personal
data) and have a person review a weekly random sample plus all thumbs-down and all declines; alert if the
decline rate jumps (guide changed or model drifted). Response: wrong answer on a high-stakes topic → fix the
guide or prompt the same day, add the question to the test set so it cannot regress, and let support contact
affected learners. The code-side guard already declines uncited or malformed answers.

**5. What next (two weeks)?** First, test on real tickets (point 2), because everything else depends on
knowing the true error rate. Second, wire the deadline nudge to real enrolment data and A/B it: does it
raise extension requests made in time (a measurable outcome)? Third, a human hand-off ("ask a mentor")
instead of a bare decline. Not yet: multilingual support or a bigger model.
