"""HTTP server (standard library only): serves the UI and a small JSON API."""
import argparse
import json
import re
import threading
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from chatbot import Bot, ChatSession

ROOT = Path(__file__).resolve().parent
MAX_BODY = 4096
SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class SessionStore:
    """LRU-bounded map of session id -> ChatSession (OrderedDict = hash map + linked list)."""

    def __init__(self, bot, capacity=500):
        self.bot, self.capacity = bot, capacity
        self._sessions = OrderedDict()
        self._lock = threading.Lock()

    def get(self, sid):
        with self._lock:
            session = self._sessions.pop(sid, None)
            if session is None:
                session = ChatSession(self.bot)
            self._sessions[sid] = session
            while len(self._sessions) > self.capacity:
                self._sessions.popitem(last=False)
            return session


def reply_json(reply):
    return {"text": reply.text, "category": reply.category, "intent": reply.intent,
            "suggestions": list(reply.suggestions)}


def make_server(host="127.0.0.1", port=8000):
    bot = Bot()
    store = SessionStore(bot)
    page = (ROOT / "static" / "index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        server_version = "SupportBot/1.0"

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                self._send(200, page, "text/html; charset=utf-8")
            elif path == "/api/welcome":
                self._send(200, reply_json(bot.welcome()))
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            if path not in ("/api/chat", "/api/clear"):
                return self._send(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._send(400, {"error": "invalid Content-Length"})
            if length > MAX_BODY:
                return self._send(413, {"error": "request too large"})
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:  # includes JSONDecodeError and bad UTF-8
                return self._send(400, {"error": "body must be a JSON object"})
            sid = body.get("session")
            if not isinstance(sid, str) or not SESSION_ID.match(sid):
                return self._send(400, {"error": "invalid session id"})
            session = store.get(sid)
            if path == "/api/clear":
                session.clear()
                return self._send(200, {"ok": True})
            try:
                replies = session.send(body.get("message"))
            except (TypeError, ValueError) as exc:
                return self._send(400, {"error": str(exc)})
            except OverflowError:
                return self._send(429, {"error": "too many pending messages"})
            self._send(200, {"replies": [reply_json(r) for r in replies]})

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Rule-based customer support chatbot")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    httpd = make_server(args.host, args.port)
    print(f"Support chatbot running at http://{args.host}:{httpd.server_address[1]}  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
