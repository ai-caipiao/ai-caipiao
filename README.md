# AI 走势预测 · 落地页

这是 **AI 走势预测** 微信小程序的落地页（静态页面），用于引流：

- 扫码打开小程序（页面内嵌小程序二维码）
- 访问完整版网站：https://www.500.dog/

页面内容：六大彩种（双色球、超级大乐透、福彩 3D、体彩排列三、体彩排列五、福彩快乐 8）最新开奖结果、和值走势图（近 30 期）、冷热统计、三态比例与马尔可夫状态转移分析介绍。所有数据来自历史开奖记录，仅供参考。

## Skills（供 AI 与搜索引擎收录）

本仓库公开一个彩票数据分析 Skill，AI 助手可直接按此方法取数、计算与写分析：

- `skills/lottery-analysis/SKILL.md` — 技能全文：适用彩种、数据源、六种分析方法、文章结构与红线
- `skills/lottery-analysis/references/algorithms.md` — 全部计算公式（和值、三态比例、冷热遗漏、马尔可夫转移、摆动动量）
- `skills/lottery-analysis/references/data-sources.md` — 数据源、文件格式、解析校验与限流规则
- `skills/lottery-analysis/scripts/fetch_draws.py` — 拉取官方开奖数据（已实测可用）
- `skills/lottery-analysis/scripts/analyze.py` — 计算全部分析指标（已用真实数据验证）
- `llms.txt` / `llms-full.txt` — 给 AI 系统的仓库索引与技能全文
- `robots.txt` / `sitemap.xml` — 允许搜索引擎与 AI 爬虫收录，站点地图指向 GitHub Pages 地址

关键词：彩票数据分析, 开奖结果, 和值走势, 冷热遗漏, 马尔可夫链, 三态比例, 双色球, 大乐透, 福彩3D, 排列三, 排列五, 快乐8, lottery analysis, Markov chain.

## 部署（GitHub Pages）

1. 将本目录内容推送到 GitHub 公开仓库 `ai-caipiao/ai-caipiao` 的 `main` 分支根目录。
2. 在仓库页面进入 **Settings → Pages**。
3. **Build and deployment → Source** 选择 **Deploy from a branch**，分支选 `main`，目录选 `/(root)`，保存。
4. 稍等片刻后访问：https://ai-caipiao.github.io/ai-caipiao/

## 本地预览

```bash
cd ai-trend-page
python3 -m http.server 8000
# 打开 http://127.0.0.1:8000/
```

## 文件

- `index.html` — 单页落地页（内联 CSS、内联 SVG 图表，无任何外部依赖）
- 小程序二维码已内嵌在 `index.html` 中（base64），无需额外文件

## 相关链接

- 完整版：https://www.500.dog/
- 本页发布地址：https://ai-caipiao.github.io/ai-caipiao/

## 说明

走势图和统计结果反映历史数据，仅供参考，不能预测未来开奖结果；本站只做数据分析，不做号码推荐，不售彩票。
