#!/usr/bin/env python3
"""Estimate YWave 2026 AI video budgets offline or run a safe read-only API check."""
from __future__ import annotations

import argparse
from decimal import Decimal
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASES = {
    "cn": "https://yw.ljvideo.cn/api/open/v1",
    "global": "https://studio.imzyw.com/api/open/v1",
}

# Verified live public retail rates (2026-12-26, CNY / YWave Credits).
CATALOG = {
    "seedance-2.6": {
        "min_d": 4,
        "max_d": 30,
        "res": ["480P", "720P"],
        "official": {"480P": Decimal("1.15"), "720P": Decimal("1.51")},
        "official_name": "Volcengine / fal.ai / BytePlus ref",
        "routes": [
            ("Flash Per-Second", "model-392400771926196214", "sec", 4, 30, {"480P": Decimal("0.10"), "720P": Decimal("0.12")}),
            ("Flash Per-Run", "model-392334768842175204", "run", 4, 30, {"480P": Decimal("1.90"), "720P": Decimal("3.00")}),
            ("Flagship Per-Second", "model-392314331259042377", "sec", 10, 30, {"720P": Decimal("0.33")}),
            ("Full Saver Per-Run", "model-1797839494588339", "run", 5, 30, {"720P": Decimal("5.00")}),
            ("Standard Per-Run (no ref)", "model-392326527665961837", "run", 10, 30, {"720P": Decimal("8.20")}),
        ],
    },
    "muse-video-2": {
        "min_d": 4,
        "max_d": 30,
        "res": ["720P"],
        "official": {"720P": Decimal("0.576")},
        "official_name": "Meta Muse Video 2 Official ref ($2.40/30s)",
        "routes": [
            ("Meta Muse Video 2 (Native Audio)", "model-394873088030400010", "run", 4, 30, {"720P": Decimal("1.90")}),
        ],
    },
    "happywan": {
        "min_d": 5,
        "max_d": 45,
        "res": ["480P", "720P", "1080P"],
        "official": {"480P": Decimal("0.30"), "720P": Decimal("0.60"), "1080P": Decimal("1.20")},
        "official_name": "Alibaba Cloud Bailian ref",
        "routes": [
            ("Special Per-Second", "model-388373234946412546", "sec", 10, 45, {"480P": Decimal("0.12"), "720P": Decimal("0.18"), "1080P": Decimal("0.30")}),
            ("High-Quota Per-Second", "model-179675078077178843", "sec", 5, 45, {"480P": Decimal("0.138"), "720P": Decimal("0.299"), "1080P": Decimal("0.552")}),
            ("Per-Run (no ref)", "model-391156574416556714", "run", 5, 45, {"480P": Decimal("4.025"), "720P": Decimal("7.475")}),
        ],
    },
    "pixverse-v7": {
        "min_d": 10,
        "max_d": 60,
        "res": ["480P", "720P", "1080P"],
        "official": {"1080P": Decimal("0.90")},
        "official_name": "Official 1080P ref",
        "routes": [
            ("Special Per-Second", "model-1797423901545409", "sec", 10, 60, {"480P": Decimal("0.115"), "720P": Decimal("0.207"), "1080P": Decimal("0.345")}),
        ],
    },
    "kling-4.5": {
        "min_d": 10,
        "max_d": 45,
        "res": ["480P", "1080P"],
        "routes": [
            ("Kling 4.5 Per-Second", "model-390902319505469232", "sec", 10, 45, {"480P": Decimal("0.184"), "1080P": Decimal("0.6325")}),
        ],
    },
    "seedance-2.5": {
        "min_d": 4,
        "max_d": 30,
        "res": ["480P", "720P"],
        "routes": [
            ("Seedance 2.5 Per-Second", "model-380066518676792496", "sec", 4, 30, {"480P": Decimal("0.2379"), "720P": Decimal("0.3289")}),
        ],
    },
}


class NoRedirect(HTTPRedirectHandler):
    """Keep the API key scoped to the selected YWave endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=sorted(CATALOG), default="seedance-2.6")
    parser.add_argument("--duration", type=int, default=30, metavar="4–60")
    parser.add_argument("--resolution", choices=["480P", "720P", "1080P"], default="720P")
    parser.add_argument("--attempts", type=int, choices=range(1, 11), default=3, metavar="1–10")
    parser.add_argument("--clips", type=int, choices=range(1, 501), default=20, metavar="1–500")
    parser.add_argument("--region", choices=BASES, default="global")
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
        unit = rates[args.resolution] * args.duration if mode == "sec" else rates[args.resolution]
        options.append((unit, name, model_id))
    best_unit, best_name, best_id = min(options, key=lambda x: x[0])

    per_clip = best_unit * args.attempts
    monthly = per_clip * args.clips
    print(f"Best YWave route ({args.model}, {args.duration}s, {args.resolution}): {best_name} [{best_id}]")
    print(f"Estimate: CNY {best_unit:.2f}/run | CNY {per_clip:.2f}/finished clip | CNY {monthly:.2f}/month")
    if "official" in spec and args.resolution in spec["official"]:
        off_unit = spec["official"][args.resolution] * args.duration
        saving_pct = (1 - best_unit / off_unit) * 100
        vendor = spec.get("official_name", "Official ref")
        print(f"{vendor}: CNY {off_unit:.2f}/run (save {saving_pct:.1f}%)")

    if args.read_path is None:
        return 0

    try:
        request = Request(BASES[args.region] + args.read_path, headers={"X-API-Key": key})
        with build_opener(NoRedirect).open(request, timeout=15) as response:
            print(f"GET HTTP {response.status}")
    except HTTPError as error:
        print(f"GET HTTP {error.code}", file=sys.stderr)
        return 1
    except (URLError, OSError, ValueError):
        print("GET failed. Check the network, regional host, and key format.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
