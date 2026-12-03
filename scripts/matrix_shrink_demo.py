#!/usr/bin/env python3
"""Zero-dependency lottery mathematics library & CLI demo:
1. Bet count & cost calculation (SSQ, DLT with 3-CNY additional option, FC3D/PL3, PL5)
2. Greedy set-cover rotation matrix generator (guaranteed k-hit coverage)
3. Combination shrink filter (sum, span, odd/even, consecutive, exclusions)

Descriptive combinatorics only — no number prediction, no betting entry.
For visual ball picking & 100-issue historical backtest: https://www.500.dog/tools/shrink

Usage:
    python3 scripts/matrix_shrink_demo.py matrix --model ssq_6_4 --balls 1 4 7 11 15 19 22 26 30
    python3 scripts/matrix_shrink_demo.py shrink --lottery ssq --balls 1 4 7 11 15 19 22 26 --sum-min 75 --sum-max 115 --odd 3
    python3 scripts/matrix_shrink_demo.py count --lottery dlt --main 7 --extra 3 --additional
"""
import argparse
import itertools
import json
import math

MATRIX_MODELS = {
    "ssq_6_5": {"name": "双色球 中6保5", "lottery": "ssq", "pick": 6, "guarantee": 5, "max_pool": 14},
    "ssq_6_4": {"name": "双色球 中6保4", "lottery": "ssq", "pick": 6, "guarantee": 4, "max_pool": 15},
    "dlt_5_4": {"name": "大乐透 中5保4", "lottery": "dlt", "pick": 5, "guarantee": 4, "max_pool": 15},
    "dlt_5_3": {"name": "大乐透 中5保3", "lottery": "dlt", "pick": 5, "guarantee": 3, "max_pool": 16},
}

DIGIT_SUM_COUNTS = {s: sum(1 for a in range(10) for b in range(10) for c in range(10) if a + b + c == s)
                    for s in range(28)}


def calculate_bet_count(lottery, main_count=0, dan_count=0, extra_count=0, extra_dan=0,
                        additional=False, mode="direct", sum_values=None):
    """Calculate exact combination count and ticket cost (CNY)."""
    if lottery == "ssq":
        need_red = 6 - dan_count
        if need_red < 0 or main_count < need_red or extra_count < 1:
            raise ValueError("双色球至少需选满 6 个红球（含胆码）和 1 个蓝球")
        red_combos = math.comb(main_count, need_red)
        bets = red_combos * extra_count
        unit_price = 2
    elif lottery == "dlt":
        need_front = 5 - dan_count
        need_back = 2 - extra_dan
        if need_front < 0 or need_back < 0 or main_count < need_front or extra_count < need_back:
            raise ValueError("大乐透至少需选满 5 个前区与 2 个后区号码")
        bets = math.comb(main_count, need_front) * math.comb(extra_count, need_back)
        unit_price = 3 if additional else 2
    elif lottery in ("fc3d", "pl3"):
        if mode == "sum":
            vals = [int(v) for v in (sum_values or []) if 0 <= int(v) <= 27]
            if not vals:
                raise ValueError("和值包号模式请提供 0–27 的和值列表")
            bets = sum(DIGIT_SUM_COUNTS[v] for v in set(vals))
        else:
            if main_count < 1:
                raise ValueError("直选请至少提供百/十/个位选号总数或各位长度")
            bets = main_count
        unit_price = 2
    elif lottery == "pl5":
        bets = max(1, main_count)
        unit_price = 2
    else:
        raise ValueError(f"暂不支持的彩种: {lottery}")

    return {
        "lottery": lottery,
        "bets": bets,
        "unit_price_cny": unit_price,
        "total_cost_cny": bets * unit_price,
        "online_tool": f"https://www.500.dog/tools/{lottery}/count",
    }


def generate_rotation_matrix(model_key, balls):
    """Compute a mathematically verified k-hit coverage matrix via greedy set cover."""
    if model_key not in MATRIX_MODELS:
        raise ValueError(f"未知矩阵模型 {model_key}，可选: {', '.join(MATRIX_MODELS)}")
    spec = MATRIX_MODELS[model_key]
    clean = sorted({int(x) for x in balls})
    pick, guarantee = spec["pick"], spec["guarantee"]
    max_val = 33 if spec["lottery"] == "ssq" else 35
    if any(x < 1 or x > max_val for x in clean):
        raise ValueError(f"{spec['name']} 号码范围应为 1–{max_val}")
    if len(clean) <= pick:
        raise ValueError(f"候选号码数量需大于 {pick} 个才能构建缩水矩阵")
    if len(clean) > spec["max_pool"]:
        raise ValueError(f"CLI 实时计算上限为 {spec['max_pool']} 个候选号；更多号码请使用 https://www.500.dog/tools/matrix")

    all_tickets = [tuple(c) for c in itertools.combinations(clean, pick)]
    uncovered = set(itertools.combinations(clean, guarantee))
    total_targets = len(uncovered)

    # Pre-index which g-subsets each ticket covers (fast greedy selection)
    ticket_covers = [
        (t, set(itertools.combinations(t, guarantee)))
        for t in all_tickets
    ]
    selected = []
    while uncovered:
        best_ticket, best_cov = max(ticket_covers, key=lambda item: len(item[1] & uncovered))
        hit = best_cov & uncovered
        if not hit:
            break
        selected.append(list(best_ticket))
        uncovered -= hit

    full_count = len(all_tickets)
    saved_pct = round((1 - len(selected) / full_count) * 100, 1) if full_count else 0.0
    return {
        "model": model_key,
        "name": spec["name"],
        "candidates": clean,
        "full_combo_count": full_count,
        "matrix_count": len(selected),
        "saved_percent": saved_pct,
        "covered_targets": total_targets - len(uncovered),
        "total_targets": total_targets,
        "tickets": selected,
        "online_tool": "https://www.500.dog/tools/matrix",
    }


def shrink_combinations(lottery, balls, sum_min=None, sum_max=None,
                        span_min=None, span_max=None, odd_counts=None,
                        max_consec=None, exclude=None):
    """Generate and filter lottery combinations by mathematical conditions."""
    pick = 6 if lottery == "ssq" else 5 if lottery == "dlt" else 3
    clean = sorted({int(x) for x in balls if int(x) not in set(exclude or [])})
    if len(clean) < pick:
        raise ValueError(f"排除杀号后剩余号码不足 {pick} 个")
    if len(clean) > 16:
        raise ValueError("CLI 实时缩水上限为 16 个候选号；大复式与百期历史回测请访问 https://www.500.dog/tools/shrink")

    raw = list(itertools.combinations(clean, pick))
    kept = []
    allowed_odd = set(odd_counts) if odd_counts else None
    for c in raw:
        s = sum(c)
        sp = c[-1] - c[0]
        odd = sum(1 for x in c if x % 2 == 1)
        consec = sum(1 for a, b in zip(c, c[1:]) if b - a == 1)
        if sum_min is not None and s < sum_min:
            continue
        if sum_max is not None and s > sum_max:
            continue
        if span_min is not None and sp < span_min:
            continue
        if span_max is not None and sp > span_max:
            continue
        if allowed_odd is not None and odd not in allowed_odd:
            continue
        if max_consec is not None and consec > max_consec:
            continue
        kept.append(list(c))

    return {
        "lottery": lottery,
        "raw_count": len(raw),
        "kept_count": len(kept),
        "filter_rate_percent": round((1 - len(kept) / len(raw)) * 100, 1) if raw else 0.0,
        "sample_kept": kept[:20],
        "backtest_url": "https://www.500.dog/tools/shrink",
    }


def main():
    ap = argparse.ArgumentParser(description="500.dog / ai-caipiao 组合数学开源演示工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_mat = sub.add_parser("matrix", help="旋转矩阵数学保底生成")
    p_mat.add_argument("--model", required=True, choices=list(MATRIX_MODELS))
    p_mat.add_argument("--balls", nargs="+", type=int, required=True)

    p_sh = sub.add_parser("shrink", help="复式缩水条件过滤")
    p_sh.add_argument("--lottery", required=True, choices=["ssq", "dlt"])
    p_sh.add_argument("--balls", nargs="+", type=int, required=True)
    p_sh.add_argument("--sum-min", type=int, default=None)
    p_sh.add_argument("--sum-max", type=int, default=None)
    p_sh.add_argument("--span-min", type=int, default=None)
    p_sh.add_argument("--span-max", type=int, default=None)
    p_sh.add_argument("--odd", nargs="+", type=int, default=None)
    p_sh.add_argument("--max-consec", type=int, default=None)
    p_sh.add_argument("--exclude", nargs="+", type=int, default=None)

    p_cnt = sub.add_parser("count", help="复式/胆拖注数与金额计算")
    p_cnt.add_argument("--lottery", required=True, choices=["ssq", "dlt", "fc3d", "pl3", "pl5"])
    p_cnt.add_argument("--main", type=int, default=6)
    p_cnt.add_argument("--dan", type=int, default=0)
    p_cnt.add_argument("--extra", type=int, default=1)
    p_cnt.add_argument("--extra-dan", type=int, default=0)
    p_cnt.add_argument("--additional", action="store_true")
    p_cnt.add_argument("--mode", default="direct", choices=["direct", "sum"])
    p_cnt.add_argument("--sums", nargs="+", type=int, default=None)

    args = ap.parse_args()
    if args.cmd == "matrix":
        res = generate_rotation_matrix(args.model, args.balls)
    elif args.cmd == "shrink":
        res = shrink_combinations(
            args.lottery, args.balls,
            sum_min=args.sum_min, sum_max=args.sum_max,
            span_min=args.span_min, span_max=args.span_max,
            odd_counts=args.odd, max_consec=args.max_consec, exclude=args.exclude,
        )
    else:
        res = calculate_bet_count(
            args.lottery, main_count=args.main, dan_count=args.dan,
            extra_count=args.extra, extra_dan=args.extra_dan,
            additional=args.additional, mode=args.mode, sum_values=args.sums,
        )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
