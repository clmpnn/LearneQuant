#!/usr/bin/env python3
"""Does the Python that The Forge exports give the same numbers as the site?

    pip install playwright pandas scipy
    playwright install chromium
    python3 tools/test_export.py

For each strategy it sets up The Forge in a real browser, downloads strategy.py and
data.csv, runs the script, and compares the results with those of the browser.
"""
import functools
import http.server
import json
import pathlib
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOLERANCE = 1e-5

# What a visitor can change. Every built-in strategy is added below.
SETTINGS = {
    "the default": {},
    "a stop-loss of 3%": {"stop": 3, "params": {"L": 20}},
    "a stop-loss on five assets": {"stop": 8, "market": {"assets": 5}},
    "a drawdown limit": {"ddLimit": 15},
    "a stop-loss and a drawdown limit": {"stop": 6, "ddLimit": 15},
    "a smoothed z-score": {"shape": "z", "smooth": 5},
    "tanh": {"shape": "tanh"},
    "a flat size": {"sizing": "flat", "shape": "sign", "stop": 7},
    "Kelly": {"sizing": "kelly", "shape": "sign"},
    "linear sizing": {"sizing": "linear"},
    "a delay of two days": {"execLag": 2, "stop": 5},
    "no delay": {"execLag": 0, "stop": 5},
    "every other operator": {"market": {"assets": 6}, "expr": " + ".join([
        "ts_rank(close, 30)", "decay_linear(returns, 10)", "slope(close, 25) / close",
        "rsi(close, 14) / 100", "ts_argmax(high, 20) / 20", "ts_argmin(low, 20) / 20",
        "covariance(returns, volume / adv20, 20)", "scale(returns)", "cs_zscore(delta(close, 5))",
        "signedpower(returns, 0.5)", "round(3 * tanh(zscore(vwap, 30)))", "product(1 + returns, 5)",
        "(close > open && volume > adv20 ? 1 : -1)", "min(returns, 0)", "max(returns, 0)",
        "fill(hold(returns > 0.03), 0)", "log(cap) / 100", "!(close < open)"])},
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/"


def with_changes(base, changes):
    config = json.loads(json.dumps(base))
    config["market"].update(changes.get("market", {}))
    config.update({k: v for k, v in changes.items() if k != "market"})
    return config


def click(page, what):
    page.evaluate("s => document.querySelector('#forge ' + s).click()", what)


def export_and_run(page, folder):
    click(page, "[data-act=run]")
    page.wait_for_function("document.querySelector('#fgResults').textContent.includes('Sharpe')")
    click(page, "[data-act=export]")
    for button, name in ("py", "strategy.py"), ("csv", "data.csv"):
        with page.expect_download() as download:
            click(page, f"[data-dl={button}]")
        download.value.save_as(folder / name)
    done = subprocess.run([sys.executable, "strategy.py", "data.csv"], cwd=folder,
                          capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr.strip().splitlines()[-1])
    return dict(line.strip().split(": ", 1) for line in done.stdout.splitlines())


def main():
    failed = 0
    with sync_playwright() as p:
        context = p.chromium.launch().new_context(accept_downloads=True, service_workers="block")
        page = context.new_page()
        page.goto(serve())
        page.wait_for_function("document.querySelector('#forge [data-act=run]')")
        base, presets = page.evaluate("[__FORGE_ENGINE__.DEFAULT_CFG, __FORGE_ENGINE__.PRESETS]")

        cases = dict(SETTINGS)
        for key, preset in presets.items():
            cases[f"built-in: {preset['name']}"] = {
                "preset": key, "expr": preset["expr"], "params": preset.get("params", {}),
                "shape": preset.get("shape", "raw"), "market": {"assets": preset.get("assets", 1)}}

        for name, changes in cases.items():
            config = with_changes(base, changes)
            page.evaluate("c => localStorage.setItem('qr-forge-v1', JSON.stringify("
                          "{cfg: c, trials: 0, guide: {}, seenPeek: true}))", config)
            page.reload()
            page.wait_for_function("document.querySelector('#forge [data-act=run]')")
            site = page.evaluate("c => { const m = __FORGE_ENGINE__.run(c, null, 1).m; return "
                                 "{sharpe: m.sharpe, ann_return: m.ann, max_dd: m.maxDD, turnover: m.turnover}; }",
                                 config)
            with tempfile.TemporaryDirectory() as folder:
                try:
                    script = export_and_run(page, pathlib.Path(folder))
                    gap = max(abs(float(script[k]) - site[k]) for k in site)
                    problem = "" if gap < TOLERANCE else (
                        f"the site says {site['sharpe']:.4f}, the script {float(script['sharpe']):.4f}")
                except RuntimeError as error:
                    problem = f"the script stops: {error}"
            failed += bool(problem)
            print(f"  {'FAIL' if problem else 'pass'}  {name}{': ' if problem else ''}{problem}")
        print(f"\n{len(cases) - failed} of {len(cases)} strategies give the same numbers")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
