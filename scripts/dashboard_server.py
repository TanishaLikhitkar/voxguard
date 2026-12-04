import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_FILE = ROOT / "dashboard" / "index.html"
AUDIT_FILE = ROOT / "artifacts" / "audit_log.json"
BENCHMARK_FILE = ROOT / "artifacts" / "benchmark.json"


def read_json_file(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


class DashboardHandler(BaseHTTPRequestHandler):

    def send_content(self, content, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            content = DASHBOARD_FILE.read_bytes()
            self.send_content(content, "text/html; charset=utf-8")

        elif path == "/api/audit":
            data = read_json_file(AUDIT_FILE, [])
            content = json.dumps(data).encode("utf-8")
            self.send_content(content, "application/json")

        elif path == "/api/benchmark":
            data = read_json_file(BENCHMARK_FILE, [])
            content = json.dumps(data).encode("utf-8")
            self.send_content(content, "application/json")

        elif path == "/api/health":
            content = json.dumps({"status": "ok"}).encode("utf-8")
            self.send_content(content, "application/json")

        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")

    def log_message(self, format, *args):
        print("[Dashboard] " + format % args)


def main():
    server = ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        DashboardHandler,
    )

    print("VoxGuard Dashboard is running.")
    print("Open http://127.0.0.1:8000 in your browser.")
    print("Press CTRL+C to stop the server.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping VoxGuard Dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()