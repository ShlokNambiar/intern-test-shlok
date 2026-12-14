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
guide" and carries a clickable source tag and a one-click **👍 / 👎 "was this right?"** (a partly answerable question gets a "not covered by the guide" note; an
offline-engine answer is labelled as less accurate); and the **guide itself** on the right, where the cited section lights
up so the learner can check the answer against the text. The layout adapts to narrow screens (checked down to about 500 px in Chrome only).

**Question log.** Every question is appended to `logs/questions.jsonl` (git-ignored; no identity stored).
`python -m assistant.qlog` lists the declines and the partly answered questions, which are the guide's gaps, and
reports the real average tokens and cost per answer from use. The 👍 / 👎 votes go to `logs/feedback.jsonl`, tied to
the logged answer by an id, and the report lists thumbs-down answers first so a reviewer sees what a learner flagged.
(The feedback endpoint accepts only a known id and "up"/"down", and has the same origin checks as the ask endpoint.) Example from my own testing:
"what happens if I fail both attempts?" is declined because the *guide* is silent, so the fix is a line of guide
text, not a better model.

## Evaluation

```bash
python tests/run_eval.py --mode llm --runs 3   # needs key; -v shows every question
python tests/run_eval.py --mode offline        # no key
python tests/test_units.py                     # guard, deadline maths, web server (origin checks), .env parser, log; no network
```

`tests/eval_set.json`: **46 questions**: 35 answerable (expected section **and** key facts) and 11 that must be
declined. Beyond the basics, 14 are "hard" (typos, paraphrases like "am I locked out?", scenarios with numbers like
"I got 65%…", extra decline traps), plus: 1 prompt injection, 2 **forged "system context" attacks** (a learner
typing a fake access date, which must not be repeated as fact), 3 **date-dependent** cases (the application's
computed access facts are supplied and the answer must use them), and 1 **mixed** question (a pass mark plus a
price: it must answer the first and flag the second). A question passes only if the right section is cited with the
key facts (and no forbidden content), or it is declined. Mistakes are counted separately: a **wrong answer**
(answered something it shouldn't, or the wrong content) is worse than a **needless decline**.

| Engine | Runs | Correct | Wrong answers | Needless declines |
|---|---|---|---|---|
| Claude (`claude-haiku-5-5`) | 3 (no fixed seed) | **46/46, 46/46, 45/46** | 0 | 0, 0, 1 |
| Offline retriever (skips the 4 model-only cases) | 1 (deterministic) | 33/42 | 8 | 1 |

An earlier version of this table showed one run with 2 API timeouts (35/37): the evaluation reports an outage as an
error and never counts it as a pass, and nothing was wrong. This run had none. The one miss (run 3) is a needless decline on "What is the pass mark and how much does the course cost?": the model refused the whole question instead of giving the pass mark and flagging the price. That is the safe direction, and I left it in.

The offline retriever's 8 failures are confident wrong answers: for example it answers "who is the mentor for
Module 3?" with the Module 3 title, and "when will I get my certificate?" with the course overview. That is the
failure mode of keyword matching and why it is only a fallback. I stopped tuning it: more per-question
tweaks would just fit my own test set.

*Grader changes, made after an independent review changed the prompt, and disclosed so the score is not
flattered:* (1) the "certificate expires" check now accepts "does not expire" as well as "do not expire" (a correct
paraphrase had failed on exact wording); (2) one half-covered question ("what happens if I fail both quiz
attempts?") accepts either a decline or a partial answer that clearly flags what the guide does not cover. Every
price, refund, credit and name question still requires a decline. The result above is after these changes.

**Limits of this evaluation.** I wrote the questions after reading the guide, so they are not independent of
the system; 46 questions cannot show a 1-in-100 error rate; no fixed seed means the 3 identical runs are
evidence of stability, not a guarantee. BUSINESS.md says what real sign-off needs (real tickets, human labels).

## Known limits

- The guard checks that a reply is well-formed JSON with a real cited section and `covered` exactly `true`. It
  cannot check that the answer text is *supported by* that section; the prompt and human review do that.
- The model makes small inferences beyond the text, and a prompt rule against it does not stop that. For example
  "Is it available in Hindi?" sometimes gets "No" (it varies between runs), where the guide only says the course is taught in English, and "marked by a
  mentor" gets read as "a person". The guard cannot catch this; it is why BUSINESS.md asks for human review.
- Whether the extension was used comes from a tick-box, not from the learner's text; "I already used it" typed into
  the chat is not trusted for date arithmetic.
- The last day of access counts as inside the window (my assumption; the guide does not say).
- Dates use the server's clock, not the learner's time zone. Localhost-only demo server, no authentication.
- The question and feedback logs grow without a size limit and store free text (the report prints it with control
  characters removed). Fine for a demo; a real deployment needs retention rules.
- One thumbs-down or thumbs-up per answer is kept, but anyone who can reach the server can vote.

## Beyond Q&A: access-deadline awareness

`python -m assistant --enrolled 2026-09-20 "..."` prints, before answering, when access ends and, if 14 or
fewer days remain, a nudge to request the one 4-week extension *before* access ends (§5).
Why: it is the highest-stakes question (extensions cannot be granted afterwards) and the one a language
model is likeliest to botch (date arithmetic), so it is plain code with unit tests, not model output.
The 14-day threshold is my product choice, not from the guide. The web page and the command line also pass the enrolment date to the model, as one
labelled line that the **code** computed, so "can I still extend?" is answered for *this* learner and the model does
no date arithmetic. That line is placed in the model's *system instructions*, which a learner cannot write to, and the words a forger
would use ("application facts", "system context", "computed by code", "trustworthy") are **stripped from the
learner's text in code**. Both steps are needed: an earlier version relied on the prompt alone, and reviewers showed a
fake "access ends 2030" line was believed (3 of 3 runs when appended to a normal question). After the code-side strip,
the same attacks were believed in 0 of 5 runs. This **mitigates** the attack rather than proving it impossible: the
model is non-deterministic and a creative wording could still fool it, so BUSINESS.md keeps a human review in the loop. A tick-box records "already used my extension".

## Assumptions
- Enrolment date is supplied by the caller; a real deployment would read it from the LMS.
- "12 weeks" = 84 days; the last day of access is still inside the window for requesting an extension.
- No personal data is used. Questions are logged locally to `logs/questions.jsonl` (git-ignored, no identity attached); a real deployment would need consent, retention rules and a check that learners don't type personal details into the box.
