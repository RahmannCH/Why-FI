"""Why-FI Vercel serverless API; same engine as the local server."""
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import load_knowledge, validate_knowledge, infer, next_question_info

KB = load_knowledge()
validate_knowledge(KB)
CASES = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))


class handler(BaseHTTPRequestHandler):
    def _json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        path = parse_qs(parsed.query).get("route", [parsed.path])[0]
        if path.startswith("/api/knowledge"):
            return self._json(200, {**KB, "cases": CASES})
        assets = {"/": "index.html", "/style.css": "style.css", "/app.js": "app.js", "/favicon.svg": "favicon.svg"}
        if path in assets:
            import mimetypes
            f = ROOT / "static" / assets[path]
            data = f.read_bytes()
            typ = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", typ + ("; charset=utf-8" if typ.startswith("text/") or f.suffix == ".js" else ""))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
            return
        path = "/"
        f = ROOT / "static" / "index.html"
        data = f.read_bytes()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 32768:
                raise ValueError("Ukuran permintaan tidak valid.")
            payload = json.loads(self.rfile.read(n))
            answers = payload.get("answers", {})
            flow = payload.get("flow", "general")
            if flow not in KB["flows"]:
                raise ValueError("Alur tidak valid.")
            result = infer(answers, KB)
            if result["status"] == "invalid":
                result.update({"next": None, "why_dynamic": None})
            else:
                info = next_question_info(answers, flow, KB)
                result.update({k: info.get(k) for k in ("next", "why_dynamic", "stop_reason")})
            return self._json(200, result)
        except (ValueError, TypeError, AttributeError, UnicodeError):
            return self._json(400, {"error": "Permintaan tidak valid. Periksa jawaban."})
