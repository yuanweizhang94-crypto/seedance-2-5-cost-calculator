#!/usr/bin/env python3
"""Estimate YWave 2026 AI video budgets offline or check live gateway health."""
from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

API_BASE = "https://studio.imzyw.com/api/open/v1"
PUBLIC_MODELS_URL = "https://studio.imzyw.com/api/public/models"
STUDIO_USD_PER_CREDIT = Decimal("89") / Decimal("480")  # Studio Volume Pack ($89 -> 480 credits)

# Verified live credit prices (2026-12-28) from https://studio.imzyw.com/api/public/models
CATALOG = {
    "seedance-2.6": {
        "min_d": 4,
        "max_d": 30,
        "res": ["480P", "720P"],
        "western_usd_per_sec": {"480P": Decimal("0.14"), "720P": Decimal("0.20")},
        "benchmark_name": "Western Seedance API avg",
        "routes": [
            ("Flash (Per-Sec)", "model-392400771926196214", "sec", 4, 30, {"480P": Decimal("0.20"), "720P": Decimal("0.24")}),
            ("Flash (Flat Rate)", "model-392334768842175204", "run", 4, 30, {"480P": Decimal("3.80"), "720P": Decimal("6.00")}),
            ("Pro (Per-Sec)", "model-392314331259042377", "sec", 10, 30, {"720P": Decimal("0.66")}),
            ("Pro Saver (Flat)", "model-1797839494588339", "run", 5, 30, {"720P": Decimal("10.00")}),
            ("Standard (Flat)", "model-392326527665961837", "run", 10, 30, {"720P": Decimal("16.40")}),
        ],
    },
    "happywan": {
        "min_d": 2,
        "max_d": 45,
        "res": ["480P", "720P", "1080P"],
        "western_usd_per_sec": {"480P": Decimal("0.08"), "720P": Decimal("0.12"), "1080P": Decimal("0.20")},
        "benchmark_name": "Overseas Cloud ref",
        "routes": [
            ("HappyWan Promo (Flat)", "model-395663641099104262", "run", 2, 45, {"480P": Decimal("2.30"), "720P": Decimal("4.60")}),
            ("HappyWan (Per-Sec)", "model-388373234946412546", "sec", 10, 45, {"480P": Decimal("0.216"), "720P": Decimal("0.324"), "1080P": Decimal("0.54")}),
            ("HappyWan High-Quota (Per-Sec)", "model-179675078077178843", "sec", 5, 45, {"480P": Decimal("0.1932"), "720P": Decimal("0.4186"), "1080P": Decimal("0.7728")}),
            ("HappyWan Flat (Image/Text)", "model-391156574416556714", "run", 5, 45, {"480P": Decimal("8.05"), "720P": Decimal("14.95")}),
        ],
    },
    "pixverse-v7": {
        "min_d": 10,
        "max_d": 60,
        "res": ["480P", "720P", "1080P"],
        "western_usd_per_sec": {"1080P": Decimal("0.142")},
        "benchmark_name": "PixVerse official 1080P ref",
        "routes": [
            ("PixVerse V7", "model-1797423901545409", "sec", 10, 60, {"480P": Decimal("0.1553"), "720P": Decimal("0.2795"), "1080P": Decimal("0.4658")}),
        ],
    },
    "kling-4.5": {
        "min_d": 4,
        "max_d": 45,
        "res": ["480P", "1080P"],
        "routes": [
            ("Kling 4.5 (Per-Sec)", "model-390902319505469232", "sec", 4, 45, {"480P": Decimal("0.232"), "1080P": Decimal("0.6815")}),
        ],
    },
    "seedance-2.5": {
        "min_d": 10,
        "max_d": 30,
        "res": ["480P", "720P", "1080P"],
        "western_usd_per_sec": {"480P": Decimal("0.14"), "720P": Decimal("0.20")},
        "benchmark_name": "Western Seedance API avg",
        "routes": [
            ("Seedance 2.5 (Per-Sec)", "model-102195989758083702", "sec", 10, 30, {"480P": Decimal("0.42"), "720P": Decimal("0.70"), "1080P": Decimal("2.16")}),
        ],
    },
}


class NoRedirect(HTTPRedirectHandler):
    """Keep the API key scoped to https://studio.imzyw.com."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=sorted(CATALOG), default="seedance-2.6")
    parser.add_argument("--duration", type=int, default=30, metavar="2–60")
    parser.add_argument("--resolution", choices=["480P", "720P", "1080P"], default="720P")
    parser.add_argument("--attempts", type=int, choices=range(1, 11), default=3, metavar="1–10")
    parser.add_argument("--clips", type=int, choices=range(1, 501), default=20, metavar="1–500")
    parser.add_argument("--check-health", action="store_true", help="Read public 12h model health (no API key needed)")
    parser.add_argument("--read-path", help="Documented GET path relative to /api/open/v1, including leading /")
    args = parser.parse_args()

    spec = CATALOG[args.model]
    if not (spec["min_d"] <= args.duration <= spec["max_d"]):
        parser.error(f"--duration for {args.model} must be in {spec['min_d']}–{spec['max_d']}")
    if args.resolution not in spec["res"]:
        parser.error(f"--resolution for {args.model} must be one of: {', '.join(spec['res'])}")

    key = ""
    if args.read_path is not None:
        if not re.fullmatch(r"/[\w~-]+(?:/[\w~-]+)*/?(?:\?[!-~]*)?", args.read_path, re.ASCII) or "#" in args.read_path:
            parser.error("Use a documented relative GET path such as /models, without a fragment")
        key = os.environ.get("YWAVE_API_KEY", "").strip()
        if not key:
            parser.error("Set YWAVE_API_KEY before using --read-path")

    options = []
    for name, model_id, mode, min_d, max_d, rates in spec["routes"]:
        if args.resolution not in rates or not (min_d <= args.duration <= max_d):
            continue
        unit_cr = rates[args.resolution] * args.duration if mode == "sec" else rates[args.resolution]
        options.append((unit_cr, name, model_id))
    best_cr, best_name, best_id = min(options, key=lambda x: x[0])

    clip_cr = best_cr * args.attempts
    monthly_cr = clip_cr * args.clips
    monthly_usd = monthly_cr * STUDIO_USD_PER_CREDIT
    unit_usd = best_cr * STUDIO_USD_PER_CREDIT
    def fmt2(val: Decimal) -> str:
        return str(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    print(f"Best YWave route ({args.model}, {args.duration}s, {args.resolution}): {best_name} [{best_id}]")
    print(f"Estimate: {fmt2(best_cr)} cr/run (~${fmt2(unit_usd)}) | {fmt2(clip_cr)} cr/clip | {fmt2(monthly_cr)} cr/month (~${fmt2(monthly_usd)} @ Studio Pack)")
    if "western_usd_per_sec" in spec and args.resolution in spec["western_usd_per_sec"]:
        bench_usd = spec["western_usd_per_sec"][args.resolution] * args.duration
        saving_pct = (1 - unit_usd / bench_usd) * 100
        print(f"{spec['benchmark_name']}: ${bench_usd:.2f}/run (save {saving_pct:.1f}%)")

    if args.check_health:
        try:
            req = Request(PUBLIC_MODELS_URL, headers={"Accept": "application/json", "User-Agent": "ywave-cost-calculator/1.0"})
            with build_opener(NoRedirect).open(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                match = next((m for m in data.get("data", []) if m.get("code") == best_id), None)
                if match:
                    h = match.get("health") or {}
                    note = (match.get("statusNote") or {}).get("en", match.get("status"))
                    print(f"Live health [{best_id}]: {note} | 12h success={h.get('successRate')}% | avg={h.get('avgDurationSec')}s")
        except (HTTPError, URLError, OSError, ValueError) as exc:
            print(f"Health check skipped: {exc}", file=sys.stderr)

    if args.read_path is None:
        return 0

    try:
        request = Request(API_BASE + args.read_path, headers={"X-API-Key": key, "User-Agent": "ywave-cost-calculator/1.0"})
        with build_opener(NoRedirect).open(request, timeout=15) as response:
            print(f"GET HTTP {response.status}")
    except HTTPError as error:
        print(f"GET HTTP {error.code}", file=sys.stderr)
        return 1
    except (URLError, OSError, ValueError):
        print("GET failed. Check the network and key format.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
