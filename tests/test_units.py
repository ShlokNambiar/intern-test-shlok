import sys, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant import llm, deadline


def fake(text, stop="end_turn"):
    return lambda payload, key: {"content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}], "stop_reason": stop}


class GuardTests(unittest.TestCase):
    def setUp(self):
        import os; os.environ["ANTHROPIC_API_KEY"] = "test"

    def test_valid_answer_passes(self):
        a = llm.answer("q", post=fake('{"covered": true, "answer": "70%.", "sections": ["§3"]}'))
        self.assertTrue(a.covered); self.assertIn("(§3)", a.text)

    def test_invented_section_is_declined(self):
        self.assertFalse(llm.answer("q", post=fake('{"covered": true, "answer": "x", "sections": ["§9"]}')).covered)

    def test_missing_citation_is_declined(self):
        self.assertFalse(llm.answer("q", post=fake('{"covered": true, "answer": "x", "sections": []}')).covered)

    def test_garbage_and_truncation_are_declined(self):
        self.assertFalse(llm.answer("q", post=fake("sure! the price is $99")).covered)
        self.assertFalse(llm.answer("q", post=fake('{"covered": true, "answer": "x", "sections": ["§3"]}', "max_tokens")).covered)


class DeadlineTests(unittest.TestCase):
    def test_12_weeks_from_enrolment(self):
        self.assertEqual(deadline.access_status(date(2026, 9, 20), date(2026, 10, 1))["access_ends"], date(2026, 12, 13))

    def test_nudge_inside_14_days(self):
        self.assertIn("Heads up", deadline.message(date(2026, 9, 20), date(2026, 12, 1)))

    def test_no_extension_after_end(self):
        m = deadline.message(date(2026, 9, 20), date(2026, 12, 20))
        self.assertIn("cannot be granted", m)

    def test_last_day_can_still_extend(self):
        self.assertTrue(deadline.access_status(date(2026, 9, 20), date(2026, 12, 13))["can_extend"])

    def test_timeline_for_ui(self):
        t = deadline.timeline(date(2026, 10, 5), date(2026, 12, 14))
        self.assertEqual((t["access_ends"], t["extension_ends"], t["days_left"], t["nudge"]),
                         ("2026-12-28", "2027-01-25", 14, True))

    def test_used_extension_adds_4_weeks(self):
        self.assertEqual(deadline.access_status(date(2026, 9, 20), date(2026, 10, 1), True)["access_ends"], date(2027, 1, 10))


class WebTests(unittest.TestCase):
    def test_empty_question_is_an_error(self):
        from assistant import web
        self.assertIn("error", web.handle_ask({"question": "  "}, "offline"))

    def test_bad_date_does_not_break_the_answer(self):
        from assistant import web
        out = web.handle_ask({"question": "when are office hours", "enrolled": "nope"}, "offline")
        self.assertIn("banner_error", out); self.assertTrue(out["covered"])

    def test_long_question_is_truncated(self):
        from assistant import web
        self.assertTrue(web.handle_ask({"question": "office hours " * 500}, "offline")["text"])


class LogTests(unittest.TestCase):
    def test_report_lists_declines(self):
        import tempfile
        from pathlib import Path
        from assistant import qlog, retrieval
        p = Path(tempfile.mkdtemp()) / "q.jsonl"
        qlog.record("how much does it cost", retrieval.answer("how much does it cost"), "offline", p)
        qlog.record("when are office hours", retrieval.answer("when are office hours"), "offline", p)
        r = qlog.report(p)
        self.assertIn("2 questions, 1 declined", r); self.assertIn("how much does it cost", r)


if __name__ == "__main__":
    unittest.main()
