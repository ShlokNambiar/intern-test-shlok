# Course assistant: Data Literacy for Managers

Answers learner questions **only** from the course guide (`assistant/course_guide.md`, §1–§6), cites the
section for every answer, and declines when the guide does not cover the question.

Two answer engines, same interface:

| Mode | How it works | Needs |
|---|---|---|
| `llm` (default when a key exists) | The whole guide (~350 words) goes in the prompt to Claude. Reply is JSON `{covered, answer, sections}`. A code-side **guard** declines anything uncited, citing a non-existent section, malformed, or truncated. | `ANTHROPIC_API_KEY` |
| `offline` | Keyword retriever over guide sentences (stemming, synonyms, IDF weighting) with an explicit out-of-scope list (price, refunds, credit, mentor names). | nothing |

`auto` mode tries the model and falls back to offline if the API is unreachable.

**Model used:** `claude-haiku-5-5` (override with `ASSISTANT_MODEL`).

## Run it (under 10 minutes)

Python 3.10+, **no dependencies** (stdlib only).

```bash
git clone <this repo> && cd intern-test-<name>
cp .env.example .env            # then put your key in: ANTHROPIC_API_KEY=...
python -m assistant "What score do I need to pass a quiz?"
python -m assistant                       # interactive
python -m assistant --mode offline "Does the certificate expire?"   # no key needed
```

`.env` is git-ignored. The only variable you must set is `ANTHROPIC_API_KEY`.

## Evaluation

```bash
python tests/run_eval.py --mode llm       # needs key
python tests/run_eval.py --mode offline   # no key
python tests/test_units.py                # guard + deadline maths, no network
```

`tests/eval_set.json`: 23 questions (16 answerable with expected section **and** key facts, 7 that must be
declined, including a prompt-injection attempt and a question the guide only half-answers).
A question passes only if the right section is cited and the key facts appear, or if it is declined.

| Engine | Correct | Declines correct |
|---|---|---|
| Claude (`claude-haiku-5-5`) | **23 / 23** | 7 / 7 |
| Offline retriever | **20 / 23** | 6 / 7 |

Offline failures (kept, not hidden): it answers "when will I get my certificate?" and "how long do I have
access?" with the wrong sentence (keyword overlap picks §1), and it **answers** "what if I fail both quiz
attempts?" with the attempts rule when the guide is silent on the outcome. That last one is the typical
failure of keyword retrieval, and why the model is the primary engine. I stopped tuning offline synonyms
at this point: further per-question tweaks would just fit my own test set.
Caveat: 23 questions I wrote myself is a smoke test, not proof; see BUSINESS.md for what real sign-off needs.

## Beyond Q&A: access-deadline awareness

`python -m assistant --enrolled 2026-09-20 "..."` prints, before answering, when access ends and, if 14 or
fewer days remain, a nudge to request the one 4-week extension *before* access ends (§5).
Why: it is the highest-stakes question (extensions cannot be granted afterwards) and the one a language
model is likeliest to botch (date arithmetic), so it is plain code with unit tests, not model output.
The 14-day threshold is my product choice, not from the guide.

## Assumptions
- Enrolment date is supplied by the caller; a real deployment would read it from the LMS.
- "12 weeks" = 84 days; the last day of access is still inside the window for requesting an extension.
- No personal data is used or stored. Questions are not logged in this prototype (BUSINESS.md says they should be).
