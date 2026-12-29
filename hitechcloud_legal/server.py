"""API HTTP tối giản: POST /ask, /search, /draft, /review; GET /health."""
import hmac
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import clauses, core

KEY = os.environ.get("HTC_LEGAL_API_KEY", "")
LOCK = threading.Lock()
MAX = 400_000


def serve(ix, extra=None, host="127.0.0.1", port=8090):
    if host not in ("127.0.0.1", "localhost", "::1") and not KEY:
        raise SystemExit("Mở ra ngoài localhost thì phải đặt HTC_LEGAL_API_KEY.")

    class H(BaseHTTPRequestHandler):
        def _send(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):  # không ghi nội dung câu hỏi vào log
            pass

        def do_GET(self):
            self._send(200, {"ok": True}) if self.path == "/health" else self._send(404, {"error": "not_found"})

        def do_POST(self):
            if KEY and not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {KEY}".encode()):
                return self._send(401, {"error": "unauthorized"})
            try:
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= MAX:
                    return self._send(413, {"error": "too_large_or_empty"})
                d = json.loads(self.rfile.read(n))
                text = d["text"]
                assert isinstance(text, str) and text.strip()
                k = min(max(int(d.get("k", 4)), 1), 10)
            except Exception:
                return self._send(400, {"error": "cần JSON có trường text"})
            try:
                with LOCK:  # một model, một luồng suy luận
                    if self.path == "/ask":
                        r = core.ask(ix, text[:2000], min(k, 6), extra=extra)
                    elif self.path == "/search":
                        r = {"results": [dict(s, text=x["text"]) for s, x in zip(*(lambda q: (core.sources(q), q))(ix.search(text[:2000], k)))]}
                    elif self.path == "/draft":
                        r = core.draft(text[:2000], bool(d.get("model")))
                    elif self.path == "/review":
                        r = {"findings": clauses.review(text), "disclaimer": core.DISCLAIMER}
                    else:
                        return self._send(404, {"error": "not_found"})
                self._send(200, r)
            except (Exception, SystemExit) as e:
                print("lỗi:", type(e).__name__, e)
                self._send(500, {"error": "internal"})

    print(f"HiTechCloud Legal API: http://{host}:{port}")
    ThreadingHTTPServer((host, port), H).serve_forever()
