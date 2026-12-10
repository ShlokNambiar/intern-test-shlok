# Code review (the PR with `get`, `get2`, `notify`)

In order of importance. Line numbers refer to the code in the brief.

**1. Line 3: a live-looking API key is committed in source (blocker).**
The `kt_live_` prefix suggests a production key. Anything in git history is leaked, even after deletion.
Please rotate that key now, read the new one from an environment variable (`os.environ["MAIL_API_KEY"]`),
and add a secret scanner (e.g. gitleaks) to CI so it cannot happen quietly again. If it truly is a fake test
key, name it so (`kt_test_…`) to avoid triggering a rotation fire drill.

**2. Lines 8 and 19: SQL injection (blocker).**
`d["learner"]` and `d["course"]` are concatenated into the SQL. A value like `x' OR '1'='1` returns every
learner's enrolment, and in some drivers worse. Use placeholders:
`cur.execute("SELECT course_id, status FROM enrolments WHERE learner_id = ? ...", (d["learner"],))`.
This is a one-line fix per function and the most important correctness/safety change after the key.

**3. Lines 32–33: `except: pass` hides every failure in `notify` (high).**
If the mail API is down, the key is wrong (see 1) or the network fails, the learner is never told and
nobody finds out. Also, `requests.post` doesn't raise on a 4xx/5xx, so even without the `try` a rejected
request looks like success. Please: set a `timeout=` (line 29 has none, so a hang blocks the caller), call
`raise_for_status()`, catch `requests.RequestException` only, log it, and either retry or return a result
the caller can act on.

**4. Lines 5–25: data access (medium).**
- `SELECT *` plus positional `r[2]`, `r[3]`, `r[1]` (lines 12, 13, 23, 24) breaks silently if a column is
  added or reordered. Select named columns, or use `sqlite3.Row`.
- Filtering `status == "active"` in Python (lines 12, 23) fetches rows you throw away; put
  `AND status = 'active'` in the query. It's also faster with an index.
- A new connection is opened per call (6, 17) and never closed. Use `with sqlite3.connect(...) as conn`
  (or a shared connection/pool) and close it. The DB path is hard-coded; make it configuration.

**5. Lines 5 and 16: naming and duplication (medium).**
`get`, `get2` and the parameter `d` don't say what they do, and the two functions are near copies.
Something like `active_courses_for_learner(learner_id)` and `active_learners_in_course(course_id)`
(or one helper taking the column) reads better and halves the places a bug can hide. Taking a dict `d`
and reaching in for a key makes the contract invisible; take the plain value.

**6. Lines 27–31: personal data and design (low-medium).**
`learner` is used as the `to` address and the message body goes to a third party, so check that this is covered by
the privacy policy, and don't log message bodies. Consider injecting the mail client so `notify` can be tested
without real network calls.

**7. Whole file (low).** No tests, type hints or docstrings. Even two tests (an injection attempt, and a
failed `notify` call) would have caught items 2 and 3. Also unused import risk: `requests` is imported at
module level on line 1, so any importer needs it installed.

*What's good:* the intent is clear and the functions are short. Fix 1–3 before merging; the rest can be follow-ups.
