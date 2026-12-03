#!/usr/bin/env python3
"""Zero-dependency stdio MCP (Model Context Protocol) server for ai-caipiao / 500.dog.

Allows Claude Desktop, Cursor, Cherry Studio, Antigravity, OpenClaw and other
MCP clients to query real historical Chinese lottery draws, compute descriptive
statistics, calculate complex/追加 bet counts, and generate rotation matrices.

Descriptive statistics & combinatorics only — no number prediction, no betting.

Usage:
    python3 scripts/mcp_server.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_SCRIPTS = os.path.join(ROOT, "skills", "lottery-analysis", "scripts")
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SKILL_SCRIPTS)
sys.path.insert(0, SCRIPTS_DIR)

import fetch_draws  # noqa: E402
import analyze  # noqa: E402
import matrix_shrink_demo as math_tools  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "ai-caipiao-mcp", "version": "1.0.0"}
DRAWS_CACHE = os.path.join(ROOT, "data", "draws.json")

TOOLS = [
    {
        "name": "get_latest_draws",
        "description": "获取中国六大彩种（双色球 ssq、大乐透 dlt、福彩3D fc3d、排列三 pl3、排列五 pl5、快乐8 kl8）最新一期或多期真实历史开奖结果及和值/跨度/奇偶。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lottery": {
                    "type": "string",
                    "enum": ["all", "ssq", "dlt", "fc3d", "pl3", "pl5", "kl8"],
                    "description": "彩种 key，默认 all 返回全部六大彩种最新一期",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 30,
                    "description": "指定单一彩种时返回最近几期（默认 1）",
                },
                "refresh": {
                    "type": "boolean",
                    "description": "是否强制联网向官方数据源刷新（默认 false 读取本地最新缓存）",
                },
            },
        },
    },
    {
        "name": "analyze_lottery_history",
        "description": "对指定彩种运行完整描述性统计分析：近30期和值走势、三态比例偏离、冷热频次与2倍遗漏观察、一阶马尔可夫转移概率、冷热摆动动量（不做号码预测）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lottery": {
                    "type": "string",
                    "enum": ["ssq", "dlt", "fc3d", "pl3", "pl5", "kl8"],
                    "description": "目标彩种 key",
                },
                "window": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 150,
                    "description": "统计分析窗口期数，默认 100",
                },
            },
            "required": ["lottery"],
        },
    },
    {
        "name": "calculate_bet_count",
        "description": "计算双色球、大乐透（支持3元追加投注）、福彩3D/排列三（支持直选与和值包号）、排列五的复式或胆拖注数与票面金额。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lottery": {"type": "string", "enum": ["ssq", "dlt", "fc3d", "pl3", "pl5"]},
                "main_count": {"type": "integer", "description": "主区拖码数量（或直选总选号乘积）"},
                "dan_count": {"type": "integer", "description": "主区胆码数量，默认 0"},
                "extra_count": {"type": "integer", "description": "蓝球或大乐透后区拖码数量，默认 1"},
                "extra_dan": {"type": "integer", "description": "大乐透后区胆码数量，默认 0"},
                "additional": {"type": "boolean", "description": "大乐透是否启用 3 元/注追加投注"},
                "mode": {"type": "string", "enum": ["direct", "sum"], "description": "3D/排列三模式：direct 直选或 sum 和值包号"},
                "sum_values": {"type": "array", "items": {"type": "integer"}, "description": "sum 模式下的 0-27 和值列表"},
            },
            "required": ["lottery"],
        },
    },
    {
        "name": "generate_rotation_matrix",
        "description": "基于贪心集合覆盖算法生成双色球/大乐透旋转矩阵保底方案（中6保5、中6保4、中5保4、中5保3），计算相比全复式节省比例。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {
                    "type": "string",
                    "enum": ["ssq_6_5", "ssq_6_4", "dlt_5_4", "dlt_5_3"],
                    "description": "旋转矩阵模型",
                },
                "balls": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "候选主区号码列表（7-16 个整数）",
                },
            },
            "required": ["model", "balls"],
        },
    },
]


def load_draws(lottery=None, refresh=False):
    if not refresh and os.path.exists(DRAWS_CACHE):
        with open(DRAWS_CACHE, encoding="utf-8") as f:
            data = json.load(f)
        if not lottery or lottery == "all" or lottery in data:
            return data

    if lottery and lottery != "all":
        label = fetch_draws.LOTTERIES[lottery]["name"]
        text = fetch_draws.fetch_text(fetch_draws.LOTTERIES[lottery]["url"], label)
        return {lottery: fetch_draws.parse_draws(lottery, text)}

    out = {}
    for key in fetch_draws.LOTTERIES:
        label = fetch_draws.LOTTERIES[key]["name"]
        text = fetch_draws.fetch_text(fetch_draws.LOTTERIES[key]["url"], label)
        out[key] = fetch_draws.parse_draws(key, text)
    return out


def handle_tool_call(name, args):
    args = args or {}
    if name == "get_latest_draws":
        lottery = args.get("lottery", "all")
        limit = max(1, min(30, int(args.get("limit", 1))))
        refresh = bool(args.get("refresh", False))
        draws_map = load_draws(lottery, refresh=refresh)
        if lottery == "all":
            items = []
            for key, meta in fetch_draws.LOTTERIES.items():
                rows = draws_map.get(key, [])
                if not rows:
                    continue
                latest = rows[-1]
                items.append({
                    "lottery": key,
                    "name": meta["name"],
                    "issue": latest["issue"],
                    "date": latest["date"],
                    "numbers": latest["numbers"],
                    "facts": analyze.draw_facts(key, latest["numbers"]),
                })
            return {"draws": items, "portal": "https://www.500.dog/"}
        rows = draws_map.get(lottery, [])[-limit:]
        return {
            "lottery": lottery,
            "name": fetch_draws.LOTTERIES[lottery]["name"],
            "draws": [
                {
                    "issue": d["issue"],
                    "date": d["date"],
                    "numbers": d["numbers"],
                    "facts": analyze.draw_facts(lottery, d["numbers"]),
                }
                for d in reversed(rows)
            ],
            "portal": f"https://www.500.dog/{'3d' if lottery == 'fc3d' else lottery}",
        }

    if name == "analyze_lottery_history":
        lottery = args["lottery"]
        window = max(30, min(150, int(args.get("window", 100))))
        draws_map = load_draws(lottery, refresh=False)
        report = analyze.analyze(lottery, draws_map[lottery], window=window)
        report["interactive_url"] = "https://www.500.dog/vip"
        return report

    if name == "calculate_bet_count":
        return math_tools.calculate_bet_count(
            args["lottery"],
            main_count=int(args.get("main_count", 0)),
            dan_count=int(args.get("dan_count", 0)),
            extra_count=int(args.get("extra_count", 1)),
            extra_dan=int(args.get("extra_dan", 0)),
            additional=bool(args.get("additional", False)),
            mode=args.get("mode", "direct"),
            sum_values=args.get("sum_values"),
        )

    if name == "generate_rotation_matrix":
        return math_tools.generate_rotation_matrix(args["model"], args["balls"])

    raise ValueError(f"Unknown tool: {name}")


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def dispatch(req):
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tool_name = params.get("name")
        tool_args = params.get("arguments") or {}
        try:
            payload = handle_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})
            continue
        resp = dispatch(req)
        if resp is not None:
            send(resp)


if __name__ == "__main__":
    main()
