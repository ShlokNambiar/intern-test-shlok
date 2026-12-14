# How I used AI

**Tools.** Claude Code (Sonnet 5.5) in my terminal wrote the code and the first drafts of the documents.
The assistant itself calls `claude-haiku-5-5` through the Anthropic API. I did not write the code line by line.
My part was directing the work, deciding scope, running and judging the result, and rejecting what was
not good enough. I say this plainly because I know the brief asks me to explain my own code.
I also went well past the 90 minutes: the core is `llm.py` and `deadline.py` (plus the evaluation and the four
documents); the web page, feedback button and hardening were added afterwards.

## How we approached it

1. **Read first, then plan.** We started by reading the brief closely: what the assistant must do (answer from the
   guide, cite the section, decline when unsure), what is optional, and what they will judge (does it work,
   do I think about the learner, do I think about the business). It was clear we had creative control over how
   the agent works, so before any code we settled the design of the pipeline:

   **question in → model → guide (the ground truth) supplied → model reads it and answers → guard checks the
   answer → cited answer, or a clear decline**

   - The guide is the single source of truth. It is short (about 350 words), so it goes into the model's prompt
     whole. No separate search step can miss the right section.
   - The model must reply in a fixed format (covered or not, answer, sections used) so the result can be checked.
   - A **guard in code** then checks that format: an answer with no citation, an invented section number, or a
     truncated reply is turned into a decline. The model is not trusted on its own, because a wrong deadline
     is worse than no answer. (The guard checks form and that the cited section exists, not that the text is
     truly supported by it. The prompt and human review cover that.)
   - A second engine, an offline keyword retriever, exists so the project still runs with no key.
2. **Use the real API.** An early version was heading towards a stub model because no key was set. We changed
   course to use the real Anthropic API, which made the model the main engine and let us actually measure it
   (no wrong answers across three runs of 46 questions) instead of only describing how a model "would plug in". The key lives only in the
   git-ignored `.env`.
3. **Choose the extras deliberately.** The brief says one well-reasoned idea beats several half-built ones.
   So we strengthened the core first (a harder evaluation, a log of questions the guide could not answer) and
   added a web page that shows each answer next to the guide text it came from. The one extra idea is
   access-deadline awareness: it is the highest-stakes question (extensions cannot be granted after access
   ends), the one a language model is most likely to get wrong (date arithmetic), so it is plain code with
   tests. We considered dropping it as over-engineering, since the brief calls it optional, and kept it
   because it is the part of the project that is about the learner and not only the model.

## The prompts that mattered most

These are my own words (lightly tidied), and what each one changed.

1. **The architecture.** After we read the brief, I told Claude Code the shape I wanted: *input → AI → ground truth
   retrieved → AI ingests the knowledge → outputs the answer*, since the brief gave us creative control over the
   agent. That is the pipeline above, and it is why the guide is the single source of truth.
2. ***"Use the Anthropic API we have."*** Said when it was heading towards a stub model. It made the real model
   the main engine, so the numbers in this repo are measured, not hypothetical.
3. ***"What else can we do to make this even better?"*** then ***"OK, these, and UI?"*** Claude Code recommended
   strengthening the core and skipping extra features. I picked a harder evaluation, the question log and a web
   page, and nothing else. Later I added: ***"keep in mind to not over-engineer anything"***, and used it to
   filter every suggestion after that.
4. ***"What does this solve though?"*** about the thumbs up/down button it proposed. It explained that the button
   makes mistakes visible but does not make answers more accurate. Only then did I decide to add it, because the
   business note depends on being able to see wrong answers.
5. ***"Let's not fake the commit history."*** The history shows the work in a few bursts, which looks staged.
   I said not to rewrite or restage it, so the repo shows what really happened.
6. Asking for a **separate, unbiased review of the codebase** from a fresh agent with no memory of the project,
   to find flaws and help us improve it, and repeating it after fixes. Its findings, which I verified before
   fixing (see below), changed the code.

## Where I overrode or redirected the AI

- **Stub vs real model.** Claude Code started building against a stub because no key was set. I redirected it to
  the real API and chose which of my keys to use.
- **The deadline feature.** I first said to remove it ("they haven't asked for something like that"), then, after
  the reasoning above, said to keep it and make it clearer. The AI explained the trade-off; the decision was mine.
- **Scope.** Claude Code listed many possible improvements; I kept a short list and rejected the rest as
  over-engineering. When it proposed a launch plan, a value estimate and the feedback button, I questioned each
  one before accepting it.
- **Honesty over polish.** I asked for the documents to describe what actually happened, including the limits.

## How I checked its work

- Evaluation of 46 questions (11 must be declined), run **three times** against the model, because it has no
  fixed seed. Mistakes counted separately: wrong answers vs needless declines.
- Unit tests that need no network: the citation guard (rejects invented, missing or truncated answers) using a
  fake API, the date maths, the web handler, the log.
- Cloned the repo into a fresh folder with no `.env` and ran the README commands as a reviewer would.
- Screenshots of the UI in Chrome in four states (no date, normal, amber, ended).
- **Independent reviews.** Separate agents with no context cloned the repo fresh, wrote their own attack
  questions, ran the tests and evaluation, and checked the code and the documents for false claims. We re-ran
  them after fixes to see what changed.
- Asked 15 awkward questions by hand ("can I pause?", "is it in Hindi?", "what if I fail the project twice?").

## What the AI got wrong, and how it was noticed

- Sent `temperature: 0` to the new model. The API rejected it (HTTP 400). Noticed on the first real call.
- One live call returned an unparseable reply that I could not reproduce. The AI's hypothesis was that the
  model's thinking tokens used up a 300-token limit and truncated the JSON; it raised the limit to 1024 and added
  a check. That is an unproven hypothesis.
- The offline keyword retriever failed its own tests (4 of 23, then 8 of 42). Words like "certificate" outweighed
  specific ones, and it gives confident wrong answers (for example it answers "who is the mentor for Module 3?"
  with the Module 3 title). Reported as is, not tuned to hit 100%, because tuning to my own test set would prove nothing.
- The first UI was declared finished after only checking the JavaScript syntax, because the browser extension
  was down. Re-checked with real screenshots, which caught overlapping labels, a highlighted
  section hidden below the fold, and a stray scrollbar.
- In my 15 awkward questions the model answered "Is it available in Hindi?" with "No". The guide only says the
  course is taught in English, so "No" is a small inference beyond the text. I left it and note it here.

- **The independent reviews found problems the AI and I had missed.** Each one I reproduced before fixing. A string
  `"false"` passed the guard as `covered`; quoted keys in `.env` kept their quotes; an API outage counted as a
  *pass* in my own evaluation; a silent fallback to the weaker keyword engine; other websites could call the
  local API; tests wrote into the real log; the model sent learners to the Help button about fees; the chat could
  not use the enrolment date; a learner could forge a "system context" line in their question and the model
  believed it; and some of my own README claims were false or stale. All fixed and tested. Left as documented
  limits: the model's small inferences beyond the text (for example "Is it available in Hindi?" sometimes gets
  "No", even though the prompt forbids it) and the guard checking form, not truth.

## What I wrote or changed by hand

I did not write the code line by line; Claude Code did. What I did myself:

- **Set the direction and the limits.** Read the brief, decided to use the real API, chose which key to use,
  and decided which extras to add and which to leave out.
- **Ran and judged the result.** I ran the app, looked at the UI and directed its redesign until the access
  window and the sources were clear, and checked the evaluation numbers.
- **Made the calls above**: the real API, the deadline feature, the extras to add and the ones to leave out.
- **Read through the documents** before submitting them, including this one.

The logic lives in three small files, which I will walk through in the interview:

- `assistant/llm.py`: builds the prompt (the guide plus the rules), calls the API, parses the structured reply,
  and runs the guard that turns an uncited, invented-section or truncated answer into a decline.
- `assistant/retrieval.py`: the offline fallback. Scores each guide sentence against the question (stemming,
  synonyms, IDF weighting) and declines on weak matches or on topics the guide excludes (price, refunds, credit,
  mentor names).
- `assistant/web.py` and `assistant/qlog.py`: the small web server (localhost only; checks the Host and Origin
  headers, requires JSON, caps body size, times out slow clients) and the question and feedback log with its
  report. These are the files where the reviews found the most issues.
- `assistant/deadline.py`: the access-window date arithmetic (12 weeks, one 4-week extension before access ends),
  which is code with unit tests and not model output.
