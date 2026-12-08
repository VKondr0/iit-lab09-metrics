import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import perf_counter, sleep
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

FLUENTD_URL = os.getenv("FLUENTD_URL", "")
ROUTES = {
    "/": (200, "INFO", "Opened the lab API", 0.005),
    "/demo/info": (200, "INFO", "Catalog opened", 0.012),
    "/demo/warn": (429, "WARN", "Demo request limit reached", 0.045),
    "/demo/error": (503, "ERROR", "Demo dependency unavailable", 0.12),
}
REQUESTS = Counter("lab09_http_requests", "HTTP responses by route and status", ["route", "status"])
LATENCY = Histogram("lab09_http_request_duration_seconds", "HTTP request handling time", ["route"],
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.25, 0.5, 1.0))
for route, (status, _, _, _) in ROUTES.items():
    REQUESTS.labels(route, str(status))
    LATENCY.labels(route)


def write_log(event):
    raw = json.dumps(event).encode()
    if not FLUENTD_URL:
        print(raw.decode(), flush=True)
        return
    try:
        request = Request(FLUENTD_URL, data=raw, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=2) as response:
            response.read()
    except OSError:
        print(raw.decode(), flush=True)


class Handler(BaseHTTPRequestHandler):
    def send_payload(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def respond(self, status, payload):
        self.send_payload(status, json.dumps(payload, ensure_ascii=False).encode(),
                          "application/json; charset=utf-8")

    def do_GET(self):
        start = perf_counter()
        path = urlsplit(self.path).path
        if path == "/metrics":
            self.send_payload(200, generate_latest(), CONTENT_TYPE_LATEST)
            return
        if path == "/health":
            self.respond(200, {"status": "ok"})
            return
        route = path if path in ROUTES else "unknown"
        status, level, message, delay = ROUTES.get(route, (404, "WARN", "Unknown route", 0))
        if delay:
            sleep(delay)
        request_id = uuid.uuid4().hex
        self.respond(status, {"request_id": request_id, "message": message})
        elapsed = perf_counter() - start
        REQUESTS.labels(route, str(status)).inc()
        LATENCY.labels(route).observe(elapsed)
        write_log({"request_id": request_id, "service": "lab09-api", "level": level,
                   "status_code": status, "route": route, "message": message,
                   "duration_ms": round(elapsed * 1000, 3)})

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9091), Handler).serve_forever()
