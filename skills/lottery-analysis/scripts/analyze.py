#!/usr/bin/env python3
"""Compute descriptive lottery statistics from draw data.

Reads the JSON produced by fetch_draws.py (or a {"<key>": [draws]} mapping,
or a bare list of draws with --lottery) and prints a JSON report:
sum facts, 30-issue sum series, three-state ratio deviation, cold-hot and
omission, first-order Markov transition matrices, cold-hot swing momentum.

Everything here is descriptive statistics over past draws. It does not
predict or recommend future numbers.

Usage:
    python3 analyze.py draws.json --lottery ssq [--window 100] [--out report.json]
    python3 analyze.py --lottery ssq --fetch --out report.json   # fetch + analyze in one step
"""
import argparse
import json
import math
import sys
from collections import Counter

MAIN_COUNT = {"fc3d": 3, "pl3": 3, "pl5": 5, "ssq": 6, "dlt": 5, "kl8": 20}
POOL = {
    "fc3d": list(range(10)), "pl3": list(range(10)), "pl5": list(range(10)),
    "ssq": list(range(1, 34)), "dlt": list(range(1, 36)), "kl8": list(range(1, 81)),
}
DIGITS = {"fc3d", "pl3", "pl5"}


def comb(n, k):
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def draw_facts(key, numbers):
    main = numbers[:MAIN_COUNT[key]]
    s = sum(main)
    odd = sum(1 for x in main if x % 2 == 1)
    facts = {
        "sum": s,
        "span": max(main) - min(main),
        "odd": odd,
        "even": len(main) - odd,
        "tail": s % 10,
    }
    if key in DIGITS:
        facts["big"] = sum(1 for x in main if x >= 5)
        facts["small"] = len(main) - facts["big"]
        facts["prime"] = sum(1 for x in main if x in (2, 3, 5, 7))
    return facts


def three_state_ratio(key, draws, window):
    win = draws[-window:]
    n = MAIN_COUNT[key]
    if key in DIGITS:
        theory = [comb(n, k) / 2 ** n * 100 for k in range(n + 1)]
    else:
        pool_size = len(POOL[key])
        odd_pool = sum(1 for x in POOL[key] if x % 2 == 1)
        theory = [comb(odd_pool, k) * comb(pool_size - odd_pool, n - k)
                  / comb(pool_size, n) * 100 for k in range(n + 1)]
    counts = Counter(draw_facts(key, d["numbers"])["odd"] for d in win)
    states = []
    for k in range(n + 1):
        actual = counts.get(k, 0) / len(win) * 100
        states.append({
            "label": f"{k}:{n - k}",
            "theory": round(theory[k], 1),
            "actual": round(actual, 1),
            "count": counts.get(k, 0),
            "deviation": round(actual - theory[k], 1),
        })
    return {"window": len(win), "states": states}


def frequency_and_omission(key, draws, window=30):
    win = draws[-window:]
    freq = Counter()
    for d in win:
        freq.update(d["numbers"][:MAIN_COUNT[key]])
    freq_list = [{"n": x, "count": freq.get(x, 0)} for x in POOL[key]]
    last_seen = {}
    for i, d in enumerate(reversed(draws)):
        for x in d["numbers"][:MAIN_COUNT[key]]:
            last_seen.setdefault(x, i)
    omission = [{"n": x, "miss": last_seen.get(x, len(draws))}
                for x in POOL[key]]
    avg_cycle = len(POOL[key]) / MAIN_COUNT[key]
    rebound = sorted(
        (o for o in omission if o["miss"] >= math.ceil(avg_cycle * 2)),
        key=lambda o: -o["miss"])
    hot = sorted(freq_list, key=lambda o: -o["count"])[:5]
    cold = sorted(freq_list, key=lambda o: o["count"])[:5]
    return {"window": len(win), "hot": hot, "cold": cold,
            "omission": omission, "rebound_watch": rebound}


def _matrix(states, key_fn, facts):
    counts = {(a, b): 0 for a in states for b in states}
    totals = Counter()
    for i in range(len(facts) - 1):
        a, b = key_fn(facts[i]), key_fn(facts[i + 1])
        counts[(a, b)] += 1
        totals[a] += 1
    rows = []
    for s in states:
        rows.append({
            "from": s,
            "total": totals[s],
            "probs": {t: round(counts[(s, t)] / totals[s] * 100, 1)
                      if totals[s] else 0 for t in states},
        })
    return {"states": states, "rows": rows}


def markov(key, draws, window):
    win = draws[-window:]
    facts = [draw_facts(key, d["numbers"]) for d in win]
    mean_sum = sum(f["sum"] for f in facts) / len(facts)
    threshold = round(mean_sum)
    size = _matrix(["小", "大"],
                   lambda f: "大" if f["sum"] >= threshold else "小", facts)
    parity = _matrix(["偶", "奇"],
                     lambda f: "奇" if f["sum"] % 2 == 1 else "偶", facts)
    tails = [str(i) for i in range(10)]
    tail = _matrix(tails, lambda f: str(f["tail"]), facts)
    cur = facts[-1]
    cur_tail_row = next(r for r in tail["rows"] if r["from"] == str(cur["tail"]))
    ranking = sorted(
        ({"tail": t, "prob": cur_tail_row["probs"][t]} for t in tails),
        key=lambda o: -o["prob"])
    return {
        "window": len(win), "threshold": threshold,
        "size": size, "parity": parity, "tail": tail,
        "current": {
            "size": "大" if cur["sum"] >= threshold else "小",
            "parity": "奇" if cur["sum"] % 2 == 1 else "偶",
            "tail": str(cur["tail"]), "sum": cur["sum"],
        },
        "next_tail_ranking": ranking,
    }


def swing_momentum(key, draws):
    freq30 = frequency_and_omission(key, draws, 30)
    hot = [h["n"] for h in freq30["hot"]]
    cold = [c["n"] for c in freq30["cold"]]
    hot_hits = cold_hits = 0
    for d in draws[-10:]:
        for x in d["numbers"][:MAIN_COUNT[key]]:
            if x in hot:
                hot_hits += 1
            if x in cold:
                cold_hits += 1
    index = round((hot_hits - cold_hits) / 50 * 100, 1)
    return {"hot": hot, "cold": cold, "hot_hits": hot_hits,
            "cold_hits": cold_hits, "index": index, "strong_line": 70}


def analyze(key, draws, window=100):
    draws = sorted(draws, key=lambda d: d["issue"])
    latest = draws[-1]
    sums = [{"issue": d["issue"],
             "sum": draw_facts(key, d["numbers"])["sum"]}
            for d in draws[-30:]]
    return {
        "lottery": key,
        "latest": {"issue": latest["issue"], "date": latest["date"],
                   "numbers": latest["numbers"],
                   "facts": draw_facts(key, latest["numbers"])},
        "sum_series_30": sums,
        "sum_stats_30": {
            "mean": round(sum(s["sum"] for s in sums) / len(sums), 1),
            "max": max(s["sum"] for s in sums),
            "min": min(s["sum"] for s in sums),
        },
        "three_state_ratio": three_state_ratio(key, draws, window),
        "cold_hot_omission": frequency_and_omission(key, draws, 30),
        "markov": markov(key, draws, window),
        "swing_momentum": swing_momentum(key, draws),
        "disclaimer": ("本报告为历史开奖数据的描述性统计，仅供学习交流，不构成投注建议；"
                       "彩票每期开奖均为独立随机事件，请理性购彩。"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?", default=None,
                    help="draws JSON from fetch_draws.py (omit with --fetch)")
    ap.add_argument("--lottery", required=True,
                    choices=list(MAIN_COUNT))
    ap.add_argument("--window", type=int, default=100)
    ap.add_argument("--fetch", action="store_true",
                    help="fetch the latest draws first (uses fetch_draws.py)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.fetch:
        import os
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import fetch_draws
        label = fetch_draws.LOTTERIES[args.lottery]["name"]
        text = fetch_draws.fetch_text(
            fetch_draws.LOTTERIES[args.lottery]["url"], label)
        draws = fetch_draws.parse_draws(args.lottery, text)
        print(f"[{label}] fetched {len(draws)}, latest {draws[-1]['issue']}",
              file=sys.stderr)
    else:
        if not args.input:
            ap.error("input is required unless --fetch is given")
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
        draws = data[args.lottery] if isinstance(data, dict) else data
    if not draws:
        print(f"no draws for {args.lottery}", file=sys.stderr)
        sys.exit(1)
    report = analyze(args.lottery, draws, args.window)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"saved {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
