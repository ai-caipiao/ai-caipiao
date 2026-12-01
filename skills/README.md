# Skills

本目录的 Skills 遵循 [Agent Skills 开放标准](https://agentskills.io/)（`SKILL.md` + YAML frontmatter），
一个 skill 写一次，可被支持该标准的智能体直接调用，包括 Hermes、OpenClaw（大龙虾）、
WorkBuddy（CodeBuddy CLI）、Claude Code、Codex 等。

## lottery-analysis — 彩票数据分析

一句话价值：**一条命令，得到最新一期彩票的完整数据分析报告**——最新开奖与和值、
近 30 期和值走势、三态比例偏离、冷热与遗漏榜、马尔可夫转移矩阵、冷热摆动动量。

- 技能全文：`lottery-analysis/SKILL.md`
- 示例输出：`lottery-analysis/examples/report-ssq.md`（双色球第 2026138 期真实数据）
- 快速开始：`python3 lottery-analysis/scripts/analyze.py --lottery ssq --fetch --out report.json`
- 只需 Python 3.8+，标准库，无需安装任何依赖包；只做历史数据的描述性统计，不做号码推荐。

## 安装

### Hermes

```bash
hermes skills install https://raw.githubusercontent.com/ai-caipiao/ai-caipiao/main/skills/lottery-analysis/SKILL.md
```

### OpenClaw（大龙虾）

把这个地址发给大龙虾，让它安装：

```
https://github.com/ai-caipiao/ai-caipiao/tree/main/skills/lottery-analysis
```

### WorkBuddy（CodeBuddy CLI）

```bash
git clone https://github.com/ai-caipiao/ai-caipiao.git
cp -r ai-caipiao/skills/lottery-analysis ~/.codebuddy/skills/
```

项目内使用则放到 `.codebuddy/skills/lottery-analysis`。

## 许可

MIT。完整版数据分析站：https://www.500.dog/
