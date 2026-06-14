"""Project-wide constants: countries, indicators, HS codes, paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CACHE_DIR = DATA_DIR / "cache"
SEED_DIR = DATA_DIR / "seed"
SAMPLE_DIR = DATA_DIR / "sample"
for _d in (RAW_DIR, CACHE_DIR, SAMPLE_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# World Bank indicators relevant to digital trade.
WB_INDICATORS = {
    "BX.GSR.CCIS.ZS": "ICT service exports (% of service exports)",
    "BX.GSR.NFSV.CD": "Commercial service exports (USD)",
    "BM.GSR.NFSV.CD": "Commercial service imports (USD)",
    "IT.NET.USER.ZS": "Internet users (% of population)",
}

# Country focus list (ISO3 codes used by World Bank & Comtrade).
FOCUS_COUNTRIES = {
    "CHN": "中国",
    "USA": "美国",
    "DEU": "德国",
    "JPN": "日本",
    "GBR": "英国",
    "KOR": "韩国",
    "IND": "印度",
    "VNM": "越南",
    "SGP": "新加坡",
    "FRA": "法国",
}

# Wider lookup so OECD-only countries (AUT, BEL, NLD, IRL, etc.) also get a 中文 label.
COUNTRY_NAMES_CN = {
    **FOCUS_COUNTRIES,
    "AUT": "奥地利", "BEL": "比利时", "NLD": "荷兰", "IRL": "爱尔兰",
    "ITA": "意大利", "ESP": "西班牙", "PRT": "葡萄牙", "GRC": "希腊",
    "POL": "波兰", "CZE": "捷克", "HUN": "匈牙利", "SVK": "斯洛伐克",
    "SVN": "斯洛文尼亚", "EST": "爱沙尼亚", "LVA": "拉脱维亚", "LTU": "立陶宛",
    "FIN": "芬兰", "SWE": "瑞典", "DNK": "丹麦", "NOR": "挪威",
    "CHE": "瑞士", "ISL": "冰岛", "LUX": "卢森堡",
    "CAN": "加拿大", "MEX": "墨西哥", "BRA": "巴西", "CHL": "智利",
    "COL": "哥伦比亚", "AUS": "澳大利亚", "NZL": "新西兰",
    "TUR": "土耳其", "ISR": "以色列", "ZAF": "南非",
    "RUS": "俄罗斯", "IDN": "印尼", "THA": "泰国", "MYS": "马来西亚",
    "PHL": "菲律宾", "HKG": "中国香港", "TWN": "中国台湾", "MAC": "中国澳门",
    "ARG": "阿根廷", "CRI": "哥斯达黎加", "SAU": "沙特阿拉伯",
}

# G20 baseline cohort — used as "median" reference across the dashboard.
# G20 has 19 sovereign members (EU = the 20th, excluded here to avoid double-counting
# DEU / FRA / ITA which are also EU members). All ISO3.
G20_COUNTRIES = [
    "ARG", "AUS", "BRA", "CAN", "CHN", "DEU", "FRA", "GBR", "IDN", "IND",
    "ITA", "JPN", "KOR", "MEX", "RUS", "SAU", "TUR", "USA", "ZAF",
]
BASELINE_LABEL = "G20 中位数 (n=19)"

# HS chapters/headings closely tied to cross-border e-commerce flows.
HS_CODES = {
    "8517": "电话机、通信设备",
    "8471": "自动数据处理设备（电脑）",
    "8528": "显示器与电视",
    "9504": "电子游戏设备",
    "9503": "玩具",
    "6109": "T恤衫",
    "6203": "男装",
    "6204": "女装",
    "4202": "箱包",
    "6404": "纺织鞋靴",
    "3304": "美妆护肤",
    "7117": "仿首饰",
    "8504": "电源与充电器",
    "8544": "电线电缆",
    "3926": "塑料制品与配件",
}

# UN Comtrade partner M49 codes. Regional "stories" are built by grouping
# country/area rows so we avoid relying on less portable aggregate codes.
COMTRADE_PARTNERS = {
    "0": {"label": "世界合计", "group": "世界合计"},
    "842": {"label": "美国", "group": "美国"},
    "344": {"label": "中国香港", "group": "日韩港"},
    "392": {"label": "日本", "group": "日韩港"},
    "410": {"label": "韩国", "group": "日韩港"},
    "276": {"label": "德国", "group": "欧洲主要市场"},
    "528": {"label": "荷兰", "group": "欧洲主要市场"},
    "250": {"label": "法国", "group": "欧洲主要市场"},
    "826": {"label": "英国", "group": "欧洲主要市场"},
    "704": {"label": "越南", "group": "东盟主要市场"},
    "702": {"label": "新加坡", "group": "东盟主要市场"},
    "458": {"label": "马来西亚", "group": "东盟主要市场"},
    "764": {"label": "泰国", "group": "东盟主要市场"},
    "360": {"label": "印尼", "group": "东盟主要市场"},
    "608": {"label": "菲律宾", "group": "东盟主要市场"},
}
DEFAULT_COMTRADE_PARTNERS = ["0", "842", "344", "392", "410", "276", "528", "250", "826", "704", "702", "458", "764", "360", "608"]

DEFAULT_YEARS = list(range(2014, 2025))
