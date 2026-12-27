"""Replay Windows guest pages on the reference desktop and measure rendering only."""
import argparse
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
from threading import Thread

from playwright.sync_api import sync_playwright

QUERIES = ["a", "an", "ang", "zz", "001-2", ""]
MEASURE = """async queries => {
    const field = document.querySelector('#searchInput, #search');
    const visible = () => Array.from(document.querySelectorAll('tbody tr'))
        .filter(row => row.checkVisibility())
        .map(row => Number(row.querySelector('a[href^="/edit/"]').pathname.split('/').pop()));
    const initial = visible();
    const samples = [];
    field.focus();
    for (let round = 0; round <= 5; round++) {
        for (const query of queries) {
            field.value = query;
            const input = new Event('input', {bubbles: true});
            samples.push(await new Promise(resolve => {
                const start = performance.now();
                field.dispatchEvent(input);
                requestAnimationFrame(() => requestAnimationFrame(() => {
                    const ms = performance.now() - start;
                    resolve({round, query, ms, ids: visible()});
                }));
            }));
        }
    }
    return {initial, samples};
}"""


def verify(result, legacy):
    """Match the whole ordered ID list, including the transitions through zero rows."""
    order = result["initial"]
    assert sorted(order) == list(range(1, 5001))
    if not legacy:
        assert order == sorted(order, key=lambda key: ((key - 1) % 3, key))
    first = [key for key in order if key % 3 == 1]
    expected = [order, first, first, [], [key for key in order if key % 3 != 2], order]
    assert len(result["samples"]) == 36
    for index, row in enumerate(result["samples"]):
        run, step = divmod(index, 6)
        assert row["round"] == run and row["query"] == QUERIES[step]
        assert row["ids"] == expected[step], f"Wrong row order or membership at run {run}, step {step}"
    times = [row["ms"] for row in result["samples"] if row["round"]]
    result.update(times_ms=times, p95_ms=sorted(times)[28])


def measure(browser, url, legacy):
    page = browser.new_page(viewport={"width": 1280, "height": 800}, color_scheme="light")
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda req: errors.append(req.url))
    page.on("response", lambda res: errors.append(res.url) if not res.ok else None)
    page.goto(url, wait_until="networkidle")
    page.wait_for_selector("#searchInput" if legacy else "#search:enabled")
    assert page.evaluate("document.visibilityState==='visible' && devicePixelRatio===1 && visualViewport.scale===1")
    assert legacy or page.locator("html").get_attribute("data-bs-theme") == "light"
    page.on("request", lambda req: requests.append(req.url))
    result = page.evaluate(MEASURE, QUERIES)
    page.close()
    assert not errors and not requests, (errors, requests)
    result["search_requests"] = requests
    verify(result, legacy)
    return result


def replay(browser, folder, legacy):
    handler = partial(SimpleHTTPRequestHandler, directory=folder)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            return measure(browser, f"http://127.0.0.1:{server.server_port}/", legacy)
        finally:
            server.shutdown()
            thread.join()


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled to verify every result")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path)
    parser.add_argument("chromium", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.captures / "manifest.json").read_text(encoding="utf-8"))
    actual = {p.relative_to(args.captures).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in args.captures.rglob("*") if p.is_file() and p != args.captures / "manifest.json"}
    assert actual == manifest["files"]
    cpu = next(line for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))
    report = dict(manifest=manifest, cpu=cpu.split(":", 1)[1].strip(), system=platform.platform(),
                  view="1280x800 100% guest light, single active tab, no throttling")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        report["chromium"] = browser.version
        for name in ("legacy", "current"):
            report[name] = replay(browser, args.captures / name, name == "legacy")
            print(name, "p95 (ms)", report[name]["p95_ms"])
        browser.close()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream)
    if report["current"]["p95_ms"] > 200:
        raise SystemExit("Phone Catalog 2.0 exceeded 200 ms p95")


if __name__ == "__main__":
    main()
