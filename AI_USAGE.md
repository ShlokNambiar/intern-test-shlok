# How I used AI

**Tools.** Claude Code (Sonnet 5.5) in my terminal wrote the code and the first drafts of the documents.
The assistant itself calls `claude-haiku-5-5` through the Anthropic API. I did not write the code line by line.
My part was directing the work, deciding scope, running and judging the result, and rejecting what was
not good enough. I say this plainly because I know the brief asks me to explain my own code.

## The prompts and decisions that mattered

1. **"Use the Anthropic API we have."** Claude Code had started building the model path against a stub because
   no key was set. I redirected it: use the real API. That made the model the main engine and let us measure it
   for real (37/37 on three runs) instead of only describing how a model "would plug in". Claude Code found a
   key in one of my other projects and asked which to use; I chose it. The key lives only in the git-ignored
   `.env`.
2. **Scope.** I asked what else would make the project better. Claude Code recommended strengthening what
   existed (a harder evaluation, a log of unanswered questions) rather than adding features, because the brief
   says one well-reasoned idea beats several half-built ones. I chose that, plus a web UI.
3. **"Too dumb and ugly."** The first UI was a plain chat box. I rejected it. The redesign put the sources
   and the deadline front and centre. I also considered removing the access-deadline feature as
   over-engineering (the brief calls it optional), then decided to keep it and make it clearer, because it is
   the one idea in the project that is about the learner and not only the model.

## How I checked its work

- Evaluation of 37 questions (11 must be declined), run **three times** against the model, because it has no
  fixed seed. Mistakes counted separately: wrong answers vs needless declines.
- Unit tests that need no network: the citation guard (rejects invented, missing or truncated answers) using a
  fake API, the date maths, the web handler, the log.
- Cloned the repo into a fresh folder with no `.env` and ran the README commands as a reviewer would.
- Screenshots of the UI in Chrome in four states (no date, normal, amber, ended).
- Asked 15 awkward questions by hand ("can I pause?", "is it in Hindi?", "what if I fail the project twice?").

## What the AI got wrong, and how it was noticed

- Sent `temperature: 0` to the new model. The API rejected it (HTTP 400). Noticed on the first real call.
- One live call returned an unparseable reply that I could not reproduce. The AI's hypothesis was that the
  model's thinking tokens used up a 300-token limit and truncated the JSON; it raised the limit to 1024 and added
  a check. That is an unproven hypothesis.
- The offline keyword retriever failed its own tests (4 of 23, then 7 of 37). Words like "certificate" outweighed
  specific ones, and it gives confident wrong answers (for example it answers "who is the mentor for Module 3?"
  with the Module 3 title). Reported as is, not tuned to hit 100%, because tuning to my own test set would prove nothing.
- The first UI was declared finished after only checking the JavaScript syntax, because the browser extension
  was down. It was not good. Re-checked with real screenshots, which caught overlapping labels, a highlighted
  section hidden below the fold, and a stray scrollbar.
- In my 15 awkward questions the model answered "Is it available in Hindi?" with "No". The guide only says the
  course is taught in English, so "No" is a small inference beyond the text. I left it and note it here.
- An earlier draft of this very note credited me with decisions I had not made. I had it corrected.

## What I wrote or changed by hand

*[Shlok: before submitting, add here only things you really changed yourself, such as a file you edited, a
number you adjusted, or a sentence you rewrote. If you changed nothing by hand, delete this paragraph and leave
the statement above: "I did not write the code line by line." Do not claim edits you did not make.]*

I made the decisions above, tested the UI myself, and (before submitting) will read `assistant/llm.py`,
`assistant/retrieval.py` and `assistant/deadline.py` until I can explain each one in the interview.
