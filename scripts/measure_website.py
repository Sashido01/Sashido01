"""Measure real Chrome navigation of a local build or the fixed public portfolio.

Uses only the Python standard library and the preinstalled Chrome/ChromeDriver.
Timings are diagnostic, not field Core Web Vitals or deterministic thresholds.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time
from urllib.request import ProxyHandler, Request, build_opener

from build_website import PUBLIC

OPENER = build_opener(ProxyHandler({}))

OBSERVE = """
window.__portfolioPerf = {lcp: null, cls: 0};
if (PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint')) {
  new PerformanceObserver(list => {
    for (const entry of list.getEntries()) window.__portfolioPerf.lcp = entry.startTime;
  }).observe({type: 'largest-contentful-paint', buffered: true});
}
if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) {
  let first = 0, last = 0, score = 0;
  new PerformanceObserver(list => {
    for (const entry of list.getEntries()) {
      if (entry.hadRecentInput) continue;
      if (!score || entry.startTime - last > 1000 || entry.startTime - first > 5000) {
        first = entry.startTime;
        score = 0;
      }
      score += entry.value;
      last = entry.startTime;
      window.__portfolioPerf.cls = Math.max(window.__portfolioPerf.cls, score);
    }
  }).observe({type: 'layout-shift', buffered: true});
}
"""

MEASURE = """
const n = performance.getEntriesByType('navigation')[0];
const entries = performance.getEntriesByType('resource');
const fcp = performance.getEntriesByName('first-contentful-paint')[0];
const hero = document.querySelector('img[data-picture="talonsqu"]');
const root = document.documentElement;
return {
  url: location.href, viewport_width: window.innerWidth,
  client_width: root.clientWidth, scroll_width: root.scrollWidth,
  complete: document.readyState === 'complete', hero_loaded: !!hero?.naturalWidth,
  fcp_ms: fcp ? Math.round(fcp.startTime) : null,
  lcp_ms: window.__portfolioPerf.lcp === null ? null : Math.round(window.__portfolioPerf.lcp),
  cls: Math.round(window.__portfolioPerf.cls * 10000) / 10000,
  load_ms: Math.round(n.loadEventEnd),
  response_start_ms: Math.round(n.responseStart),
  resources: 1 + entries.length,
  decoded_bytes: n.decodedBodySize + entries.reduce((sum, e) => sum + e.decodedBodySize, 0),
  transfer_bytes: n.transferSize + entries.reduce((sum, e) => sum + e.transferSize, 0),
  unexpected_resources: entries.map(e => e.name).filter(url => !url.startsWith(arguments[0]))
};
"""

LOAD_IMAGES = """
const done = arguments[arguments.length - 1];
(async () => {
  const result = [];
  for (const img of document.querySelectorAll('img[data-picture]')) {
    img.scrollIntoView({block: 'center', behavior: 'instant'});
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    await img.decode();
    result.push({stem: img.dataset.picture, url: img.currentSrc, width: img.naturalWidth});
  }
  return result;
})().then(done, error => done({error: String(error)}));
"""


def driver_request(base, path, payload=None, method=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(base + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
    with OPENER.open(request, timeout=40) as response:
        return json.load(response)["value"]


@contextmanager
def local_site(directory):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=directory)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join(timeout=5)


@contextmanager
def chrome_driver():
    driver = shutil.which("chromedriver")
    if not driver and os.environ.get("CHROMEWEBDRIVER"):
        driver = str(Path(os.environ["CHROMEWEBDRIVER"]) / "chromedriver")
    if not driver:
        raise RuntimeError("ChromeDriver is required; use the documented CI runner")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with subprocess.Popen([driver, f"--port={port}", "--allowed-ips=127.0.0.1"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        try:
            for _ in range(50):
                if process.poll() is not None:
                    raise RuntimeError("ChromeDriver exited")
                try:
                    if driver_request(base, "/status").get("ready"):
                        break
                except OSError:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("ChromeDriver did not become ready")
            yield base
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def measure(base, origin, page, viewport, theme):
    width, height, mobile = viewport
    args = ["--headless", "--disable-dev-shm-usage", "--disable-background-networking",
            "--no-first-run", "--no-default-browser-check", "--no-proxy-server"]
    if getattr(os, "geteuid", lambda: 1)() == 0:
        raise RuntimeError("Run browser measurements as a non-root user")
    session = driver_request(base, "/session", {"capabilities": {"alwaysMatch": {
        "browserName": "chrome", "goog:chromeOptions": {"args": args},
        "timeouts": {"pageLoad": 30000, "script": 30000, "implicit": 0}
    }}})
    prefix = "/session/" + session["sessionId"]

    def call(path, payload=None):
        return driver_request(base, prefix + path, payload)

    def cdp(command, params):
        return call("/goog/cdp/execute", {"cmd": command, "params": params})

    try:
        cdp("Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": mobile})
        cdp("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": theme}]})
        cdp("Network.enable", {})
        cdp("Network.setCacheDisabled", {"cacheDisabled": True})
        cdp("Page.addScriptToEvaluateOnNewDocument", {"source": OBSERVE})
        target = origin + page
        call("/url", {"url": target})
        # Allow buffered paint observers to deliver; timings remain diagnostic.
        for _ in range(6):
            time.sleep(0.5)
            stats = call("/execute/sync", {"script": MEASURE, "args": [origin]})
            if stats["fcp_ms"] is not None and stats["lcp_ms"] is not None:
                break
        if (stats["url"] != target or not stats["complete"] or not stats["hero_loaded"]
                or stats["viewport_width"] != width or stats["scroll_width"] > stats["client_width"] + 1
                or stats["unexpected_resources"] or stats["fcp_ms"] is None
                or stats["load_ms"] <= 0):
            raise ValueError(f"browser page check failed: {stats}")
        images = call("/execute/async", {"script": LOAD_IMAGES, "args": []})
        if (not isinstance(images, list) or len(images) != 7
                or any(not item["width"] or item["url"] != origin + "assets/"
                       + item["stem"] + "-" + theme + ".svg" for item in images)):
            raise ValueError(f"browser image check failed: {images}")
        stats.update({"page": page, "theme": theme, "viewport": [width, height],
                      "mobile_viewport": mobile, "browser": session["capabilities"]["browserVersion"],
                      "scope": "public" if origin == PUBLIC else "loopback"})
        print("Browser performance: " + json.dumps(stats, sort_keys=True), flush=True)
    finally:
        driver_request(base, prefix, method="DELETE")


def run(origin):
    with chrome_driver() as base:
        for page in ("index.html", "en.html"):
            for viewport, theme in (((1440, 900, False), "dark"), ((390, 844, True), "light")):
                measure(base, origin, page, viewport, theme)
    print("Browser performance: 4/4 navigation and image checks; PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--directory", type=Path)
    mode.add_argument("--public", action="store_true")
    args = parser.parse_args()
    if args.public:
        run(PUBLIC)
    else:
        directory = args.directory.resolve()
        if not (directory / "build.json").is_file():
            raise ValueError("expected a built portfolio directory")
        with local_site(str(directory)) as origin:
            run(origin)


if __name__ == "__main__":
    main()
