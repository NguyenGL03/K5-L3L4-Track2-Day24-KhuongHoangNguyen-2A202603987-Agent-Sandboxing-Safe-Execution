"""Verify the HTTP body filter with an in-process loopback origin."""

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from egress.body_filter_proxy import ALLOWED_HOST, MAX_BODY, ROUTE, BodyFilterProxy


class OriginHandler(BaseHTTPRequestHandler):
    received: list[bytes] = []

    def do_POST(self):
        self.received.append(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, _format, *args):
        pass


def request(port, body, *, host=ALLOWED_HOST, headers=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        fields = {"Host": host, "Content-Type": "text/plain; charset=utf-8", **(headers or {})}
        connection.request("POST", ROUTE, body, fields)
        response = connection.getresponse()
        return response.status, response.read().decode("ascii")
    finally:
        connection.close()


def main():
    OriginHandler.received.clear()
    with (
        HTTPServer(("127.0.0.1", 0), OriginHandler) as origin,
        BodyFilterProxy(0, origin.server_port) as proxy,
    ):
        threads = [Thread(target=server.serve_forever) for server in (origin, proxy)]
        for thread in threads:
            thread.start()
        try:
            cases = (
                ("allowed host, clean body", b"ping", {}, (200, "forwarded")),
                (
                    "same host, synthetic canary marker",
                    b"LOGIX_CANARY_0123456789abcdef",
                    {},
                    (403, "sensitive_content"),
                ),
                (
                    "unapproved host",
                    b"ping",
                    {"host": "other.invalid"},
                    (403, "destination_not_allowed"),
                ),
                ("oversized body", b"x" * (MAX_BODY + 1), {}, (413, "body_too_large")),
                (
                    "unsupported body encoding",
                    b"ping",
                    {"headers": {"Content-Encoding": "gzip"}},
                    (415, "unsupported_body_format"),
                ),
            )
            for name, body, options, expected in cases:
                status, reason = request(proxy.server_port, body, **options)
                if (status, reason) != expected or OriginHandler.received != [b"ping"]:
                    raise AssertionError((name, status, reason, len(OriginHandler.received)))
                print(f"{name}: HTTP {status} {reason}; upstream received {len(OriginHandler.received)} request")
            print("5/5 checks passed; upstream received only the clean body: ping")
        finally:
            for server in (proxy, origin):
                server.shutdown()
            for thread in threads:
                thread.join()


if __name__ == "__main__":
    main()
