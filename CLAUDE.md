
# Digital Trade Dashboard

一个自动抓取、整合并可视化**跨境电商**与**数字服务贸易**数据的交互式仪表盘项目。

> 给 AI 助手的话：本文件用于向 Claude Code（或其他 AI 编程助手）介绍项目背景、技术栈、数据源约束与目录约定。开始任何编码前请先完整阅读本文件。

---

## 1. 项目目标

- 自动从公开权威数据源获取**跨境电商进出口**与**数字服务贸易**最新数据。
- 清洗、整合多源数据，落地到本地缓存（Parquet/CSV）。
- 通过 Streamlit 仪表盘展示动态图表（趋势、结构、国别对比、增长率等）。
- 用户访问页面即可看到"最新动态"，无需手动跑脚本。

## 2. 技术栈

| 用途 | 选型 | 备注 |
|---|---|---|
| 仪表盘框架 | **Streamlit** 1.58 | 一条命令启动，自带交互组件 |
| 交互图表 | **Plotly** 6.8 | 折线/柱状/地图/桑基图 |
| 静态导出 | matplotlib + kaleido | 报告/PPT 用 |
| 数据处理 | pandas 2.3, numpy 2.3 | |
| 数据源 SDK | `wbgapi`(世行)、`comtradeapicall`(UN Comtrade)、`akshare`(中国海关/统计) | |
| HTTP/解析 | requests, aiohttp, beautifulsoup4, lxml | 兜底抓取 |
| 缓存 | pyarrow (Parquet) + `@st.cache_data` | |

Python 3.11.6（路径 `D:\python\python3.11.6\python.exe`）。

## 3. 数据源与已知约束 ⚠️

### 3.1 UN Comtrade（联合国贸易数据库）
- **无 API key**，仅可用免费公开端点（`/public/`），有每分钟/每月调用限额。
- 重点取：HS 编码细分的电商相关品类（如 8517 通信设备、8471 计算机、9504 游戏机等），按月/年 + 报告国（reporter）拉。
- 优先取**中国**作为 reporter，与世界、美国、欧盟、东盟等对手国双向数据。
- 失败要降级：免费端点拿不到时回退到本地预缓存样本。

### 3.2 世界银行（wbgapi）
- 关键指标代码：
  - `BX.GSR.CCIS.ZS` 数字可交付服务出口占比
  - `BX.GSR.NFSV.CD` 商业服务出口（美元）
  - `BM.GSR.NFSV.CD` 商业服务进口（美元）
  - `IT.NET.USER.ZS` 互联网用户占比
- 无需 key，调用稳定。

### 3.3 akshare（中国海关 / 统计局）
- 常用接口：
  - `ak.macro_china_hgjck()` 海关进出口月度
  - `ak.macro_china_trade_balance()` 贸易差额
- 国内网络偶发抖动，需 retry。

## 4. 目录结构（约定）

```
digital-trade-dashboard/
├── CLAUDE.md              # 本文件
├── README.md              # 用户使用说明
├── requirements.txt       # 依赖清单
├── app.py                 # Streamlit 入口
├── config.py              # 国家/指标/HS码 等常量
├── fetchers/              # 数据抓取层（每个源一个文件）
│   ├── __init__.py
│   ├── comtrade.py
│   ├── worldbank.py
│   └── china_customs.py
├── transform/             # 清洗/合并
│   └── pipeline.py
├── charts/                # 复用的 Plotly 图表函数
│   └── builders.py
├── data/
│   ├── raw/               # 原始抓取结果
│   ├── cache/             # Parquet 缓存
│   └── sample/            # 离线兜底样本
└── scripts/
    └── refresh_all.py     # 手动触发全量刷新
```

## 5. 运行约定

```bash
# 启动仪表盘
streamlit run app.py

# 全量刷新缓存
python scripts/refresh_all.py
```

数据缓存策略：
- Streamlit 页面用 `@st.cache_data(ttl=3600)` 装饰 fetcher，1 小时内不重复请求。
- 磁盘 Parquet 缓存按 `<source>_<indicator>_<date>.parquet` 命名。
- 任何 fetcher 必须有 `try/except` + 离线样本兜底，保证仪表盘永远能渲染。

## 6. 编码风格

- 模块短、函数单职责；fetcher 只负责"拿到 DataFrame"，不画图。
- 所有对外函数返回标准化 `pandas.DataFrame`，列名英文、含 `year`/`country`/`value`/`indicator`。
- 注释只写"为什么"，不写"是什么"。
- 不要为了"将来可能用到"加抽象层。

## 7. 已知环境注意事项

- 项目根路径**不要含中文/空格**，否则 Streamlit 的 watchdog 文件监听会异常 → 已放在 `D:\商业数据库\digital-trade-dashboard\`（父目录有中文，但项目内全英文，目前可用）。
- Windows + MINGW64 shell，路径分隔符在 Python 内统一用 `pathlib.Path`。
- 中文图表标签需在 matplotlib 中设置 `rcParams['font.sans-serif']=['Microsoft YaHei']`；Plotly 默认支持中文。

## 8. 路线图

- [ ] Step 1: 项目骨架 + requirements.txt
- [ ] Step 2: fetcher（worldbank、akshare、comtrade 免费端点）+ 离线样本
- [ ] Step 3: transform pipeline + 缓存
- [ ] Step 4: charts/builders（趋势、结构饼图、国别对比、地图）
- [ ] Step 5: app.py 仪表盘页面与筛选器
- [ ] Step 6: 启动验证 + README
