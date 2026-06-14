# 📦 课堂展示交付物清单

> 本目录是为「商业数据库」课程演示准备的所有原材料。
> 主线：**双线** — 数据成果 + AI 协作过程（Vibe Coding）

---

## 已完成的原材料

| 文件 / 目录 | 用途 | 大小 |
|---|---|---|
| `演讲稿.md` | 一字一句口播稿（19 分钟讲述 + Q&A） | ~7 KB |
| `AI协作过程精选.md` | 10 个 AI 协作关键节点 + 复盘 | ~7 KB |
| `项目报告.md` | 学术风格完整报告（可 PDF 化） | ~10 KB |
| `diagrams/architecture.png` | 系统架构图（5 数据源 → fetcher → cache → chart → app） | — |
| `diagrams/ai_collaboration.png` | AI 协作 10 个里程碑时间线 | — |
| `screenshots/01_overview_bubble.png` | 四象限气泡图（核心故事图）| 1600×900 @2x |
| `screenshots/02_overview_treemap.png` | 服务出口 Treemap | 1600×900 @2x |
| `screenshots/03_wb_china_vs_benchmark.png` | 中国 vs G20 ICT 出口占比 | 1600×900 @2x |
| `screenshots/04_wb_ranking.png` | G20 互联网普及率排名 | 1600×900 @2x |
| `screenshots/05_comtrade_sankey.png` | 中国跨境电商出口流向 | 1700×950 @2x |
| `screenshots/06_customs_area.png` | 月度进出口面积图 | 1600×900 @2x |
| `code_package.zip` | 干净的代码包（已剔除 __pycache__ / 缓存 / 中间文件） | 47 KB |
| `make_diagrams.py` | 生成架构图的脚本（可重跑） | — |
| `make_screenshots.py` | 生成 6 张图的脚本（可重跑） | — |

---

## 推荐演示流程

### 课前（必做）
1. ✅ 把仪表盘起来：`streamlit run app.py`，确认 6 个 Tab 都能渲染
2. ✅ 预热缓存：`python scripts/refresh_all.py`，确保现场不依赖网络
3. ⏳ 决定是否部署到云端（看下面"待决策"）

### 课堂演示（19 分钟）
完全跟随 `演讲稿.md` 即可。结构：

| 时间 | 段落 |
|---|---|
| 0:00–1:00 | 开场 — Vibe Coding 介绍 |
| 1:00–9:00 | **数据成果**（KPI / 4 张故事图 / 月度数据 / 方法论 Tab）|
| 9:00–17:00 | **AI 协作过程**（CLAUDE.md / Bug 自愈 / Workflow 多 agent / 中文本地化）|
| 17:00–19:00 | 收尾 — 局限 + 学到了什么 |
| 19:00–25:00 | Q&A（演讲稿末尾有 5 个高频问题预备答案）|

### 课后（可选）
- 把代码包 `code_package.zip` 发给老师 / 同学
- 推荐感兴趣的同学 clone 后跑 `pip install -r requirements.txt && streamlit run app.py`

---

## 待决策（你看过原材料后再讨论）

> 现在原材料就绪。下一步**是否生成 PPT/PDF/部署**取决于你的需求。

### 决策 1：要不要生成 .pptx？
你之前选了"先出原材料后决定"。看过演讲稿和截图后，请告诉我：
- ☐ 生成 .pptx（用 python-pptx），可在 PowerPoint/WPS 编辑
- ☐ 不要 .pptx，直接对照演讲稿和截图讲就好

### 决策 2：要不要 PDF 报告？
- ☐ `项目报告.md` → PDF（用 pandoc 或 marp 导出）
- ☐ Markdown 就够了，老师能读

### 决策 3：要不要云端部署 + 二维码？
你之前选了"部署云端·课前发二维码"。需要：
- ☐ 我现在帮你做：需要你提供 GitHub 账号 + 同意把代码 push 到 public 仓库；约 1–2 小时
- ☐ 暂缓，先看本地版本是否满意

---

## 仪表盘当前状态

启动后访问 http://localhost:8501，6 个 Tab：

| Tab | 主要内容 |
|---|---|
| 🏠 总览 | 4 张 KPI · 气泡四象限 · Treemap · 比较型自动洞察 |
| 📈 数字服务贸易 | 4 个 WB 指标 · China vs Benchmark · 趋势/排名/动画地图 |
| 🆕 OECD 数字贸易 | 4 个实验指标 + BATIS 服务贸易 + 覆盖说明 |
| 📦 跨境电商品类 | HS 堆叠 · 时间机器双饼 · 桑基流向 · 热力图 · 增长象限 |
| 🇨🇳 中国月度进出口 | 面积图 · 滚动 12 月分析 |
| 📚 方法论 | 实时数据源状态表 + 5 节方法论文档 |

**数据新鲜度**：
- 中国海关到 2026-05（最新）
- WB / OECD BATIS / Comtrade 到 2024
- OECD 数字贸易到 2023（实验性指标）

---

## 文件依赖关系

```
diagrams/ ← make_diagrams.py
screenshots/ ← make_screenshots.py（依赖 fetchers + charts + 已缓存数据）
code_package.zip ← 由 zipfile 脚本生成（不含本目录 / data / __pycache__）
*.md ← 静态内容，手工调整
```

如果改了图表或数据，直接：
```bash
python delivery/make_diagrams.py
python delivery/make_screenshots.py
```
就能重新生成所有原材料。
