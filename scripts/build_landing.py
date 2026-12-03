#!/usr/bin/env python3
"""Build the China-Red + Gold portal landing page (index.html) for ai-caipiao.

Uses only Python 3.8+ standard library and reuses fetch_draws.py / analyze.py
from skills/lottery-analysis/scripts/.

Usage:
    python3 scripts/build_landing.py --fetch --save-draws data/draws.json
    python3 scripts/build_landing.py --input data/draws.json
"""
import argparse
import csv
import html
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_SCRIPTS = os.path.join(ROOT, "skills", "lottery-analysis", "scripts")
sys.path.insert(0, SKILL_SCRIPTS)

import fetch_draws  # noqa: E402
import analyze  # noqa: E402

SITE_DOMAIN = "https://www.500.dog"
PAGES_URL = "https://ai-caipiao.github.io/ai-caipiao/"
GA_ID = "G-9B2ZXRXZ86"

LOTTERY_META = [
    {"key": "ssq", "name": "双色球", "tag": "福彩", "path": "/ssq", "tool": "/tools/ssq/count", "featured": True},
    {"key": "dlt", "name": "超级大乐透", "tag": "体彩", "path": "/dlt", "tool": "/tools/dlt/count", "featured": True},
    {"key": "fc3d", "name": "福彩3D", "tag": "福彩", "path": "/3d", "tool": "/tools/fc3d/count", "featured": True},
    {"key": "pl3", "name": "体彩排列三", "tag": "体彩", "path": "/pl3", "tool": "/tools/pl3/count", "featured": False},
    {"key": "pl5", "name": "体彩排列五", "tag": "体彩", "path": "/pl5", "tool": "/tools/pl5/count", "featured": False},
    {"key": "kl8", "name": "福彩快乐8", "tag": "福彩", "path": "/kl8", "tool": "/tools/kl8/count", "featured": False},
]


def esc(value):
    return html.escape(str(value), quote=True)


def fetch_all_draws():
    result = {}
    keys = [m["key"] for m in LOTTERY_META]
    for idx, key in enumerate(keys):
        if idx > 0:
            time.sleep(fetch_draws.DELAY_BETWEEN_S)
        label = fetch_draws.LOTTERIES[key]["name"]
        print(f"[{label}] fetching {fetch_draws.LOTTERIES[key]['url']} ...", file=sys.stderr)
        text = fetch_draws.fetch_text(fetch_draws.LOTTERIES[key]["url"], label)
        draws = fetch_draws.parse_draws(key, text)
        if not draws:
            raise RuntimeError(f"No valid draws parsed for {key}")
        result[key] = draws
        latest = draws[-1]
        print(f"[{label}] ok: {len(draws)} issues, latest {latest['issue']} ({latest['date']})", file=sys.stderr)
    return result


def fmt_ball(n, pad2=True):
    return f"{int(n):02d}" if pad2 else str(int(n))


def render_balls(key, numbers):
    if key == "ssq":
        red = "".join(f'<span class="ball red">{fmt_ball(n)}</span>' for n in numbers[:6])
        blue = f'<span class="ball blue">{fmt_ball(numbers[6])}</span>'
        return red + blue
    if key == "dlt":
        front = "".join(f'<span class="ball red">{fmt_ball(n)}</span>' for n in numbers[:5])
        back = "".join(f'<span class="ball blue">{fmt_ball(n)}</span>' for n in numbers[5:])
        return front + back
    if key == "kl8":
        return "".join(f'<span class="ball small">{fmt_ball(n)}</span>' for n in numbers)
    return "".join(f'<span class="ball digit">{fmt_ball(n, pad2=False)}</span>' for n in numbers)


def nice_bounds(values):
    lo, hi = min(values), max(values)
    span = max(4, hi - lo)
    pad = max(2, round(span * 0.14))
    return max(0, lo - pad), hi + pad


def render_main_chart(meta, report):
    key = meta["key"]
    series = report["sum_series_30"]
    stats = report["sum_stats_30"]
    w, h = 880, 210
    left, right, top, bottom = 44, 860, 22, 178
    vals = [s["sum"] for s in series]
    lo, hi = nice_bounds(vals)
    n = len(series)

    def x_at(i):
        return left + (i * (right - left) / max(1, n - 1))

    def y_at(v):
        return bottom - (v - lo) * (bottom - top) / max(1, hi - lo)

    grid_lines = []
    for frac in (0.0, 0.33, 0.67, 1.0):
        val = round(lo + (hi - lo) * frac)
        yy = y_at(val)
        grid_lines.append(
            f'<line class="grid" x1="{left}" x2="{right}" y1="{yy:.1f}" y2="{yy:.1f}"/>'
            f'<text class="ylab" x="{left - 8}" y="{yy + 4:.1f}" text-anchor="end">{val}</text>'
        )

    pts = [f"{x_at(i):.1f},{y_at(s['sum']):.1f}" for i, s in enumerate(series)]
    area = f"M {pts[0]} L {' L '.join(pts)} L {x_at(n - 1):.1f},{bottom} L {x_at(0):.1f},{bottom} Z"
    mean_y = y_at(stats["mean"])

    min_idx = min(range(n), key=lambda i: vals[i])
    max_idx = max(range(n), key=lambda i: vals[i])
    last_idx = n - 1

    x_ticks = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
    xlabs = []
    for idx in x_ticks:
        anchor = "start" if idx == 0 else "end" if idx == n - 1 else "middle"
        xlabs.append(
            f'<text class="xlab" x="{x_at(idx):.1f}" y="{h - 8}" text-anchor="{anchor}">{esc(series[idx]["issue"])}</text>'
        )

    grad_id = f"fill-{key}"
    svg = (
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(meta["name"])}近{n}期和值走势图">'
        f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#d91c2b" stop-opacity="0.20"/>'
        f'<stop offset="100%" stop-color="#d91c2b" stop-opacity="0.01"/>'
        f'</linearGradient></defs>'
        + "".join(grid_lines)
        + f'<path d="{area}" fill="url(#{grad_id})"/>'
        + f'<line class="meanline" x1="{left}" x2="{right}" y1="{mean_y:.1f}" y2="{mean_y:.1f}"/>'
        + f'<text class="meanlab" x="{right - 4}" y="{max(top + 10, mean_y - 6):.1f}" text-anchor="end">均值 {stats["mean"]}</text>'
        + f'<polyline class="line" points="{" ".join(pts)}"/>'
        + f'<circle class="pt-min" cx="{x_at(min_idx):.1f}" cy="{y_at(vals[min_idx]):.1f}" r="4.5"/>'
        + f'<circle class="pt-max" cx="{x_at(max_idx):.1f}" cy="{y_at(vals[max_idx]):.1f}" r="4.5"/>'
        + f'<circle class="pt-now" cx="{x_at(last_idx):.1f}" cy="{y_at(vals[last_idx]):.1f}" r="5.2"/>'
        + "".join(xlabs)
        + "</svg>"
    )

    latest = report["latest"]
    return f"""<article class="chart-card">
  <div class="chart-head">
    <div><h3>{esc(meta["name"])}和值走势</h3><span class="chart-sub">近 {n} 期真实开奖样本</span></div>
    <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/charts/{key}/basic" target="_blank" rel="noopener">完整走势图 ↗</a>
  </div>
  {svg}
  <p class="chart-stats">最新第 {esc(latest["issue"])} 期和值 <strong>{latest["facts"]["sum"]}</strong> · 均值 {stats["mean"]} · 最高 {stats["max"]} · 最低 {stats["min"]}</p>
</article>"""


def render_spark_card(meta, report):
    key = meta["key"]
    series = report["sum_series_30"]
    stats = report["sum_stats_30"]
    w, h = 280, 92
    left, right, top, bottom = 10, 270, 12, 80
    vals = [s["sum"] for s in series]
    lo, hi = nice_bounds(vals)
    n = len(series)

    def x_at(i):
        return left + (i * (right - left) / max(1, n - 1))

    def y_at(v):
        return bottom - (v - lo) * (bottom - top) / max(1, hi - lo)

    pts = [f"{x_at(i):.1f},{y_at(s['sum']):.1f}" for i, s in enumerate(series)]
    mean_y = y_at(stats["mean"])
    last_idx = n - 1
    svg = (
        f'<svg class="spark" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(meta["name"])}近{n}期和值缩略图">'
        f'<line x1="{left}" x2="{right}" y1="{mean_y:.1f}" y2="{mean_y:.1f}" stroke="#d97706" stroke-width="1.2" stroke-dasharray="4 4" opacity="0.75"/>'
        f'<polyline class="line" points="{" ".join(pts)}"/>'
        f'<circle class="pt-now" cx="{x_at(last_idx):.1f}" cy="{y_at(vals[last_idx]):.1f}" r="4"/>'
        f'</svg>'
    )
    latest = report["latest"]
    return f"""<article class="spark-card">
  <div class="spark-head">
    <h3><a href="{SITE_DOMAIN}{meta["path"]}" target="_blank" rel="noopener">{esc(meta["name"])}</a></h3>
    <span class="spark-sum">最新和值 <strong>{latest["facts"]["sum"]}</strong></span>
  </div>
  {svg}
  <p class="spark-stats">近 {n} 期 · 均值 {stats["mean"]} · 最高 {stats["max"]} · 最低 {stats["min"]}</p>
</article>"""


def render_draw_card(meta, report):
    key = meta["key"]
    latest = report["latest"]
    facts = latest["facts"]
    tag_cls = "tag-welfare" if meta["tag"] == "福彩" else "tag-sports"
    extra_tool = f'<a href="{SITE_DOMAIN}{meta["tool"]}" target="_blank" rel="noopener">计算工具</a>' if key != "kl8" else f'<a href="{SITE_DOMAIN}/charts/kl8/basic" target="_blank" rel="noopener">基本走势</a>'
    return f"""<article class="draw-card">
  <div class="draw-head">
    <div class="draw-title"><span class="tag {tag_cls}">{esc(meta["tag"])}</span><h3>{esc(meta["name"])}</h3></div>
    <span class="issue">第 {esc(latest["issue"])} 期 · {esc(latest["date"])}</span>
  </div>
  <div class="balls">{render_balls(key, latest["numbers"])}</div>
  <div class="draw-foot">
    <span class="draw-metrics">和值 <strong>{facts["sum"]}</strong> · 跨度 {facts["span"]} · 奇偶 {facts["odd"]}:{facts["even"]}</span>
    <span class="draw-links"><a href="{SITE_DOMAIN}{meta["path"]}" target="_blank" rel="noopener">走势分析 ↗</a>{extra_tool}</span>
  </div>
</article>"""


def build_html(draws_by_key, build_date):
    reports = {
        meta["key"]: analyze.analyze(meta["key"], draws_by_key[meta["key"]], window=100)
        for meta in LOTTERY_META
    }
    draw_cards = "\n".join(render_draw_card(m, reports[m["key"]]) for m in LOTTERY_META)
    main_charts = "\n".join(render_main_chart(m, reports[m["key"]]) for m in LOTTERY_META if m["featured"])
    spark_cards = "\n".join(render_spark_card(m, reports[m["key"]]) for m in LOTTERY_META if not m["featured"])

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#d91c2b">
<title>AI 彩票数据分析与工具｜500.dog 门户与六大彩种走势</title>
<meta name="description" content="同步官方六大彩种最新开奖与近30期和值走势，直连 500.dog 智能缩水过滤、旋转矩阵、大乐透/排列三五/竞彩过关计算、多模型 AI 助手与开源分析 Skill。历史统计仅供参考，不做号码推荐，不售彩票。">
<link rel="canonical" href="{PAGES_URL}">
<meta property="og:type" content="website">
<meta property="og:title" content="AI 彩票数据分析与工具｜500.dog 门户与六大彩种走势">
<meta property="og:description" content="六大彩种每日开奖同步、近30期和值走势、智能缩水与旋转矩阵工具、多模型 AI 助手及开源 Agent Skill。">
<meta property="og:url" content="{PAGES_URL}">
<meta property="og:locale" content="zh_CN">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>
<style>
:root {{
  --red:#d91c2b;--red-dark:#a8101c;--red-deep:#7f0a14;--red-soft:#fff1f2;
  --blue:#1d4ed8;--blue-dark:#1e3a8a;--blue-soft:#eff6ff;
  --gold:#d97706;--gold-bright:#f59e0b;--gold-light:#fde68a;--gold-soft:#fffbeb;
  --ink:#1a1112;--ink-2:#3b2b2d;--muted:#6e5c5e;
  --line:#eddcdc;--line-2:#faf2f2;--bg:#fbf7f7;--card:#ffffff;
  --shadow:0 1px 3px rgba(127,10,20,.06),0 1px 2px rgba(127,10,20,.04);
  --shadow-lg:0 14px 36px rgba(168,16,28,.22);
}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{scroll-behavior:smooth;-webkit-text-size-adjust:100%}}
body{{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;color:var(--ink);background:var(--bg);line-height:1.6;font-size:15px}}
a{{color:var(--red);text-decoration:none}}
a:hover{{text-decoration:underline}}
.wrap{{max-width:1160px;margin:0 auto;padding:0 clamp(14px,3vw,24px)}}

/* Top China-Red Header */
.site-header{{background:linear-gradient(90deg,#b91c1c 0%,#e11d2e 50%,#c81020 100%);border-bottom:2px solid #991b1b;position:sticky;top:0;z-index:50;box-shadow:0 4px 16px rgba(185,28,28,.22)}}
.header-top{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 18px;padding-block:11px}}
.brand{{display:inline-flex;align-items:baseline;gap:8px;font-size:24px;font-weight:850;color:#fff;letter-spacing:-.04em;white-space:nowrap}}
.brand:hover{{text-decoration:none}}
.brand span{{color:var(--gold-light)}}
.brand small{{font-size:11.5px;font-weight:600;color:#fff5f5;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.26);padding:2px 9px;border-radius:999px;letter-spacing:0}}
.main-nav{{display:flex;flex-wrap:wrap;align-items:center;gap:4px;font-size:14px;font-weight:600}}
.main-nav a{{color:rgba(255,255,255,.94);padding:6px 11px;border-radius:8px;transition:background .15s}}
.main-nav a:hover{{background:rgba(255,255,255,.18);color:#fff;text-decoration:none}}
.main-nav .nav-vip{{background:linear-gradient(135deg,#fef08a 0%,#f59e0b 100%);color:#450a0a;padding:6px 14px;border-radius:999px;font-weight:800;box-shadow:0 3px 10px rgba(69,10,10,.25)}}
.main-nav .nav-vip:hover{{background:linear-gradient(135deg,#fef9c3 0%,#fbbf24 100%);color:#450a0a}}
.main-nav .nav-main-cta{{border:1px solid rgba(255,255,255,.72);background:rgba(255,255,255,.14);color:#fff;padding:6px 13px;border-radius:999px}}
.main-nav .nav-main-cta:hover{{background:#fff;color:var(--red-dark)}}

.lottery-nav{{background:#fffafa;border-top:1px solid rgba(255,255,255,.16);border-bottom:1px solid var(--line);padding-block:7px}}
.lottery-nav nav{{display:flex;align-items:center;gap:6px;overflow-x:auto;scrollbar-width:none}}
.lottery-nav nav::-webkit-scrollbar{{display:none}}
.lottery-nav a{{display:inline-flex;align-items:center;white-space:nowrap;font-size:12.5px;font-weight:600;color:var(--ink-2);padding:4px 10px;border-radius:999px;background:#fff;border:1px solid var(--line)}}
.lottery-nav a:hover{{border-color:var(--red);color:var(--red);text-decoration:none}}
.lottery-nav .nav-sep{{width:1px;height:15px;background:var(--line);flex:none;margin-inline:4px}}
.lottery-nav .nav-hot{{border-color:#fecdd3;background:var(--red-soft);color:var(--red-dark)}}
.lottery-nav .nav-sport{{border-color:#bfdbfe;background:var(--blue-soft);color:var(--blue-dark)}}

/* Main Layout */
main.wrap{{padding-block:22px 52px}}
section{{margin-bottom:36px}}
.sec-head{{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:14px}}
h2{{font-size:clamp(20px,2.5vw,24px);color:var(--ink);letter-spacing:-.02em}}
.sec-sub{{color:var(--muted);font-size:13.5px}}

/* Buttons */
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:6px;background:var(--red);color:#fff;border:1px solid var(--red);border-radius:10px;padding:10px 18px;font-size:14.5px;font-weight:700;cursor:pointer;line-height:1.35;transition:all .15s;white-space:nowrap}}
.btn:hover{{background:var(--red-dark);border-color:var(--red-dark);text-decoration:none;transform:translateY(-1px)}}
.btn.gold{{background:linear-gradient(135deg,#fde68a 0%,#f59e0b 52%,#d97706 100%);border-color:#f59e0b;color:#450a0a;box-shadow:0 6px 18px rgba(217,119,6,.32)}}
.btn.gold:hover{{filter:brightness(1.05);color:#450a0a}}
.btn.hero-ghost{{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.55);color:#fff}}
.btn.hero-ghost:hover{{background:rgba(255,255,255,.24);color:#fff}}
.btn.ghost{{background:#fff;color:var(--ink-2);border-color:#d8c8c8}}
.btn.ghost:hover{{background:var(--line-2);border-color:var(--red);color:var(--red)}}
.btn-sm{{padding:5px 11px;font-size:12.5px;border-radius:8px;font-weight:650}}

/* Portal Hero */
.portal-hero{{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,.9fr);gap:24px;align-items:center;background:radial-gradient(circle at 88% 12%,rgba(251,191,36,.28),transparent 46%),linear-gradient(135deg,#e11d2e 0%,#b91c1c 56%,#7f0a14 100%);color:#fff;border:1px solid rgba(253,230,138,.28);border-radius:22px;padding:clamp(22px,4vw,38px);margin-bottom:32px;box-shadow:var(--shadow-lg);position:relative;overflow:hidden}}
.hero-kicker{{display:inline-flex;align-items:center;gap:6px;width:fit-content;padding:4px 12px;border-radius:999px;background:rgba(255,255,255,.16);border:1px solid rgba(253,230,138,.42);color:#fef3c7;font-size:12.5px;font-weight:700;margin-bottom:12px}}
.portal-hero h1{{font-size:clamp(26px,4vw,38px);line-height:1.18;margin-bottom:12px;letter-spacing:-.025em;color:#fff}}
.hero-sub{{color:rgba(255,245,245,.92);font-size:15px;max-width:590px;margin-bottom:20px}}
.hero-btns{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px}}
.hero-meta{{font-size:12.5px;color:rgba(254,240,138,.92)}}

/* QR Card inside Hero */
.qr-panel{{background:#fff;color:var(--ink);border-radius:18px;padding:20px 18px;text-align:center;box-shadow:0 12px 30px rgba(69,10,10,.28);border:2px solid rgba(253,230,138,.75)}}
.qr-badge{{display:inline-block;padding:2px 10px;border-radius:999px;background:var(--red-soft);color:var(--red-dark);font-size:11.5px;font-weight:750;margin-bottom:10px}}
.qr-panel img{{width:min(188px,58vw);height:auto;display:block;margin:0 auto 12px;border-radius:12px;border:1px solid var(--line);padding:6px;background:#fff}}
.qr-panel strong{{display:block;font-size:15.5px;color:var(--ink)}}
.qr-panel span{{display:block;font-size:12.5px;color:var(--muted);margin-top:4px}}

/* Tags & Draw Cards */
.tag{{display:inline-flex;align-items:center;padding:2px 8px;border-radius:6px;font-size:11.5px;font-weight:700;white-space:nowrap}}
.tag-welfare{{background:var(--red-soft);color:var(--red-dark)}}
.tag-sports{{background:var(--blue-soft);color:var(--blue-dark)}}
.tag-vip{{background:linear-gradient(135deg,#f59e0b,#d97706);color:#fff}}
.tag-ai{{background:#fef3c7;color:#92400e;border:1px solid #fcd34d}}

.draw-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}
.draw-card{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px;box-shadow:var(--shadow);transition:border-color .15s,box-shadow .15s}}
.draw-card:hover{{border-color:#fca5a5;box-shadow:0 6px 20px rgba(217,28,43,.09)}}
.draw-head{{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}}
.draw-title{{display:flex;align-items:center;gap:8px}}
.draw-title h3{{font-size:16.5px;margin:0}}
.issue{{font-size:12.5px;color:var(--muted)}}
.balls{{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}}
.ball{{display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;font-size:14px;font-weight:800;color:#fff;box-shadow:inset 0 -2px 4px rgba(0,0,0,.22),0 2px 4px rgba(127,10,20,.16)}}
.ball.red{{background:radial-gradient(circle at 32% 28%,#ff7882,#d91c2b 62%,#8f0d18)}}
.ball.blue{{background:radial-gradient(circle at 32% 28%,#7ab4ff,#1d4ed8 62%,#1e3a8a)}}
.ball.digit{{background:radial-gradient(circle at 32% 28%,#fbbf24,#d97706 62%,#92400e)}}
.ball.small{{width:28px;height:28px;font-size:12px;background:radial-gradient(circle at 32% 28%,#fb7185,#e11d48 62%,#9f1239)}}
.draw-foot{{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding-top:10px;border-top:1px dashed var(--line);font-size:13px}}
.draw-metrics{{color:var(--muted)}}
.draw-metrics strong{{color:var(--ink)}}
.draw-links{{display:flex;gap:12px;font-weight:650}}

/* Tool & AI Grids */
.tool-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.tool-card{{display:flex;flex-direction:column;justify-content:space-between;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:var(--shadow);transition:transform .15s,border-color .15s,box-shadow .15s}}
.tool-card:hover{{transform:translateY(-2px);border-color:var(--red);box-shadow:0 8px 22px rgba(217,28,43,.11)}}
.tool-top{{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px}}
.tool-ico{{font-size:22px}}
.tool-card h3{{font-size:16px;margin-bottom:6px;color:var(--ink)}}
.tool-card p{{font-size:13.5px;color:var(--muted);margin-bottom:14px}}
.tool-actions{{display:flex;flex-wrap:wrap;gap:8px}}

.ai-panel{{background:linear-gradient(135deg,#fff5f5 0%,#fffbeb 100%);border:1px solid #f5d0a9;border-radius:20px;padding:clamp(18px,3vw,28px)}}
.ai-grid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:14px}}
.ai-item{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:15px}}
.ai-item h3{{font-size:15px;margin:6px 0}}
.ai-item p{{font-size:13px;color:var(--muted)}}

/* Trend SVG Charts (China-Red + Gold on White Card) */
.chart-card{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:14px;box-shadow:var(--shadow)}}
.chart-head{{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}}
.chart-head h3{{font-size:16.5px;margin:0}}
.chart-sub{{font-size:12.5px;color:var(--muted)}}
.chart{{width:100%;height:auto;display:block;margin-top:8px}}
.chart .grid{{stroke:var(--line);stroke-width:1}}
.chart .ylab,.chart .xlab{{fill:var(--muted);font-size:11px}}
.chart .meanline{{stroke:var(--gold);stroke-width:1.5;stroke-dasharray:6 5;opacity:.9}}
.chart .meanlab{{fill:#b45309;font-size:12px;font-weight:700}}
.chart .line{{fill:none;stroke:var(--red);stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}}
.chart .pt-min{{fill:#2563eb;stroke:#fff;stroke-width:1.5}}
.chart .pt-max{{fill:#d97706;stroke:#fff;stroke-width:1.5}}
.chart .pt-now{{fill:#fff;stroke:var(--red);stroke-width:2.5}}
.chart-stats{{font-size:13px;color:var(--muted);margin-top:8px}}
.chart-stats strong{{color:var(--red-dark)}}

.spark-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.spark-card{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:15px;box-shadow:var(--shadow)}}
.spark-head{{display:flex;justify-content:space-between;align-items:baseline;gap:6px}}
.spark-head h3{{font-size:15px}}
.spark-head a{{color:var(--ink)}}
.spark-sum{{font-size:12.5px;color:var(--muted)}}
.spark-sum strong{{color:var(--red-dark);font-size:14.5px}}
.spark{{width:100%;height:auto;display:block;margin-top:6px}}
.spark .line{{fill:none;stroke:var(--red);stroke-width:2.2;stroke-linejoin:round;stroke-linecap:round}}
.spark .pt-now{{fill:#fff;stroke:var(--red);stroke-width:2}}
.spark-stats{{font-size:12px;color:var(--muted);margin-top:4px}}

/* Methods & Skill */
.feat-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}
.feat{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:var(--shadow)}}
.feat h3{{font-size:16px;margin:4px 0 6px}}
.feat p{{font-size:13.5px;color:var(--muted)}}
.skill-box{{margin-top:14px;background:#1a1112;color:#fef2f2;border-radius:16px;padding:18px 20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px}}
.skill-box code{{display:inline-block;background:rgba(255,255,255,.1);border:1px solid rgba(253,230,138,.28);color:#fde68a;padding:6px 12px;border-radius:8px;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:13px;margin-top:6px}}

/* VIP Gold Banner */
.vip-banner{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:18px;background:linear-gradient(135deg,#7f0a14 0%,#450a0a 100%);color:#fff;border:1px solid rgba(253,230,138,.45);border-radius:20px;padding:26px clamp(18px,3vw,32px);box-shadow:var(--shadow-lg)}}
.vip-banner h2{{color:#fde68a;margin-bottom:6px}}
.vip-banner p{{color:rgba(255,245,245,.9);font-size:14.5px;max-width:680px}}

/* Footer */
.site-footer{{background:#fff;border-top:1px solid var(--line);padding:26px 0 38px;color:var(--muted);font-size:13px;text-align:center}}
.foot-nav{{display:flex;flex-wrap:wrap;justify-content:center;gap:8px 18px;margin-bottom:12px}}
.foot-nav a{{color:var(--ink-2);font-weight:600}}
.disclaimer{{margin-top:8px;font-size:12px;color:#8b7577}}

@media (max-width:960px){{
  .tool-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .ai-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
}}
@media (max-width:760px){{
  .portal-hero{{grid-template-columns:1fr}}
  .draw-grid,.spark-grid,.feat-grid,.tool-grid,.ai-grid{{grid-template-columns:1fr}}
  .main-nav{{font-size:13px}}
  .btn{{padding:9px 14px;font-size:14px}}
}}
</style>
</head>
<body>
<header class="site-header">
  <div class="wrap header-top">
    <a class="brand" href="{SITE_DOMAIN}/" target="_blank" rel="noopener">500<span>.dog</span><small>AI 数据分析与开源入口</small></a>
    <nav class="main-nav" aria-label="主导航">
      <a href="#latest">最新开奖</a>
      <a href="#tools">实用工具</a>
      <a href="#ai-hub">AI 助手</a>
      <a href="#trend">和值走势</a>
      <a href="#qrcode">微信小程序</a>
      <a class="nav-vip" href="{SITE_DOMAIN}/vip" target="_blank" rel="noopener">VIP 尊享</a>
      <a class="nav-main-cta" href="{SITE_DOMAIN}/" target="_blank" rel="noopener">进入主站 ↗</a>
    </nav>
  </div>
  <div class="lottery-nav">
    <div class="wrap">
      <nav aria-label="彩种与工具快捷通道">
        <a href="{SITE_DOMAIN}/ssq" target="_blank" rel="noopener">双色球</a>
        <a href="{SITE_DOMAIN}/dlt" target="_blank" rel="noopener">超级大乐透</a>
        <a href="{SITE_DOMAIN}/3d" target="_blank" rel="noopener">福彩3D</a>
        <a href="{SITE_DOMAIN}/pl3" target="_blank" rel="noopener">排列三</a>
        <a href="{SITE_DOMAIN}/pl5" target="_blank" rel="noopener">排列五</a>
        <a href="{SITE_DOMAIN}/kl8" target="_blank" rel="noopener">快乐8</a>
        <span class="nav-sep" aria-hidden="true"></span>
        <a class="nav-hot" href="{SITE_DOMAIN}/tools/shrink" target="_blank" rel="noopener">智能缩水</a>
        <a class="nav-hot" href="{SITE_DOMAIN}/tools/matrix" target="_blank" rel="noopener">旋转矩阵</a>
        <a class="nav-sport" href="{SITE_DOMAIN}/tools/sports" target="_blank" rel="noopener">竞彩计算</a>
        <a class="nav-sport" href="{SITE_DOMAIN}/tools/zucai" target="_blank" rel="noopener">胜负彩14场</a>
        <a href="{SITE_DOMAIN}/ai" target="_blank" rel="noopener">🤖 AI 助手</a>
      </nav>
    </div>
  </div>
</header>

<main class="wrap">
  <section class="portal-hero">
    <div class="hero-copy">
      <span class="hero-kicker">🔥 中国红门户新版同步 · 数据更新于 {esc(build_date)}</span>
      <h1>AI 彩票数据分析与全套工具</h1>
      <p class="hero-sub">实时同步六大彩种开奖与近 30 期和值走势，直达新版 500.dog 智能缩水过滤、旋转矩阵、大乐透/排列三五/竞彩过关计算与多模型 AI 智能助手。</p>
      <div class="hero-btns">
        <a class="btn gold" href="{SITE_DOMAIN}/" target="_blank" rel="noopener" data-track="hero_home">进入 500.dog 完整版 ↗</a>
        <a class="btn hero-ghost" href="{SITE_DOMAIN}/ai" target="_blank" rel="noopener" data-track="hero_ai">🤖 体验 AI 助手</a>
        <a class="btn hero-ghost" href="{SITE_DOMAIN}/tools/shrink" target="_blank" rel="noopener" data-track="hero_shrink">✂️ 智能缩水工具</a>
      </div>
      <p class="hero-meta">数据同步官方开奖公告 · 本项目开源 MIT 协议 · 只做历史统计与数学工具，不做号码推荐</p>
    </div>
    <aside id="qrcode" class="qr-panel">
      <span class="qr-badge">微信小程序端</span>
      <img src="assets/mp-qrcode.png" alt="AI 走势预测微信小程序二维码" width="188" height="188">
      <strong>微信扫码打开「AI 走势预测」小程序</strong>
      <span>移动端随时查开奖 · 与 500.dog 数据同源</span>
    </aside>
  </section>

  <section id="latest">
    <div class="sec-head">
      <h2>🎯 六大彩种最新开奖</h2>
      <span class="sec-sub">每日自动抓取官方开奖同步更新 · <a href="{SITE_DOMAIN}/archive" target="_blank" rel="noopener">查近 100 期历史 ↗</a></span>
    </div>
    <div class="draw-grid">
      {draw_cards}
    </div>
  </section>

  <section id="tools">
    <div class="sec-head">
      <h2>🛠️ 500.dog 新版实用工具矩阵</h2>
      <span class="sec-sub">覆盖福彩 &amp; 体彩数学计算、缩水过滤、旋转矩阵与竞技彩 · <a href="{SITE_DOMAIN}/tools" target="_blank" rel="noopener">查看全部工具 ↗</a></span>
    </div>
    <div class="tool-grid">
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">✂️</span><span class="tag tag-vip">VIP 支持百期回测</span></div>
          <h3>智能缩水过滤工具</h3>
          <p>支持双色球、大乐透、福彩3D、排列三可视化球盘选号，按和值、跨度、奇偶、大小、AC值、连号、三区比及杀号精确缩水。</p>
        </div>
        <div class="tool-actions"><a class="btn btn-sm" href="{SITE_DOMAIN}/tools/shrink" target="_blank" rel="noopener" data-track="tool_shrink">立即使用 ↗</a></div>
      </article>
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">🧮</span><span class="tag tag-welfare">数学覆盖保底</span></div>
          <h3>旋转矩阵覆盖工具</h3>
          <p>提供双色球与大乐透“中6保5、中6保4、中5保4”等经典组合数学覆盖矩阵，显著降低大复式投入成本。</p>
        </div>
        <div class="tool-actions"><a class="btn btn-sm" href="{SITE_DOMAIN}/tools/matrix" target="_blank" rel="noopener" data-track="tool_matrix">打开矩阵 ↗</a></div>
      </article>
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">🔴</span><span class="tag tag-welfare">福彩工具集</span></div>
          <h3>双色球 &amp; 福彩3D 计算器</h3>
          <p>复式胆拖注数计算、单复式开奖奖金核对、直选/组三/组六/和值包号计算及 3D 形态走势分析。</p>
        </div>
        <div class="tool-actions">
          <a class="btn btn-sm" href="{SITE_DOMAIN}/tools/ssq/count" target="_blank" rel="noopener">双色球算注 ↗</a>
          <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/tools/fc3d/count" target="_blank" rel="noopener">福彩3D ↗</a>
        </div>
      </article>
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">🔵</span><span class="tag tag-sports">体彩工具集</span></div>
          <h3>大乐透（含追加）&amp; 排列三/五</h3>
          <p>支持超级大乐透前后区复式胆拖与 3 元追加投注注数/九等奖推演，以及排列三和值包号与排列五直选计算。</p>
        </div>
        <div class="tool-actions">
          <a class="btn btn-sm" href="{SITE_DOMAIN}/tools/dlt/count" target="_blank" rel="noopener">大乐透算注 ↗</a>
          <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/tools/pl3/count" target="_blank" rel="noopener">排列三 ↗</a>
          <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/tools/pl5/count" target="_blank" rel="noopener">排列五 ↗</a>
        </div>
      </article>
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">⚽</span><span class="tag tag-sports">竞技彩工具</span></div>
          <h3>竞彩过关 &amp; 胜负彩 14 场/任九</h3>
          <p>1–8 场混合过关（单关/2串1/3串4/4串11 至 8串1）高低奖金试算、百家欧赔返还率及足彩 3/1/0 条件缩水。</p>
        </div>
        <div class="tool-actions">
          <a class="btn btn-sm" href="{SITE_DOMAIN}/tools/sports" target="_blank" rel="noopener">竞彩计算 ↗</a>
          <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/tools/zucai" target="_blank" rel="noopener">足彩过滤 ↗</a>
        </div>
      </article>
      <article class="tool-card">
        <div>
          <div class="tool-top"><span class="tool-ico">📊</span><span class="tag tag-welfare">历史复盘</span></div>
          <h3>杀号复盘看板 &amp; 数据百科</h3>
          <p>横向对比历史杀号清单真实准确率，并提供冷热、遗漏、三态比例、马尔可夫转移与缩水口径百科指南。</p>
        </div>
        <div class="tool-actions">
          <a class="btn btn-sm" href="{SITE_DOMAIN}/tools/exclusion-board" target="_blank" rel="noopener">杀号复盘 ↗</a>
          <a class="btn btn-sm ghost" href="{SITE_DOMAIN}/articles" target="_blank" rel="noopener">数据百科 ↗</a>
        </div>
      </article>
    </div>
  </section>

  <section id="ai-hub" class="ai-panel">
    <div class="sec-head">
      <div>
        <span class="tag tag-ai">500.dog 新版 AI 能力</span>
        <h2 style="margin-top:6px">🤖 多模型 AI 智能数据分析助手</h2>
      </div>
      <a class="btn" href="{SITE_DOMAIN}/ai" target="_blank" rel="noopener" data-track="ai_hub">打开全屏 AI 助手 ↗</a>
    </div>
    <p class="sec-sub">接入多种主流大模型，严格遵循“只做统计解释与工具辅助、不做号码推荐”原则：</p>
    <div class="ai-grid">
      <article class="ai-item">
        <h3>💬 一句话配缩水条件</h3>
        <p>输入“大乐透和值90到120、奇偶3:2”，自动生成并填入缩水过滤条件。</p>
      </article>
      <article class="ai-item">
        <h3>📰 每期 AI 数据简报</h3>
        <p>开奖后自动基于真实和值、三态偏离与摆动动量生成结构化解读简报。</p>
      </article>
      <article class="ai-item">
        <h3>🩺 号码方案健康体检</h3>
        <p>提交已选号码组合，AI 从分布均衡度、AC 值、和值区间给出统计分析。</p>
      </article>
      <article class="ai-item">
        <h3>💡 规则与工具向导</h3>
        <p>随时解答大乐透追加奖金、旋转矩阵原理、竞彩串关与走势看图问题。</p>
      </article>
    </div>
  </section>

  <section id="trend">
    <div class="sec-head">
      <h2>📈 近 30 期和值走势</h2>
      <span class="sec-sub">红色折线为逐期和值，金色虚线为 30 期样本均值 · <a href="{SITE_DOMAIN}/charts/ssq/basic" target="_blank" rel="noopener">查看完整走势图 ↗</a></span>
    </div>
    {main_charts}
    <div class="spark-grid">
      {spark_cards}
    </div>
  </section>

  <section id="features">
    <div class="sec-head">
      <h2>📐 开源数学分析引擎 &amp; Agent Skill</h2>
      <span class="sec-sub">MIT 开源 · Python 标准库零依赖计算</span>
    </div>
    <div class="feat-grid">
      <article class="feat">
        <h3>📊 冷热统计与遗漏回补</h3>
        <p>统计近 30 期频次与连续遗漏期数，将遗漏达到 2 倍平均理论周期的号码纳入历史观察清单。</p>
      </article>
      <article class="feat">
        <h3>⚖️ 三态比例偏离度</h3>
        <p>对比历史样本的奇偶占比与二项分布 / 超几何分布理论占比，量化短期样本偏离程度。</p>
      </article>
      <article class="feat">
        <h3>🔀 一阶马尔可夫状态转移</h3>
        <p>按和值大小、奇偶及和尾划分状态，统计近 100 期样本中相邻两期的状态转移条件概率。</p>
      </article>
      <article class="feat">
        <h3>〰️ 冷热摆动动量指数</h3>
        <p>追踪近 10 期热号与冷号的实际命中差值，以 ±70 作为统计学强摆动参考线。</p>
      </article>
    </div>
    <div class="skill-box">
      <div>
        <strong>⚡ 开源生态：MCP Server · 每日更新 CSV 数据集 · Agent Skill（Claude / Cursor / Hermes / OpenClaw）</strong>
        <div><code>python3 scripts/mcp_server.py</code> &nbsp;|&nbsp; <code>python3 skills/lottery-analysis/scripts/analyze.py --lottery ssq --fetch</code></div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn gold btn-sm" href="https://github.com/ai-caipiao/ai-caipiao/tree/main/data" target="_blank" rel="noopener">CSV 数据集 ↗</a>
        <a class="btn hero-ghost btn-sm" href="https://glama.ai/mcp/servers/@ai-caipiao/ai-caipiao" target="_blank" rel="noopener">Glama MCP ↗</a>
        <a class="btn hero-ghost btn-sm" href="https://github.com/ai-caipiao/ai-caipiao/blob/main/skills/lottery-analysis/SKILL.md" target="_blank" rel="noopener">SKILL.md ↗</a>
        <a class="btn hero-ghost btn-sm" href="https://github.com/ai-caipiao/ai-caipiao" target="_blank" rel="noopener">GitHub 源码 ↗</a>
      </div>
    </div>
  </section>

  <section class="vip-banner">
    <div>
      <h2>💎 升级 500.dog VIP，解锁 100 期深度统计与缩水回测</h2>
      <p>免费端展示近 30 期基础统计；VIP 会员可查看近 100 期完整历史、使用智能缩水方案 100 期真实开奖命中回测、三态偏离、冷热动量、马尔可夫转移矩阵及 CSV 导出。</p>
    </div>
    <a class="btn gold" href="{SITE_DOMAIN}/vip" target="_blank" rel="noopener" data-track="vip_banner">了解 VIP 权益（¥30/月起）↗</a>
  </section>
</main>

<footer class="site-footer">
  <div class="wrap">
    <p class="foot-nav">
      <a href="{SITE_DOMAIN}/" target="_blank" rel="noopener">500.dog 主站</a>
      <a href="{SITE_DOMAIN}/tools" target="_blank" rel="noopener">工具中心</a>
      <a href="{SITE_DOMAIN}/tools/shrink" target="_blank" rel="noopener">智能缩水</a>
      <a href="{SITE_DOMAIN}/tools/matrix" target="_blank" rel="noopener">旋转矩阵</a>
      <a href="{SITE_DOMAIN}/tools/sports" target="_blank" rel="noopener">竞彩计算</a>
      <a href="{SITE_DOMAIN}/ai" target="_blank" rel="noopener">AI 助手</a>
      <a href="{SITE_DOMAIN}/vip" target="_blank" rel="noopener">VIP 会员</a>
      <a href="https://github.com/ai-caipiao/ai-caipiao" target="_blank" rel="noopener">GitHub 开源仓库</a>
    </p>
    <p>数据整理自官方开奖公告 · 每日自动构建同步 · <a href="{SITE_DOMAIN}/" target="_blank" rel="noopener">www.500.dog</a></p>
    <p class="disclaimer">走势图和统计结果反映历史数据，仅供参考，不能预测未来开奖结果；本站只做数据分析与数学计算工具，不做号码推荐，不售彩票。请理性购彩。</p>
  </div>
</footer>
<script>
document.addEventListener('click', function (e) {{
  var a = e.target.closest('a[data-track]');
  if (a && typeof window.gtag === 'function') {{
    window.gtag('event', 'outbound_500dog', {{ link_label: a.getAttribute('data-track'), link_url: a.href }});
  }}
}});
</script>
</body>
</html>
"""


def csv_headers(key):
    if key == "ssq":
        return ["issue", "draw_date", "r1", "r2", "r3", "r4", "r5", "r6", "b1", "sum", "span", "odd_count"]
    if key == "dlt":
        return ["issue", "draw_date", "f1", "f2", "f3", "f4", "f5", "b1", "b2", "sum", "span", "odd_count"]
    if key in ("fc3d", "pl3"):
        return ["issue", "draw_date", "d1", "d2", "d3", "sum", "span", "odd_count"]
    if key == "pl5":
        return ["issue", "draw_date", "d1", "d2", "d3", "d4", "d5", "sum", "span", "odd_count"]
    return ["issue", "draw_date", *[f"n{i}" for i in range(1, 21)], "sum", "span", "odd_count"]


def export_csvs(draws_by_key, data_dir):
    os.makedirs(data_dir, exist_ok=True)
    for meta in LOTTERY_META:
        key = meta["key"]
        draws = sorted(draws_by_key.get(key, []), key=lambda d: d["issue"], reverse=True)
        out_path = os.path.join(data_dir, f"{key}.csv")
        headers = csv_headers(key)
        pad2 = key in ("ssq", "dlt", "kl8")
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for d in draws:
                facts = analyze.draw_facts(key, d["numbers"])
                nums = [fmt_ball(n, pad2=pad2) for n in d["numbers"]]
                writer.writerow([d["issue"], d["date"], *nums, facts["sum"], facts["span"], facts["odd"]])
        print(f"Exported CSV: {out_path} ({len(draws)} rows)", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=None, help="Existing draws JSON path (skip network fetch)")
    ap.add_argument("--fetch", action="store_true", help="Fetch latest draws from data.17500.cn")
    ap.add_argument("--save-draws", default=os.path.join(ROOT, "data", "draws.json"),
                    help="Where to cache fetched draws JSON")
    ap.add_argument("--csv-dir", default=os.path.join(ROOT, "data"),
                    help="Directory to export per-lottery CSV datasets (empty string to skip)")
    ap.add_argument("--out", default=os.path.join(ROOT, "index.html"), help="Output HTML path")
    args = ap.parse_args()

    if args.fetch or not args.input:
        if args.input and os.path.exists(args.input) and not args.fetch:
            with open(args.input, encoding="utf-8") as f:
                draws_by_key = json.load(f)
        else:
            draws_by_key = fetch_all_draws()
            if args.save_draws:
                os.makedirs(os.path.dirname(args.save_draws), exist_ok=True)
                with open(args.save_draws, "w", encoding="utf-8") as f:
                    json.dump(draws_by_key, f, ensure_ascii=False, indent=1)
                print(f"Saved draws cache: {args.save_draws}", file=sys.stderr)
    else:
        with open(args.input, encoding="utf-8") as f:
            draws_by_key = json.load(f)

    if args.csv_dir:
        export_csvs(draws_by_key, args.csv_dir)

    tz_cn = timezone(timedelta(hours=8))
    build_date = datetime.now(tz_cn).strftime("%Y-%m-%d %H:%M")
    out_html = build_html(draws_by_key, build_date)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out_html)
    print(f"Built {args.out} ({len(out_html)} bytes)", file=sys.stderr)


if __name__ == "__main__":
    main()
