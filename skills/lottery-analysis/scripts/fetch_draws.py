#!/usr/bin/env python3
"""Fetch official lottery draws from data.17500.cn and save them as JSON.

Real data only: rows that fail validation are dropped, never invented.
The host rate-limits bursts with HTTP 429, so requests are sequential with
spacing and exponential backoff.

Usage:
    python3 fetch_draws.py [--lottery ssq|dlt|fc3d|pl3|pl5|kl8] [--out draws.json]
    # default: fetch all six lotteries, keep the latest 150 issues each.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request

LOTTERIES = {
    "fc3d": {"name": "福彩3D", "url": "http://data.17500.cn/3d_asc.txt", "count": 3},
    "pl3": {"name": "体彩排列三", "url": "http://data.17500.cn/pl3_asc.txt", "count": 3},
    "pl5": {"name": "体彩排列五", "url": "http://data.17500.cn/pl5_asc.txt", "count": 5},
    "ssq": {"name": "双色球", "url": "http://data.17500.cn/ssq_asc.txt", "count": 7},
    "dlt": {"name": "超级大乐透", "url": "http://data.17500.cn/dlt2_asc.txt", "count": 7},
    "kl8": {"name": "福彩快乐8", "url": "http://data.17500.cn/kl8_asc.txt", "count": 20},
}

RANGES = {
    "fc3d": [(0, 9)] * 3,
    "pl3": [(0, 9)] * 3,
    "pl5": [(0, 9)] * 5,
    "ssq": [(1, 33)] * 6 + [(1, 16)],
    "dlt": [(1, 35)] * 5 + [(1, 12)] * 2,
    "kl8": [(1, 80)] * 20,
}

BACKOFF = [5, 15, 30, 60, 120]
DELAY_BETWEEN_S = 8
TIMEOUT_S = 40
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
KEEP_ISSUES = 150


def fetch_text(url, label):
    last_err = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT, "Accept": "text/plain"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            last_err = RuntimeError(f"HTTP {e.code}")
            if e.code not in (429,) and e.code < 500:
                raise last_err
        except Exception as e:  # timeout, connection reset, ...
            last_err = e
        wait = BACKOFF[min(attempt, len(BACKOFF) - 1)]
        print(f"  [{label}] {last_err}, retry {attempt + 1}/5 after {wait}s",
              file=sys.stderr)
        time.sleep(wait)
    raise last_err


def parse_draws(key, text):
    count = LOTTERIES[key]["count"]
    ranges = RANGES[key]
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2 + count:
            continue
        issue, date = parts[0], parts[1]
        if not re.fullmatch(r"\d{5,7}", issue):
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            continue
        try:
            nums = [int(s) for s in parts[2:2 + count]]
        except ValueError:
            continue
        if any(n < lo or n > hi for n, (lo, hi) in zip(nums, ranges)):
            continue
        out.append({"issue": issue, "date": date, "numbers": nums})
    out.sort(key=lambda d: d["issue"])
    return out[-KEEP_ISSUES:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lottery", choices=list(LOTTERIES))
    ap.add_argument("--out", default="draws.json")
    args = ap.parse_args()

    keys = [args.lottery] if args.lottery else list(LOTTERIES)
    result = {}
    for i, key in enumerate(keys):
        if i > 0:
            time.sleep(DELAY_BETWEEN_S)
        label = LOTTERIES[key]["name"]
        print(f"[{label}] fetching {LOTTERIES[key]['url']}")
        text = fetch_text(LOTTERIES[key]["url"], label)
        draws = parse_draws(key, text)
        if not draws:
            print(f"[{label}] ERROR: no valid rows parsed", file=sys.stderr)
            sys.exit(1)
        result[key] = draws
        latest = draws[-1]
        print(f"[{label}] parsed {len(draws)}, "
              f"latest {latest['issue']} {' '.join(map(str, latest['numbers']))}")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
