# Business note: course assistant

*Assumptions are marked (A). Token counts measured on `claude-haiku-5-5`; prices assumed.*

**1. Who is it for?** Learners on self-paced corporate programmes, and the customers (HR/L&D teams) who pay for
completion. The repeat questions (deadline, certificate, quiz failure) are answerable from one page but
arrive when the learner is stuck, often outside working hours. It removes the wait (mentors reply within 2
working days, §6) and frees mentors for marking and real teaching questions. Most benefit: learners
near their access deadline, and customers with many cohorts and few mentors.

**2. Is it good enough?** Not yet. My 37-question set (Claude: no wrong answers in three runs, offline retriever 30/37) is a smoke
test I wrote myself. Before real learners: (a) 300+ real questions from past support tickets, labelled by a
human, including typos, other languages and adversarial prompts; (b) **zero** wrong answers on
deadlines, certificates and quiz/pass rules; out-of-scope questions (price, refunds, credit) declined in every
case, because a missed decline is itself a confident wrong answer, so each miss gets a person's review;
(c) a review of every citation. The mistake that matters most is the **confident wrong answer** (e.g. wrong certificate
timing → missed deadline, complaint, lost trust). A needless decline costs one human reply, so I would
tune towards declining (and the offline fallback, which is wrong on 7 of 37, must never be shown to learners). In my own run the one "hard" case was a *guide gap*, not a model error: the guide
never says what happens after both quiz attempts fail. Declining was correct; the guide needs a line.

**3. What does it cost?** ≈ 1,100 in + ~90 out tokens (measured over 8 questions: `python tests/measure_tokens.py`) ≈ **$0.0016 (~₹0.13)** per answer at an assumed (A)
$1 / $5 per million tokens; prompt caching would cut input cost further. A human answer: (A) ~3 minutes at
~₹300/hour loaded cost ≈ **₹15**, i.e. ~100× more. At 10,000 questions/month: ~₹1,300 vs ~₹150,000.
This is a ceiling on savings: it assumes every question is deflected, but declines
still reach a person. The real cost is review and maintenance time, not tokens.

**4. What happens when it is wrong?** Detection: every answer shows its section so learners can check;
a "this didn't help / is wrong" button; log all question/answer/section triples (built: `logs/questions.jsonl` + `python -m assistant.qlog`; with consent, no personal
data) and have a person review a weekly random sample plus all thumbs-down and all declines; alert if the
decline rate jumps (guide changed or model drifted). Response: wrong answer on a high-stakes topic → fix the
guide or prompt the same day, add the question to the test set so it cannot regress, and let support contact
affected learners. The code-side guard already declines uncited, malformed or truncated answers, but it checks
format and that the cited section exists, not that the text is truly supported by it; that is what the weekly
human sample is for.

**5. What next (two weeks)?** First, test on real tickets (point 2), because everything else depends on
knowing the true error rate. Second, wire the deadline nudge to real enrolment data and A/B it: does it
raise extension requests made in time (a measurable outcome)? Third, a human hand-off ("ask a mentor")
instead of a bare decline. Not yet: multilingual support or a bigger model.
