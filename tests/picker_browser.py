"""Optional Chromium UI regression + benchmark. Install playwright and chromium.
Run on either ref: python tests/picker_browser.py --web /path/to/checkout/web
All HTTP/WebSocket traffic is intercepted; no terminal or SSH session opens.
"""
import argparse
import json
import mimetypes
import statistics
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--web", type=Path, default=Path(__file__).resolve().parents[1] / "web")
parser.add_argument("--chromium", default=None, help="optional system Chromium executable")
args = parser.parse_args()
origin = "http://127.0.0.1:7357"


def check(browser, n):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    records = [dict(id=f"host-{i:04}", name=f"Lab {i}", kind="ssh", detail=f"user@lab-{i}", source="ssh_config") for i in range(n)]
    requests, sockets, errors = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route_web_socket("**/*", lambda ws: sockets.append(ws.url))

    def respond(route):
        url = route.request.url
        assert url.startswith(origin + "/")
        path = url[len(origin):].split("?")[0]
        if path == "/api/targets":
            requests.append(path)
            route.fulfill(json=records)
        else:
            file = args.web / (path[1:] or "index.html")
            route.fulfill(path=file, content_type=mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    page.route("**/*", respond)
    page.goto(origin)
    page.wait_for_function("n => document.querySelector('#home-list').children.length === n", arg=n)
    page.locator("#btn-new").click()
    page.wait_for_function("n => document.querySelector('#picker-list').children.length === n", arg=n)
    assert len(requests) == 2
    filt = page.locator("#picker-filter")
    selected = page.locator("#picker-list .selected")
    filt.press("ArrowUp")
    assert selected.get_attribute("href") == "/?t=" + records[-1]["id"]
    filt.press("ArrowDown")
    assert selected.get_attribute("href") == "/?t=" + records[0]["id"]
    # Time the actual synchronous DOM key handler including scroll/layout, not
    # Playwright transport or browser launch. Verify identical final selection.
    ms = page.evaluate("""() => {
      const input = document.querySelector('#picker-filter');
      const keys = Array.from({ length: 24 }, (_, i) => new KeyboardEvent('keydown',
        { key: i < 12 ? 'ArrowDown' : 'ArrowUp', cancelable: true, bubbles: true }));
      const selected = () => document.querySelector('#picker-list .selected').getAttribute('href');
      const first = selected(), samples = [];
      for (let trial = 0; trial < 6; trial++) {
        const start = performance.now();
        for (const key of keys) input.dispatchEvent(key);
        const elapsed = (performance.now() - start) / keys.length;
        if (selected() !== first) throw new Error('selection diverged');
        if (trial) samples.push(elapsed);
      }
      return samples;
    }""")
    filt.fill("zzzz")
    filt.press("ArrowDown")
    assert selected.count() == 0
    filt.fill(records[-1]["id"])
    filt.press("ArrowUp")
    assert selected.count() == 1 and selected.get_attribute("href") == "/?t=" + records[-1]["id"]
    filt.press("Enter")
    page.wait_for_function("document.querySelectorAll('#tabs .tab').length === 1")
    page.wait_for_timeout(100)
    assert len(sockets) == 1 and "target=" + records[-1]["id"] in sockets[0], sockets
    assert not errors, errors
    page.close()
    return {"targets": n, "median_ms_per_key": statistics.median(ms), "samples_ms_per_key": ms}


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=args.chromium, args=["--disable-dev-shm-usage"])
    for count in (1, 32, 128, 512):
        print(json.dumps(check(browser, count)), flush=True)
    browser.close()
