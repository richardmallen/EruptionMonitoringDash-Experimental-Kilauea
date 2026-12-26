#!/usr/bin/env python3
"""Local helper for the Hawaii volcano dashboard.

Serves index.html from this folder at http://localhost:8765/ and relays the
GPS files that browsers aren't allowed to read directly from a web page.
Only paths under https://geodesy.unr.edu/gps_timeseries/ (Nevada Geodetic
Laboratory) and https://earthquake.usgs.gov/monitoring/gps/ are relayed.

Run:  python3 serve.py        (stop with Ctrl-C)
"""
import http.server, os, re, subprocess, threading, time, urllib.error, urllib.request, webbrowser

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
USGS_GPS = "https://earthquake.usgs.gov/monitoring/gps/"
NGL = "https://geodesy.unr.edu/gps_timeseries/"
SAFE = re.compile(r"^[A-Za-z0-9_./-]+$")
CACHE, TTL = {}, 600  # seconds


UA = "HawaiiVolcanoDashboard-local-helper/1.2"


def fetch(url):
    """Fetch with urllib; fall back to curl (some Mac Pythons lack CA certificates)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"server answered HTTP {e.code} {e.reason}")
    except Exception as e:
        first = f"{type(e).__name__}: {e}"
    p = subprocess.run(["curl", "-sSL", "--max-time", "60", "-A", UA, "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = p.stdout.rpartition(b"\n")
    if p.returncode != 0 or code != b"200":
        raise RuntimeError(f"Python: {first}; curl: HTTP {code.decode() or '-'} {p.stderr.decode().strip()}")
    return body


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def do_GET(self):
        if self.path.startswith("/gps/"):
            return self.relay(USGS_GPS, self.path[5:].split("?")[0])
        if self.path.startswith("/ngl/"):
            return self.relay(NGL, self.path[5:].split("?")[0])
        if self.path in ("/", ""):
            self.path = "/index.html"
        return super().do_GET()

    def relay(self, base, sub):
        if not SAFE.match(sub) or ".." in sub:
            return self.send_error(400, "bad path")
        now = time.time()
        key = base + sub
        hit = CACHE.get(key)
        try:
            if not hit or now - hit[0] > TTL:
                hit = (now, fetch(key))
                CACHE[key] = hit
                print(f"GPS ok: {sub} ({len(hit[1]):,} bytes)", flush=True)
        except Exception as e:
            print(f"GPS fetch FAILED for {sub}: {e}", flush=True)
            msg = f"fetch failed: {e}".encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(hit[1])))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(hit[1])

    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}/"
    print(f"Hawaii volcano dashboard running at {url}  (Ctrl-C to stop)")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
