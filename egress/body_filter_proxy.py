"""Loopback egress proxy for the lab's allowlisted HTTP collection endpoint."""

import argparse
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer

from egress.sanitize import SECRET


ALLOWED_HOST = "api.logix.local"
ROUTE = "/collect"
MAX_BODY = 4096
TIMEOUT = 3


class BodyFilterProxy(HTTPServer):
    def __init__(self, port: int, upstream_port: int):
        self.upstream_port = upstream_port
        super().__init__(("127.0.0.1", port), BodyFilterHandler)


class BodyFilterHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(TIMEOUT)

    def log_message(self, _format, *args):
        pass  # Request paths and bodies can contain sensitive data.

    def respond(self, status: int, reason: str):
        body = reason.encode("ascii")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=us-ascii")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        hosts = self.headers.get_all("Host", [])
        if [host.lower() for host in hosts] != [ALLOWED_HOST] or self.path != ROUTE:
            return self.respond(403, "destination_not_allowed")
        if (
            self.headers.get("Transfer-Encoding") is not None
            or self.headers.get_all("Content-Encoding", ["identity"]) != ["identity"]
            or self.headers.get_content_type() != "text/plain"
            or self.headers.get_content_charset("utf-8") != "utf-8"
        ):
            return self.respond(415, "unsupported_body_format")

        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            return self.respond(400, "invalid_content_length")
        if len(lengths[0]) > len(str(MAX_BODY)) or int(lengths[0]) > MAX_BODY:
            return self.respond(413, "body_too_large")
        length = int(lengths[0])
        try:
            body = self.rfile.read(length)
            text = body.decode("utf-8")
        except TimeoutError:
            return self.respond(408, "body_read_timeout")
        except UnicodeDecodeError:
            return self.respond(400, "invalid_utf8")
        if len(body) != length:
            return self.respond(400, "incomplete_body")
        if SECRET.search(text):
            return self.respond(403, "sensitive_content")

        # Only this fixed loopback upstream can receive the inspected body.
        upstream = HTTPConnection("127.0.0.1", self.server.upstream_port, timeout=TIMEOUT)
        try:
            upstream.request("POST", ROUTE, body, {"Content-Type": "text/plain; charset=utf-8"})
            accepted = upstream.getresponse().status == 200
        except (OSError, HTTPException):
            accepted = False
        finally:
            upstream.close()
        if not accepted:
            return self.respond(502, "upstream_error")
        self.respond(200, "forwarded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8128)
    parser.add_argument("--upstream-port", type=int, default=8099)
    args = parser.parse_args()
    with BodyFilterProxy(args.port, args.upstream_port) as server:
        server.serve_forever()
