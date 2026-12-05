"""The exposed web server (DMZ). It logs every request."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from common import emit, is_blocked, run_forever
from topology import PORTS

PORT = PORTS["web"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (name imposed by http.server)
        src = self.client_address[0]
        if is_blocked(src):
            emit("blocked", src=src, port=PORT)
            self.send_response(403)
            self.end_headers()
            return
        emit("http_request", src=src, path=self.path)
        body = b"<h1>Banque du Quartier</h1>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # silence the stderr access log
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    run_forever()
