"""HTTP controller for the static UI and usage API."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json

from .metrics import build_dashboard

ROOT = Path(__file__).resolve().parents[1]


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, repository, **kwargs):
        self.repository = repository
        super().__init__(*args, directory=str(ROOT / "static"), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/healthz":
            payload = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if parsed.path != "/api/usage":
            return super().do_GET()
        params = parse_qs(parsed.query)
        try:
            result = build_dashboard(self.repository.iter_records(),
                service=params.get("service", [""])[0],
                start=params.get("start", [""])[0],
                end=params.get("end", [""])[0],
                search=params.get("search", [""])[0])
        except (OSError, ValueError, json.JSONDecodeError) as error:
            self.send_error(503, f"Usage data unavailable: {error}")
            return
        payload = json.dumps(result).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)


def serve(repository, host="127.0.0.1", port=8000):
    handler = lambda *args, **kwargs: DashboardHandler(*args, repository=repository, **kwargs)
    server = ThreadingHTTPServer((host, port), handler)
    print(f"Service Usage Dashboard: http://{host}:{port}")
    server.serve_forever()
