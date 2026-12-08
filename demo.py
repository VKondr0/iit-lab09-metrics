import json
import math
import os
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

APP = os.getenv("APP_URL", "http://127.0.0.1:9091")
PROM = os.getenv("PROM_URL", "http://127.0.0.1:9090")
GRAFANA = os.getenv("GRAFANA_URL", "http://127.0.0.1:3000")
SECONDS = max(20, int(os.getenv("DEMO_SECONDS", "45")))


def get(url):
    with urlopen(url, timeout=4) as r:
        return json.load(r)


def query(expr):
    return get(PROM + "/api/v1/query?" + urlencode({"query": expr}))["data"]["result"]


def wait(check, seconds=100):
    stop = monotonic() + seconds
    while monotonic() < stop:
        try:
            if found := check():
                return found
        except (URLError, TimeoutError):
            pass
        sleep(1)
    raise RuntimeError("Service or metric did not become ready")


def hit(route, expected):
    try:
        with urlopen(APP + "/demo/" + route, timeout=3) as r:
            code = r.status
    except HTTPError as e:
        code = e.code
        e.close()
    assert code == expected, (route, code)


def main():
    wait(lambda: get(APP + "/health"))
    with urlopen(APP + "/metrics", timeout=4) as r:
        assert b"# TYPE lab09_http_requests_total counter" in r.read()
    wait(lambda: any(s["value"][1] == "1" for s in query('up{job="app"}')))
    print("Prometheus target app: UP", flush=True)
    end = monotonic() + SECONDS
    cycle = 0
    while monotonic() < end:
        hit("info", 200)
        hit("info", 200)
        if cycle % 2 == 0:
            hit("warn", 429)
        if cycle % 4 != 0:
            hit("error", 503)
        cycle += 1
        sleep(0.7 if (cycle // 10) % 2 else 0.3)
    rows = wait(lambda: query("sum by (status) (lab09_http_requests_total)"))
    counts = {r["metric"]["status"]: int(float(r["value"][1])) for r in rows}
    assert all(counts.get(code, 0) > 0 for code in ("200", "429", "503")), counts
    print("HTTP counters:", counts, flush=True)
    q = '1000 * histogram_quantile(0.95, sum by (le) (rate(lab09_http_request_duration_seconds_bucket[30s])))'
    p95 = float(wait(lambda: query(q))[0]["value"][1])
    assert math.isfinite(p95) and p95 > 0, p95
    print(f"p95: {p95:.2f} ms", flush=True)
    dash = wait(lambda: get(GRAFANA + "/api/dashboards/uid/iit-lab09-metrics"))
    assert len(dash["dashboard"]["panels"]) == 4
    print("Grafana dashboard: 4 panels", flush=True)


if __name__ == "__main__":
    main()
