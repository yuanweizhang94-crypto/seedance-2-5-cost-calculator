#!/usr/bin/env python3
"""Estimate a retail budget offline or test a documented YWave read endpoint."""
import argparse
from decimal import Decimal
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASES = {
    "cn": "https://yw.ljvideo.cn/api/open/v1",
    "global": "https://api.lingjingcz.com/api/open/v1",
}
RATES = {"480P": Decimal("0.24"), "720P": Decimal("0.33")}


class NoRedirect(HTTPRedirectHandler):
    """Keep the API key on the selected YWave endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=int, choices=range(4, 31), default=30, metavar="4–30")
    parser.add_argument("--resolution", choices=RATES, default="720P")
    parser.add_argument("--attempts", type=int, choices=range(1, 11), default=3, metavar="1–10")
    parser.add_argument("--clips", type=int, choices=range(1, 501), default=20, metavar="1–500")
    parser.add_argument("--region", choices=BASES, default="cn")
    parser.add_argument("--read-path", help="Documented GET path relative to /api/open/v1, including leading /")
    args = parser.parse_args()

    if args.read_path is not None:
        # Restrict the path to simple segments. Query values may be percent encoded.
        if not re.fullmatch(r"/[\w~-]+(?:/[\w~-]+)*/?(?:\?[!-~]*)?", args.read_path, re.ASCII) or "#" in args.read_path:
            parser.error("Use a documented relative GET path such as /endpoint, without a fragment")
        key = os.environ.get("YWAVE_API_KEY", "").strip()
        if not key:
            parser.error("Set YWAVE_API_KEY before using --read-path")

    per_clip = RATES[args.resolution] * args.duration * args.attempts
    print(f"YWave retail per-second estimate: CNY {per_clip:.2f}/finished clip"
          f" | CNY {per_clip * args.clips:.2f}/month")

    if args.read_path is None:
        return 0

    # This smoke test prints HTTP status only. Inspect business status per API docs.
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
