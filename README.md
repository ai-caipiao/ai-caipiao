# AI 走势预测

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

中国彩票历史开奖数据的落地页与开放分析 Skill：六大彩种最新开奖、和值走势、
以及一条命令生成完整数据分析报告的工具。

Lottery historical draw analysis for six Chinese lotteries (SSQ, DLT, FC3D, PL3, PL5, KL8):
a landing page plus an open skill that generates a full analysis report with one command.

- 落地页：https://ai-caipiao.github.io/ai-caipiao/
- 完整版数据分析站：https://www.500.dog/

## 功能

- **最新开奖**：双色球、超级大乐透、福彩 3D、体彩排列三、体彩排列五、福彩快乐 8 的
  最新一期开奖结果，附和值、奇偶、跨度、和尾。
- **和值走势**：近 30 期和值走势图，附均值线与最高、最低点。
- **四种分析方法**：冷热统计、和值走势、三态比例、马尔可夫状态转移，全部基于历史开奖数据计算。
- **一键分析报告**：`lottery-analysis` skill，一条命令拉取官方开奖数据并输出完整报告
  （和值走势、三态比例偏离、冷热与遗漏榜、马尔可夫转移矩阵、冷热摆动动量）。
- **零依赖**：分析脚本只用 Python 3.8+ 标准库，无需安装任何依赖包。
- **开放标准**：skill 遵循 Agent Skills 开放标准，可被 Hermes、OpenClaw（大龙虾）、
  WorkBuddy、Claude Code、Codex 等支持该标准的智能体直接调用。

## 快速开始

### 看页面

打开 https://ai-caipiao.github.io/ai-caipiao/ ，扫码打开「AI 走势预测」微信小程序，
或前往完整版 https://www.500.dog/ 查看 100 期历史与更多工具。

### 用 skill 生成分析报告

```bash
git clone https://github.com/ai-caipiao/ai-caipiao.git
cd ai-caipiao/skills/lottery-analysis
python3 scripts/analyze.py --lottery ssq --fetch --out report.json
```

换彩种只需改 `--lottery`（`fc3d` / `pl3` / `pl5` / `ssq` / `dlt` / `kl8`）。
先看效果：[示例报告（双色球第 2026138 期真实数据）](skills/lottery-analysis/examples/report-ssq.md)。

### 把 skill 装进你的智能体

- **Hermes**：`hermes skills install https://raw.githubusercontent.com/ai-caipiao/ai-caipiao/main/skills/lottery-analysis/SKILL.md`
- **OpenClaw（大龙虾）**：把 `https://github.com/ai-caipiao/ai-caipiao/tree/main/skills/lottery-analysis` 发给大龙虾，让它安装。
- **WorkBuddy（CodeBuddy CLI）**：`cp -r skills/lottery-analysis ~/.codebuddy/skills/`（项目内用 `.codebuddy/skills/lottery-analysis`）

详细说明见 [skills/README.md](skills/README.md)。

## 本地预览

```bash
python3 -m http.server 8000
# 打开 http://127.0.0.1:8000/
```

## 项目结构

```
.
├── index.html                        # 落地页（内联 CSS、内联 SVG 图表，无外部依赖）
├── skills/
│   ├── README.md                     # Skills 索引与各平台安装方法
│   └── lottery-analysis/
│       ├── SKILL.md                  # 技能全文：适用彩种、数据源、分析方法、红线
│       ├── references/               # 算法公式与数据源参考
│       ├── scripts/                  # 取数与分析脚本（Python 标准库）
│       └── examples/                 # 示例报告（真实数据生成）
├── llms.txt / llms-full.txt          # 给 AI 系统的仓库索引与技能全文
├── robots.txt / sitemap.xml          # 搜索引擎与 AI 爬虫收录
└── LICENSE                           # MIT
```

## 部署自己的副本（GitHub Pages）

1. Fork 本仓库。
2. 在仓库页面进入 **Settings → Pages**。
3. **Build and deployment → Source** 选择 **Deploy from a branch**，分支选 `main`，目录选 `/(root)`，保存。
4. 稍等片刻后访问 `https://<你的用户名>.github.io/ai-caipiao/`。

## 参与贡献

欢迎提交 Issue 和 Pull Request：

1. Fork 本仓库并创建分支。
2. 修改后确保脚本可用（`python3 skills/lottery-analysis/scripts/analyze.py --lottery fc3d --fetch` 能正常出报告）。
3. 提交 PR 并说明改动。

## 许可

MIT，见 [LICENSE](LICENSE)。

## 免责声明

走势图和统计结果反映历史数据，仅供参考，不能预测未来开奖结果；本站只做数据分析，
不做号码推荐，不售彩票。数据整理自官方开奖公告，仅供数据分析与概率统计学习交流，
不构成投注建议；彩票每期开奖均为独立随机事件，请理性购彩。
