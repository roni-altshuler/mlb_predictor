"""Read-only loopback viewer. Only the checked HTML is ever served."""

from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import argparse
from pathlib import Path
from verify import extract_html, validate

content = (Path(__file__).resolve().parents[1] / "site/index.html").read_bytes()
data, revision = extract_html(content)
validate(data["events"])


class Local(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/mlb_predictor/"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Local) as server:
        print(data["notice"])
        print("Verified archive", revision)
        print(f"http://127.0.0.1:{server.server_port}/mlb_predictor/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
