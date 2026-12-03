# AI 彩票数据分析与工具（500.dog 开源落地页 & Agent Skill）

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

中国彩票历史开奖数据的**中国红门户风格静态落地页**与**开放分析 Skill**：每日自动同步六大彩种最新开奖与近 30 期和值走势，提供「AI 走势预测」微信小程序入口、直连 `www.500.dog` 全套福彩/体彩计算与缩水工具、多模型 AI 智能助手，以及一条命令生成完整数据分析报告的 Python 工具。

- 静态落地页（GitHub Pages）：https://ai-caipiao.github.io/ai-caipiao/
- 新版完整版数据与工具站：https://www.500.dog/
- AI 智能数据分析助手：https://www.500.dog/ai

## 落地页与主站能力对照

| 模块 | GitHub Pages 落地页（本仓库） | 500.dog 完整版主站 |
| --- | --- | --- |
| 最新开奖与基本指标 | 每日自动构建同步 6 大彩种最新开奖（红/蓝/数字球、和值、跨度、奇偶） | 实时同步 150 期数据库 + 每期详情页与 CSV 导出 |
| 走势图表 | 近 30 期和值内联 SVG 折线图（红金配色） | 交互式近 30/100 期连线走势、遗漏分布图、3D 形态多维度指标 |
| 智能缩水与数学矩阵 | 快捷直达入口 | [智能缩水过滤](https://www.500.dog/tools/shrink)（VIP 百期回测）、[旋转矩阵保底](https://www.500.dog/tools/matrix) |
| 福彩 / 体彩 / 竞技彩工具 | 快捷直达入口 | 双色球/大乐透(含3元追加)/3D/排列三五/竞彩过关/传统足彩14场任九/杀号复盘 |
| AI 智能助手 | 能力导览 | [多模型 AI 助手](https://www.500.dog/ai)（一句话配缩水条件、开奖简报、方案体检、规则问答） |
| 移动端入口 | 内置「AI 走势预测」微信小程序二维码 | 移动端自适应门户 + 底部导航栏 |

## 开源 Skill 功能

- **四种统计分析方法**：冷热统计与遗漏回补、和值走势、三态比例偏离度、一阶马尔可夫状态转移、冷热摆动动量。
- **零依赖**：所有拉取、分析与落地页构建脚本仅使用 Python 3.8+ 标准库，无需安装任何第三方包。
- **每日自动同步**：内置 `.github/workflows/update-draws.yml`，每天开奖后自动拉取最新数据并重建 `index.html`。
- **开放标准**：`lottery-analysis` Skill 遵循 Agent Skills 开放标准，可被 Hermes、OpenClaw（大龙虾）、WorkBuddy、Claude Code、Codex 等直接调用。

## 快速开始

### 1. 浏览或本地重建落地页

```bash
# 使用缓存开奖数据快速重建（无网络等待）
python3 scripts/build_landing.py --input data/draws.json

# 或从官方数据源拉取最新 6 彩种开奖并重建 index.html
python3 scripts/build_landing.py --fetch --save-draws data/draws.json

# 本地预览
python3 -m http.server 8000
# 打开 http://127.0.0.1:8000/
```

### 2. 用 Skill 生成单彩种分析报告

```bash
git clone https://github.com/ai-caipiao/ai-caipiao.git
cd ai-caipiao/skills/lottery-analysis
python3 scripts/analyze.py --lottery ssq --fetch --out report.json
```

换彩种只需改 `--lottery`（`fc3d` / `pl3` / `pl5` / `ssq` / `dlt` / `kl8`）。
示例效果见：[示例报告（双色球第 2026138 期真实数据）](skills/lottery-analysis/examples/report-ssq.md)。

### 3. 把 Skill 装进你的智能体

- **Hermes**：`hermes skills install https://raw.githubusercontent.com/ai-caipiao/ai-caipiao/main/skills/lottery-analysis/SKILL.md`
- **OpenClaw（大龙虾）**：把 `https://github.com/ai-caipiao/ai-caipiao/tree/main/skills/lottery-analysis` 发给大龙虾，让它安装。
- **WorkBuddy（CodeBuddy CLI）**：`cp -r skills/lottery-analysis ~/.codebuddy/skills/`（项目内用 `.codebuddy/skills/lottery-analysis`）

详细说明见 [skills/README.md](skills/README.md)。

## 项目结构

```text
.
├── index.html                        # 中国红 + 鎏金白卡门户落地页（内联 CSS 与 SVG 图表）
├── assets/
│   └── mp-qrcode.png                 # 「AI 走势预测」微信小程序二维码
├── data/
│   └── draws.json                    # 最近 150 期真实开奖缓存（自动更新）
├── scripts/
│   └── build_landing.py              # Python 标准库落地页自动构建脚本
├── .github/workflows/
│   └── update-draws.yml              # GitHub Actions 每日定时拉取开奖与自动构建工作流
├── skills/
│   ├── README.md                     # Skills 索引与各平台安装方法
│   └── lottery-analysis/
│       ├── SKILL.md                  # 技能全文：适用彩种、数据源、分析方法、红线
│       ├── references/               # 算法公式与数据源参考
│       ├── scripts/                  # 取数与分析脚本（Python 标准库）
│       └── examples/                 # 示例报告（真实数据生成）
├── llms.txt / llms-full.txt          # 给 AI 系统的仓库索引、主站工具索引与技能全文
├── robots.txt / sitemap.xml          # 搜索引擎与 AI 爬虫收录
└── LICENSE                           # MIT
```

## 部署自己的副本（GitHub Pages）

1. Fork 本仓库。
2. 在仓库页面进入 **Settings → Pages**，**Source** 选择 **Deploy from a branch**（`main` 分支、`/(root)` 目录）并保存。
3. 如需每日自动更新开奖数据，确保 **Settings → Actions → General** 中 **Workflow permissions** 允许 `Read and write permissions`。
4. 访问 `https://<你的用户名>.github.io/ai-caipiao/`。

## 许可

MIT，见 [LICENSE](LICENSE)。

## 免责声明

走势图和统计结果反映历史数据，仅供参考，不能预测未来开奖结果；本站只做数据分析与数学计算工具，不做号码推荐，不售彩票。数据整理自官方开奖公告，仅供数据分析与概率统计学习交流，不构成投注建议；彩票每期开奖均为独立随机事件，请理性购彩。
