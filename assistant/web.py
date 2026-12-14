"""Tiny web UI + JSON API, stdlib only.   python -m assistant.web  ->  http://127.0.0.1:8000

POST /api/feedback {"id": "<id from the answer>", "vote": "up"|"down"}
POST /api/ask  {"question": "...", "enrolled": "YYYY-MM-DD" (optional), "extension_used": bool}
GET  /api/access?enrolled=YYYY-MM-DD -> timeline data for the access bar
GET  /api/guide -> {"§1": "text", ...}   (so the page can show the source a citation points to)
Binds to localhost only: this is a demo, not a hardened public service.
"""
import argparse, json, sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from . import cli, deadline, llm, qlog
from .guide import load_sections, load_titles

PAGE = Path(__file__).with_name("index.html")
MAX_Q = 500


def parse_date(value) -> date:
    """Strict YYYY-MM-DD within a sane range; anything else is a ValueError."""
    if not isinstance(value, str):
        raise ValueError("date must be a string")
    d = date.fromisoformat(value)
    if not 2000 <= d.year <= 2100 or d > date.today():
        raise ValueError("date out of range (cannot enrol in the future)")
    return d


def handle_ask(body: dict, mode: str = "auto", log: bool = True) -> dict:
    q = body.get("question", "")
    q = q.strip()[:MAX_Q] if isinstance(q, str) else ""
    if not q:
        return {"error": "Please type a question."}
    enrolled, ext = body.get("enrolled"), body.get("extension_used") is True
    context, banner, banner_error = "", None, None
    if enrolled:
        try:
            d = parse_date(enrolled)
            banner = deadline.message(d, extension_used=ext)
            context = banner                      # the same computed fact the page shows, given to the model
        except (ValueError, OverflowError):
            banner_error = "Enrolment date should look like 2026-09-20."
    ans = cli.ask(q, mode, log=log, context=context)
    out = {"covered": ans.covered, "text": ans.text, "sections": ans.sections, "engine": ans.engine,
           "not_covered": ans.not_covered, "id": ans.log_id}
    if banner:
        out["banner"] = banner
    if banner_error:
        out["banner_error"] = banner_error
    return out


def make_handler(mode, log=True):
    class H(BaseHTTPRequestHandler):
        def _send(self, code, payload, ctype="application/json"):
            data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, PAGE.read_bytes(), "text/html")
            elif self.path.startswith("/api/access"):
                try:
                    q = parse_qs(urlparse(self.path).query)
                    self._send(200, deadline.timeline(parse_date(q.get("enrolled", [""])[0]),
                                                      extension_used=q.get("ext", ["0"])[0] == "1"))
                except (ValueError, OverflowError):
                    self._send(400, {"error": "Enrolment date should look like 2026-09-20."})
            elif self.path == "/api/guide":
                t = load_titles()
                self._send(200, {k: {"title": t.get(k, ""), "text": v} for k, v in load_sections().items()})
            else:
                self._send(404, {"error": "not found"})

        def _local_only(self):
            """Block other websites from driving this API from the learner's browser (CSRF/DNS rebinding)."""
            ok_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in ok_hosts and (origin is None or origin in {f"http://{h}" for h in ok_hosts})

        def do_POST(self):
            if self.path not in ("/api/ask", "/api/feedback"):
                return self._send(404, {"error": "not found"})
            if not self._local_only():
                return self._send(403, {"error": "forbidden"})
            if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
                return self._send(415, {"error": "send application/json"})
            try:
                n = int(self.headers.get("Content-Length", 0))
                if n < 0:
                    return self._send(400, {"error": "bad Content-Length"})
                body = json.loads(self.rfile.read(min(n, 16384)) or b"{}")
                if not isinstance(body, dict):
                    return self._send(400, {"error": "body must be a JSON object"})
                if self.path == "/api/feedback":
                    ok = qlog.record_feedback(body.get("id"), body.get("vote"))
                    return self._send(200 if ok else 400, {"ok": ok})
                self._send(200, handle_ask(body, mode, log))
            except (json.JSONDecodeError, ValueError):
                self._send(400, {"error": "bad request"})
            except Exception as e:  # never leak a stack trace or key to the browser
                print("ask failed:", e, file=sys.stderr)
                self._send(500, {"error": "Something went wrong. Please try again."})

        def log_message(self, *a):
            pass
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--mode", choices=["auto", "llm", "offline"], default="auto")
    a = ap.parse_args()
    llm.load_env()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a.mode))
    print(f"Course assistant on http://127.0.0.1:{a.port}  (mode: {a.mode}). Ctrl+C to stop.")
    srv.serve_forever()


if __name__ == "__main__":
    main()
