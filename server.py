import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

MARINA_BIN = "/usr/local/bin/marina"

def solve(prop: str):
    try:
        result = subprocess.run(
            [MARINA_BIN, prop],
            capture_output=True, text=True, timeout=5
        )
    except subprocess.TimeoutExpired:
        return 504, {"error": "timeout"}

    if result.returncode != 0:
        return 400, {"error": "invalid proposition", "detail": result.stderr.strip()}

    return 200, {"prop": prop, "result": result.stdout.strip()}

class Handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            return self._send(200, {"status": "ok"})
        if parsed.path == "/solve":
            qs = parse_qs(parsed.query)
            prop = qs.get("prop", [None])[0]
            if not prop:
                return self._send(400, {"error": "missing 'prop' query param"})
            status, payload = solve(prop)
            return self._send(status, payload)
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/solve":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "invalid JSON body"})
        prop = data.get("prop")
        if not prop:
            return self._send(400, {"error": "missing 'prop' field"})
        status, payload = solve(prop)
        self._send(status, payload)

    def log_message(self, fmt, *args):
        pass  # log minimal, silence le bruit par défaut

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
