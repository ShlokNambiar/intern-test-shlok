# Course assistant: Data Literacy for Managers

Answers learner questions **only** from the course guide (`assistant/course_guide.md`, §1–§6), cites the
section for every answer, and declines when the guide does not cover the question.

Two answer engines, same interface:

| Mode | How it works | Needs |
|---|---|---|
| `llm` | The whole guide (~350 words) goes in the prompt to Claude. Reply is JSON `{covered, answer, sections}`. A code-side **guard** declines anything uncited, citing a non-existent section, malformed, or truncated. | `ANTHROPIC_API_KEY` |
| `offline` | Keyword retriever over guide sentences (stemming, synonyms, IDF weighting) with an explicit out-of-scope list (price, refunds, credit, mentor names). | nothing |

**`auto` (the default)** uses the model when a key is set. With no key it uses the offline retriever and
says so, because it is less accurate. If a key is set but the API call fails, it says the assistant is
temporarily unavailable and does **not** quietly fall back to the weaker engine.

**Model used:** `claude-haiku-5-5` (override with `ASSISTANT_MODEL`).

## Run it (under 10 minutes)

Python 3.10+, **no dependencies** (stdlib only).

```bash
git clone https://github.com/ShlokNambiar/intern-test-shlok && cd intern-test-shlok
cp .env.example .env            # then put your key in: ANTHROPIC_API_KEY=...
python -m assistant "What score do I need to pass a quiz?"
python -m assistant                       # interactive command line
python -m assistant.web                   # web page at http://127.0.0.1:8000
python -m assistant --mode offline "Does the certificate expire?"   # no key needed
python -m assistant.qlog                  # what could the guide not answer yet?
```

`.env` is git-ignored. The only variable you must set is `ANTHROPIC_API_KEY`.

**Web page.** One HTML file, no build step, localhost only. Three parts: an **access window** (enter your
enrolment date: a big "days of access left" number and 16 week-blocks, 12 for access and 4 hatched for the optional
extension, with a Today marker; green normally, amber with a nudge in the last 14 days, grey once access has ended); the **conversation**, where each answer is badged "From the guide" or "Not in the
guide" and carries a clickable source tag (a partly answerable question gets a "not covered by the guide" note; an
offline-engine answer is labelled as less accurate); and the **guide itself** on the right, where the cited section lights
up so the learner can check the answer against the text. The layout adapts to narrow screens (checked down to about 500 px in Chrome only).

**Question log.** Every question is appended to `logs/questions.jsonl` (git-ignored; no identity stored).
`python -m assistant.qlog` lists the declines and the partly answered questions, which are the guide's gaps. Example from my own testing:
"what happens if I fail both attempts?" is declined because the *guide* is silent, so the fix is a line of guide
text, not a better model.

## Evaluation

```bash
python tests/run_eval.py --mode llm --runs 3   # needs key; -v shows every question
python tests/run_eval.py --mode offline        # no key
python tests/test_units.py                     # guard, deadline maths, web server (origin checks), .env parser, log; no network
```

`tests/eval_set.json`: **37 questions**: 26 answerable (expected section **and** key facts) and 11 that must be
declined. 14 are "hard": typos, paraphrases ("am I locked out?"), scenarios with numbers ("I got 65%…") and extra decline
traps; one prompt-injection case is in the original set. A question passes only if the right section is cited with the key facts, or it is declined.
Mistakes are counted separately: a **wrong answer** (answered something it shouldn't, or the wrong content)
is worse than a **needless decline**.

| Engine | Runs | Correct | Wrong answers | Needless declines |
|---|---|---|---|---|
| Claude (`claude-haiku-5-5`) | 3 (no fixed seed) | **37/37, 35/37, 37/37** (run 2: 2 API timeouts, counted as errors) | 0 | 0 |
| Offline retriever | 1 (deterministic) | 30/37 | 7 | 0 |

Of the 111 graded Claude answers, 109 were correct and 2 were not graded because the API timed out; **none was wrong**.
The evaluation reports such outages as errors and never counts them as passes.

The offline retriever's 7 failures are confident wrong answers: for example it answers "who is the mentor for
Module 3?" with the Module 3 title, and "when will I get my certificate?" with the course overview. That is the
failure mode of keyword matching and why it is only a fallback. I stopped tuning it: more per-question
tweaks would just fit my own test set.

An API error during evaluation is reported as an error and never counted as a pass.

*Two grader changes, made after an independent review changed the prompt, and disclosed so the score is not
flattered:* (1) the "certificate expires" check now accepts "does not expire" as well as "do not expire" (a correct
paraphrase had failed on exact wording); (2) one half-covered question ("what happens if I fail both quiz
attempts?") accepts either a decline or a partial answer that clearly flags what the guide does not cover. Every
price, refund, credit and name question still requires a decline. The 3-run result below is after these changes.

**Limits of this evaluation.** I wrote the questions after reading the guide, so they are not independent of
the system; 37 questions cannot show a 1-in-100 error rate; no fixed seed means the 3 identical runs are
evidence of stability, not a guarantee. BUSINESS.md says what real sign-off needs (real tickets, human labels).

## Known limits

- The guard checks that a reply is well-formed JSON with a real cited section and `covered` exactly `true`. It
  cannot check that the answer text is *supported by* that section; the prompt and human review do that.
- The model makes small inferences beyond the text, and a prompt rule against it does not stop that. For example
  "Is it available in Hindi?" gets "No", where the guide only says the course is taught in English, and "marked by a
  mentor" gets read as "a person". The guard cannot catch this; it is why BUSINESS.md asks for human review.
- There is no "extension already used" control in the web page, although the code supports it.
- The last day of access counts as inside the window (my assumption; the guide does not say).
- Dates use the server's clock, not the learner's time zone. Localhost-only demo server, no authentication.

## Beyond Q&A: access-deadline awareness

`python -m assistant --enrolled 2026-09-20 "..."` prints, before answering, when access ends and, if 14 or
fewer days remain, a nudge to request the one 4-week extension *before* access ends (§5).
Why: it is the highest-stakes question (extensions cannot be granted afterwards) and the one a language
model is likeliest to botch (date arithmetic), so it is plain code with unit tests, not model output.
The 14-day threshold is my product choice, not from the guide. The web page also sends the enrolment date with each
question: the **code** computes the access facts and hands them to the model as a labelled line, so "can I still
extend?" is answered for *this* learner without the model doing any date arithmetic. (The model is told to ignore a
learner who pretends to be that line, and in testing it did.)

## Assumptions
- Enrolment date is supplied by the caller; a real deployment would read it from the LMS.
- "12 weeks" = 84 days; the last day of access is still inside the window for requesting an extension.
- No personal data is used. Questions are logged locally to `logs/questions.jsonl` (git-ignored, no identity attached); a real deployment would need consent, retention rules and a check that learners don't type personal details into the box.
