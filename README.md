# 🌐 数字贸易动态仪表盘 · Digital Trade Dashboard

一个**让数据自己说话**的交互式仪表盘 — 自动整合 5 大权威源（World Bank、OECD、UN Comtrade、中国海关、akshare），用 Plotly 图表呈现全球数字服务贸易与跨境电商的最新动态。

> 一行命令启动 · 数据每小时自动刷新 · 离线也能完整演示

---

## ✨ 看点

| 故事 | 在哪个 Tab | 用什么图表 |
|---|---|---|
| 🎯 **数字基础设施 × 数字贸易表现 × 经济规模** 三维一张图 | 🏠 总览 | 气泡散点 + 中位数四象限分隔 |
| 🎯 **全球数字服务出口"二八格局"** | 🏠 总览 | Treemap 树状面积图 |
| 🎯 **中国数字贸易 vs 同业 vs 中位数** | 📈 数字服务贸易 | 加粗对比折线 |
| 🎯 **十年全球数字化版图演变** | 📈 数字服务贸易 | 按年份动画的世界地图 |
| 🎯 **中国跨境电商品类结构与流向** | 📦 跨境电商品类 | HS 编码堆叠柱 + 时间机器双饼 + 目的地桑基图 |
| 🎯 **中国月度进出口最新动态** | 🇨🇳 中国月度进出口 | 进出口面积图 + 差额线 |

---

## 📊 数据源

| 源 | 用途 | 更新到 |
|---|---|---|
| **OECD Digital Trade Statistics** (SDMX) | 数字可交付服务、数字订购贸易 | 2023 |
| **OECD BATIS** (SDMX) | 各国服务贸易出口/进口 | **2024**（比 WB 新 1 年）|
| **World Bank Open Data** (wbgapi) | ICT 出口占比、商业服务、互联网普及率 | 2024 |
| **UN Comtrade** (Public API) | 中国跨境电商相关 HS 品类出口 | 2024 |
| **中国海关 / NBS** (akshare) | 月度进出口与贸易差额 | **2026-05** |

**全部公开数据 · 无需注册 API Key**。任何源调用失败都会自动回退到离线样本，仪表盘永不空白。

---

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 一键预热数据（可选；首次访问时也会自动拉）
python scripts/refresh_all.py

# 3. 启动
streamlit run app.py
```

浏览器自动打开 http://localhost:8501 。

---

## 🎨 设计理念

- **数据会说话**：每张图配一句"怎么读"的引导文字，让观众自己得出结论
- **一图一论点**：拒绝堆图。每张图只回答一个问题
- **新鲜度透明**：每个 Tab 顶部明示数据源、更新时间、是否实时
- **演示安全**：离线样本兜底 + 1 小时缓存 + 一键清空，断网也能讲完

---

## 📁 项目结构

```
digital-trade-dashboard/
├── app.py                  # Streamlit 入口（总览 + 4 个 Tab）
├── config.py               # 国家、HS 码、指标常量
├── fetchers/               # 数据抓取层（每源一文件，返回 df + meta）
│   ├── worldbank.py
│   ├── oecd.py             # ← 数字贸易最权威源
│   ├── comtrade.py
│   └── china_customs.py
├── transform/insights.py   # 自动生成"洞察文本"
├── charts/builders.py      # Plotly 图表函数（含故事图）
├── data/cache/             # Parquet 数据缓存
└── scripts/refresh_all.py  # 强制重取所有源
```

---

## 🛠️ 技术栈

Streamlit · Plotly · pandas · wbgapi · SDMX (OECD) · akshare · pyarrow

Python 3.11+ · Windows / macOS / Linux

---

## 📜 License

学习与展示用途。各数据源版权归原机构所有。
