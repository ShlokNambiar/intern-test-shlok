# How I used AI

**Tools.** Claude Code (Sonnet 5.5) in my terminal did the building: repo scaffold, retriever, Claude
answerer, tests, drafts of the four documents. The app itself calls `claude-haiku-5-5` through the
Anthropic API. I gave it the exercise PDF and directed, reviewed, and decided.

**Prompts that mattered.**
1. Pasting the shortlisting email plus the brief PDF and asking it to do the exercise. It read the PDF, planned
   four parts, and kept to the 90-minute spirit: a small stdlib-only tool.
2. "USE THE ANTHROPIC API WE HAVE" when it started to build the model path as an untested stub because no key
   was in the environment. That changed the plan: the model became the primary engine and I could
   actually evaluate it. (It found a key in one of my other projects; I confirmed which one to use. The key
   lives only in the git-ignored `.env`.)
3. Insisting that the evaluation include declines and that failures be reported as they are, which is why
   the offline fallback is reported at 20/23, not tuned to 23/23.

**What the AI got wrong, and how I noticed.**
- It sent `temperature: 0` to the new model; the API rejected it (HTTP 400, "deprecated for this model"). Seen
  immediately on the first real call; removed.
- One live call returned an "unparseable" reply that I couldn't reproduce afterwards. Its hypothesis was
  that the model's thinking block ate the 300-token `max_tokens` budget and truncated the JSON; I raised
  the limit to 1024 and added a check on `stop_reason`. That is a hypothesis; I did not prove the cause.
- The first offline retriever failed 4 of 23 of its own tests (generic words like "certificate" outweighed
  specific ones). IDF weighting fixed 1 of those; 3 remain and are documented.
- The first draft of the model-based eval hung on a timeout and crashed the whole run; I made API errors count as a failed case
  and added retries.

- Second round (UI, bigger eval, logging): my first UI was a plain chat box; I called it done after only
  syntax-checking its JavaScript and curl-testing the API, because the browser extension was not connected.
  You called it "dumb and ugly", and it was: the best features (deadline, sources) were hidden. I redesigned it
  and this time checked it with headless-Chrome screenshots, which caught real bugs I would not have seen
  otherwise: tick labels overlapping text, the highlighted guide section sitting below the fold, a stray
  horizontal scrollbar, and mobile overflow (the last turned out to be a headless-Chrome minimum-width artifact,
  so I re-tested at 500px). I have not tested on a real phone or other browsers. The expanded eval also exposed that the offline fallback gives
  confident wrong answers (7 of 37); I reported that instead of tuning it.

**What I wrote or changed by hand.** *[Shlok: fill this in before submitting. Be specific, e.g. which
decisions you made: the 14-day nudge threshold, decline-over-guess policy, the business-note numbers and
assumptions, edits to REVIEW.md. You'll be asked to walk through the code in interview, so read
`assistant/llm.py`, `assistant/retrieval.py` and `assistant/deadline.py` until you can explain each one.]*
