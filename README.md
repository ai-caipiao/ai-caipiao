# AI 走势预测 · 落地页

这是 **AI 走势预测** 微信小程序的落地页（静态页面），用于引流：

- 扫码打开小程序（页面内嵌小程序二维码）
- 访问完整版网站：https://zc310.github.io/

页面内容：六大彩种（双色球、超级大乐透、福彩 3D、体彩排列三、体彩排列五、福彩快乐 8）最新开奖结果、和值走势图（近 30 期）、冷热统计、三态比例与马尔可夫状态转移分析介绍。所有数据来自历史开奖记录，仅供参考。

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

- 完整版：https://zc310.github.io/
- 本页发布地址：https://ai-caipiao.github.io/ai-caipiao/

## 说明

走势图和统计结果反映历史数据，仅供参考，不能预测未来开奖结果；本站只做数据分析，不做号码推荐，不售彩票。
