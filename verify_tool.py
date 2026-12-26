#!/usr/bin/env python3
"""Verify index.html self-containment, JS syntax, exact 2026-12-26 pricing formulas, and CLI scripts."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
INDEX_HTML = ROOT / "index.html"


class AssetAndIdChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.external_assets: list[str] = []
        self.ids: list[str] = []
        self.scripts: list[str] = []
        self._in_script = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "script":
            src = attr_map.get("src")
            if src:
                self.external_assets.append(f"script:{src}")
            else:
                self._in_script = True
                self._buf = []
        if tag == "link":
            href = attr_map.get("href", "")
            if href and (href.startswith("http://") or href.startswith("https://") or href.startswith("//")):
                self.external_assets.append(f"link:{href}")
        if "id" in attr_map and attr_map["id"]:
            self.ids.append(attr_map["id"])

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_script:
            self.scripts.append("".join(self._buf))
            self._in_script = False


def find_node() -> str:
    node = shutil.which("node")
    if node:
        return node
    for candidate in ("/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if Path(candidate).exists():
            return candidate
    raise RuntimeError("Node.js is required for JS syntax and formula verification.")


def verify_html_and_js(node_bin: str) -> None:
    html = INDEX_HTML.read_text(encoding="utf-8")
    checker = AssetAndIdChecker()
    checker.feed(html)

    assert not checker.external_assets, f"External assets found: {checker.external_assets}"
    dups = {i for i in checker.ids if checker.ids.count(i) > 1}
    assert not dups, f"Duplicate HTML IDs: {dups}"
    assert len(checker.scripts) == 1, f"Expected 1 inline script, found {len(checker.scripts)}"

    script_src = checker.scripts[0]
    assert "2026-12-03" not in html, "Stale 2026-12-03 promo reference found in index.html"
    assert "studio.imzyw.com/api/open/v1" in html, "Missing global white-label studio.imzyw.com/api/open/v1 in index.html!"
    assert "model-394873088030400010" in html, "Missing Meta Muse Video 2 in index.html!"
    allowed_hosts = {
        "studio.imzyw.com",
        "yw.ljvideo.cn",
        "ai.gptyw.pro",
        "www.z2u.com",
        "github.com",
        "docs.volcengine.com",
    }
    found_hosts = set(re.findall(r"https://([a-zA-Z0-9.-]+)", html))
    unexpected_hosts = found_hosts - allowed_hosts
    assert not unexpected_hosts, f"Unexpected external host(s) in index.html: {unexpected_hosts}"
    assert not re.search(r"\b(sk-[a-zA-Z0-9]{16,}|ghp_[a-zA-Z0-9]{16,}|1[3-9][0-9]{9})\b", html), "Potential secret/phone found!"

    tmp_js = ROOT / ".verify_inline_tmp.js"
    try:
        tmp_js.write_text(script_src, encoding="utf-8")
        subprocess.run([node_bin, "--check", str(tmp_js)], check=True)
    finally:
        if tmp_js.exists():
            tmp_js.unlink()

    marker = "function el("
    assert marker in script_src, "Marker 'function el(' missing in inline JS"
    pure_js = script_src.split(marker, 1)[0]

    test_driver = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const code = process.argv[1];
const sandbox = {
  Intl, Math, Number, Date, Object, Array, JSON, console,
  document: { getElementById: () => ({}) }
};
vm.createContext(sandbox);
vm.runInContext(code + "\nthis.__api = { FAMILIES, SAMPLES, calculate, report };", sandbox);
const { calculate, report } = sandbox.__api;

// 1. Seedance 2.6: all 5 modes at 30s 720P -> Flash Per-Run (¥3.00) wins!
const s26_30 = calculate({
  family: "seedance-2.6", duration: 30, resolution: "720P",
  attempts: 1, clips: 10, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: true, sample: "sd26-5s"
});
assert.equal(s26_30.routeResults.length, 5);
assert.equal(s26_30.bestRoute.modelId, "model-392334768842175204");
assert.equal(s26_30.bestRoute.attemptCost, 3000000);
assert.equal(s26_30.official.range[0], 30 * 1510000);
assert.equal(s26_30.routeResults.find(r => r.id === "sd26-flash-sec").attemptCost, 3600000);
assert.equal(s26_30.routeResults.find(r => r.id === "sd26-flag-sec").attemptCost, 9900000);
assert.equal(s26_30.routeResults.find(r => r.id === "sd26-super-run").attemptCost, 5000000);
assert.equal(s26_30.routeResults.find(r => r.id === "sd26-flag-run").attemptCost, 8200000);

// 2. Seedance 2.6 at 10s 720P -> Flash Per-Second (¥1.20) wins!
const s26_10 = calculate({
  family: "seedance-2.6", duration: 10, resolution: "720P",
  attempts: 3, clips: 20, official: "enhanced", tokens: NaN, videoInput: false,
  workflow: true, sample: "sd26-5s"
});
assert.equal(s26_10.bestRoute.modelId, "model-392400771926196214");
assert.equal(s26_10.bestRoute.attemptCost, 1200000);
assert.equal(s26_10.official.range[0], 15 * 1814000);
assert.equal(s26_10.workflowResult.clipCost, 2 * 600000 + 1200000);

// 3. Seedance 2.6 at 4s -> Full Saver (5-30s) & Flagship (10-30s) must be ineligible!
const s26_4 = calculate({
  family: "seedance-2.6", duration: 4, resolution: "720P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(s26_4.routeResults.find(r => r.id === "sd26-super-run").eligible, false);
assert.equal(s26_4.routeResults.find(r => r.id === "sd26-flag-sec").eligible, false);

// 4. Meta Muse Video 2 30s 720P Native Audio -> flat ¥1.90 vs ¥17.28 ($2.40) official!
const muse_30 = calculate({
  family: "muse-video-2", duration: 30, resolution: "720P",
  attempts: 1, clips: 10, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(muse_30.bestRoute.modelId, "model-394873088030400010");
assert.equal(muse_30.bestRoute.attemptCost, 1900000);
assert.equal(muse_30.official.range[0], 30 * 576000);

// 5. HappyWan 45s 720P -> Per-Run (¥7.475) beats Special Per-Sec (¥8.10) & Bailian (¥27.00)!
const hw_45_720 = calculate({
  family: "happywan", duration: 45, resolution: "720P",
  attempts: 1, clips: 10, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(hw_45_720.official.range[0], 27000000);
assert.equal(hw_45_720.bestRoute.modelId, "model-391156574416556714");
assert.equal(hw_45_720.bestRoute.attemptCost, 7475000);

// 6. HappyWan 45s 1080P -> Per-Run ineligible, Special (¥0.30/s = ¥13.50) beats Bailian (¥54.00) by 75.0%!
const hw_45_1080 = calculate({
  family: "happywan", duration: 45, resolution: "1080P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(hw_45_1080.routeResults.find(r => r.id === "hw-per-run").eligible, false);
assert.equal(hw_45_1080.bestRoute.modelId, "model-388373234946412546");
assert.equal(hw_45_1080.bestRoute.attemptCost, 45 * 300000);
assert.equal(hw_45_1080.official.range[0], 54000000);

// 7. HappyWan 5s 480P -> Special (10-45s) ineligible, High-Quota (¥0.138/s) eligible!
const hw_5_480 = calculate({
  family: "happywan", duration: 5, resolution: "480P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(hw_5_480.routeResults.find(r => r.id === "hw-special-sec").eligible, false);
assert.equal(hw_5_480.bestRoute.modelId, "model-179675078077178843");
assert.equal(hw_5_480.bestRoute.attemptCost, 5 * 138000);

// 8. PixVerse V7 60s 1080P = ¥20.70 exact!
const pv7 = calculate({
  family: "pixverse-v7", duration: 60, resolution: "1080P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(pv7.bestRoute.modelId, "model-1797423901545409");
assert.equal(pv7.bestRoute.attemptCost, 20700000);
assert.equal(pv7.official, null);

// 9. Kling 4.5 45s 1080P = ¥28.4625 exact!
const kling = calculate({
  family: "kling-4.5", duration: 45, resolution: "1080P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(kling.bestRoute.modelId, "model-390902319505469232");
assert.equal(kling.bestRoute.attemptCost, 28462500);

// 10. Seedance 2.5 30s 720P = ¥9.867 exact!
const sd25 = calculate({
  family: "seedance-2.5", duration: 30, resolution: "720P",
  attempts: 1, clips: 1, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: false, sample: "sd26-5s"
});
assert.equal(sd25.bestRoute.modelId, "model-380066518676792496");
assert.equal(sd25.bestRoute.attemptCost, 9867000);

// 11. Markdown export sanity
const rep = report({
  family: "seedance-2.6", duration: 30, resolution: "720P",
  attempts: 3, clips: 20, official: "ref-151", tokens: NaN, videoInput: false,
  workflow: true, sample: "sd26-5s"
});
assert.match(rep.markdown, /model-392334768842175204/);
assert.match(rep.markdown, /model-392400771926196214/);
assert.match(rep.markdown, /¥180\.00/);
assert.match(rep.markdown, /studio\.imzyw\.com/);
console.log("JS_FORMULA_CHECKS_OK: 11/11 passed");
"""
    res = subprocess.run([node_bin, "-e", test_driver, pure_js], capture_output=True, text=True, check=True)
    print(res.stdout.strip())


def verify_cli_examples(node_bin: str) -> None:
    py_script = ROOT / "examples" / "ywave_api_quickstart.py"
    js_script = ROOT / "examples" / "ywave_api_quickstart.mjs"

    subprocess.run([sys.executable, "-m", "py_compile", str(py_script)], check=True)
    subprocess.run([node_bin, "--check", str(js_script)], check=True)

    cases = [
        (["--model", "seedance-2.6", "--duration", "30", "--resolution", "720P", "--attempts", "3", "--clips", "20"], "model-392334768842175204", "180.00"),
        (["--model", "seedance-2.6", "--duration", "10", "--resolution", "720P", "--attempts", "2", "--clips", "10"], "model-392400771926196214", "24.00"),
        (["--model", "muse-video-2", "--duration", "30", "--resolution", "720P", "--attempts", "1", "--clips", "10"], "model-394873088030400010", "19.00"),
        (["--model", "happywan", "--duration", "45", "--resolution", "720P", "--attempts", "1", "--clips", "10"], "model-391156574416556714", "74.75"),
        (["--model", "happywan", "--duration", "45", "--resolution", "1080P", "--attempts", "1", "--clips", "1"], "model-388373234946412546", "13.50"),
        (["--model", "pixverse-v7", "--duration", "60", "--resolution", "1080P", "--attempts", "1", "--clips", "1"], "model-1797423901545409", "20.70"),
        (["--model", "kling-4.5", "--duration", "30", "--resolution", "1080P", "--attempts", "1", "--clips", "1"], "model-390902319505469232", "18.98"),
        (["--model", "seedance-2.5", "--duration", "30", "--resolution", "720P", "--attempts", "1", "--clips", "1"], "model-380066518676792496", "9.87"),
    ]
    for args, expected_id, expected_month in cases:
        py_out = subprocess.run([sys.executable, str(py_script), *args], capture_output=True, text=True, check=True).stdout
        js_out = subprocess.run([node_bin, str(js_script), *args], capture_output=True, text=True, check=True).stdout
        for label, out in (("python", py_out), ("node", js_out)):
            assert expected_id in out, f"{label} missing {expected_id} for {args}: {out}"
            assert expected_month in out, f"{label} missing {expected_month} for {args}: {out}"

    bad_py = subprocess.run([sys.executable, str(py_script), "--model", "seedance-2.6", "--duration", "45"], capture_output=True, text=True)
    bad_js = subprocess.run([node_bin, str(js_script), "--model", "seedance-2.6", "--duration", "45"], capture_output=True, text=True)
    assert bad_py.returncode != 0 and bad_js.returncode != 0, "Expected invalid duration to fail"
    print(f"CLI_CHECKS_OK: {len(cases) * 2} positive + 2 negative checks passed")


def main() -> int:
    node_bin = find_node()
    verify_html_and_js(node_bin)
    verify_cli_examples(node_bin)
    print("VERIFY_TOOL_RESULT: 0 errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
