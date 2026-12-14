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


class HardeningTests(unittest.TestCase):
    def setUp(self):
        import os; os.environ["ANTHROPIC_API_KEY"] = "test"

    def test_covered_must_be_boolean_true(self):
        for bad in ('"false"', '"true"', '1', 'null'):
            a = llm.answer("q", post=fake('{"covered": %s, "answer": "x", "sections": ["§3"]}' % bad))
            self.assertFalse(a.covered, bad)

    def test_partial_answer_records_the_gap(self):
        a = llm.answer("q", post=fake('{"covered": true, "answer": "70%.", "sections": ["§3"], "not_covered": "price"}'))
        self.assertTrue(a.covered); self.assertEqual(a.not_covered, "price")

    def test_empty_question_never_calls_the_api(self):
        def boom(*a): raise AssertionError("API called")
        self.assertFalse(llm.answer("   ", post=boom).covered)

    def test_env_parser_handles_quotes_export_bom(self):
        import os, tempfile
        from pathlib import Path
        p = Path(tempfile.mkdtemp()) / ".env"
        p.write_bytes('\ufeffexport T_A = "abc"\nT_B=\'def\'\nT_C=ghi\n'.encode("utf-8"))
        for k in ("T_A", "T_B", "T_C"): os.environ.pop(k, None)
        llm.load_env(str(p))
        self.assertEqual((os.environ["T_A"], os.environ["T_B"], os.environ["T_C"]), ("abc", "def", "ghi"))

    def test_api_outage_with_key_set_declines_instead_of_guessing(self):
        import os
        from assistant import cli
        os.environ["ANTHROPIC_API_KEY"] = "test"
        orig = llm.answer
        llm.answer = lambda q: (_ for _ in ()).throw(RuntimeError("down"))
        try:
            a = cli.ask("who is the mentor for module 3?", "auto", log=False)
        finally:
            llm.answer = orig
        self.assertFalse(a.covered); self.assertEqual(a.engine, "none")


class ServerTests(unittest.TestCase):
    def setUp(self):
        import threading
        from http.server import ThreadingHTTPServer
        from assistant import web
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), web.make_handler("offline", log=False))
        self.port = self.srv.server_port
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()

    def post(self, body=b'{"question":"office hours"}', headers=None):
        import urllib.request, urllib.error
        h = {"Content-Type": "application/json"}; h.update(headers or {})
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/ask", data=body, headers=h, method="POST")
        try:
            with urllib.request.urlopen(req) as r: return r.status
        except urllib.error.HTTPError as e: return e.code

    def test_normal_request_ok(self): self.assertEqual(self.post(), 200)
    def test_foreign_origin_blocked(self): self.assertEqual(self.post(headers={"Origin": "http://evil.example"}), 403)
    def test_foreign_host_blocked(self): self.assertEqual(self.post(headers={"Host": "attacker.com"}), 403)
    def test_non_json_content_type_rejected(self): self.assertEqual(self.post(headers={"Content-Type": "text/plain"}), 415)
    def test_json_array_body_is_400_not_500(self): self.assertEqual(self.post(body=b"[1,2]"), 400)
    def test_string_false_does_not_mean_extension_used(self):
        from assistant import web
        out = web.handle_ask({"question": "hi", "enrolled": "2026-09-20", "extension_used": "false"}, "offline", log=False)
        self.assertIn("13 Dec 2026", out["banner"])


class WebTests(unittest.TestCase):
    def test_empty_question_is_an_error(self):
        from assistant import web
        self.assertIn("error", web.handle_ask({"question": "  "}, "offline", log=False))

    def test_bad_date_does_not_break_the_answer(self):
        from assistant import web
        out = web.handle_ask({"question": "when are office hours", "enrolled": "nope"}, "offline", log=False)
        self.assertIn("banner_error", out); self.assertTrue(out["covered"])

    def test_long_question_is_truncated(self):
        from assistant import web
        self.assertTrue(web.handle_ask({"question": "office hours " * 500}, "offline", log=False)["text"])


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
