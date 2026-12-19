import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

HOME = """<!doctype html><html lang="en"><head><title>Practice shop</title></head><body>
<h1>Practice shop</h1>
<a href="/contact">Contact</a> <a href="/contact#top">Contact again</a>
<a href="/broken-script">Offers</a> <a href="/missing">Old page</a>
<a href="/items?page=1">1</a> <a href="/items?page=2">2</a> <a href="/items?page=3">3</a>
<a href="/items?page=4">4</a> <a href="/old-contact">Moved</a> <a href="/leaves">Partner</a>
<a href="/sneaky">Account</a> <a href="/logout">Sign out</a> <a href="/guide.pdf">Guide</a>
<a href="/private/report">Report</a> <a href="https://example.com/shop?ref=secret">Elsewhere</a>
<a href="mailto:a@example.com">Email</a>
<script>fetch("/api/stock?token=secret")</script>
</body></html>"""

CONTACT = """<!doctype html><html lang="en"><head><title>Contact</title></head><body>
<h1>Contact us</h1>
<form action="/send" method="post">
<label for="email">Email</label><input id="email" name="email" type="email" required>
<label for="msg">Message</label><textarea id="msg" name="message"></textarea>
<input type="hidden" name="csrf" value="do-not-record">
<button>Send message</button></form>
<label for="q">Search</label><input id="q" type="search">
<a href="/">Home</a></body></html>"""

BROKEN_SCRIPT = """<!doctype html><html lang="en"><head><title>Offers</title></head><body>
<h1>Offers</h1><img src="/gone.png">
<form><input name="code" aria-label="Code">
<input name="trap" aria-label="Trap" style="display:none"></form>
<script>throw new Error("offer failed")</script></body></html>"""

PAGES = {"/": HOME, "/contact": CONTACT, "/broken-script": BROKEN_SCRIPT}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append(("GET", self.path))
        path = self.path.split("?")[0]
        port = self.server.server_port
        redirects = {
            "/old-contact": "/contact",
            "/leaves": f"http://localhost:{port}/partner",
            "/sneaky": "/private/account",
        }
        if path in redirects:
            self.send_response(302)
            self.send_header("Location", redirects[path])
            self.end_headers()
        elif path in PAGES:
            self._reply(200, "text/html", PAGES[path])
        elif path == "/robots.txt":
            self._reply(200, "text/plain", "User-agent: *\nDisallow: /private/\n")
        elif path == "/api/stock":
            self._reply(200, "application/json", "{}")
        elif path in {"/items", "/partner", "/private/report", "/private/account"}:
            self._reply(200, "text/html", f"<title>{path}</title><h1>{path}</h1>")
        else:
            self._reply(404, "text/html", "<title>Not found</title>")

    def do_POST(self):
        self.server.requests.append(("POST", self.path))
        self._reply(200, "text/html", "")

    def _reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def shop():
    """A small local site with known pages and deliberate faults."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.requests = []
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()
