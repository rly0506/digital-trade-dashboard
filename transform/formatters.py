"""统一的中文数字格式器 — 让数字符合中国阅读习惯。

设计原则：
  - 美元金额按"亿/千亿/万亿"分档（中国人最熟悉的阶梯）。
  - 不滥用十亿/百万（西方习惯），除非数值确实在这个量级。
  - 比例对比说"是 X 倍"而不是"高于 N%"（后者容易被误读为百分点）。
  - 所有阈值留余量：进入下一档前需要超过该档至少 10%，避免"0.10 万亿"这种尴尬。
"""
from __future__ import annotations


# 1 亿 (=1e8) 是中文阅读基础单位。
_E = 1e8


def usd(raw: float, *, unit_in: str = "USD") -> str:
    """把美元金额格式化成中文友好的字符串。

    Args:
        raw: 数值，单位由 ``unit_in`` 指定。
        unit_in: 输入单位之一：
            - "USD"      原始美元
            - "USD_mn"   百万美元（OECD 常见）
            - "USD_bn"   十亿美元
            - "100mn_USD" 亿美元（中国海关惯例）

    Returns:
        类似 ``"3,768 亿美元"`` / ``"1.15 万亿美元"`` / ``"6,140 亿美元"`` 的字符串。
    """
    # 先归一化到"亿美元"作为内部单位。
    if unit_in == "USD":
        in_yi = raw / _E
    elif unit_in == "USD_mn":
        in_yi = raw / 100  # 1 百万 = 1e6 → 1e6 / 1e8 = 0.01 亿
    elif unit_in == "USD_bn":
        in_yi = raw * 10   # 1 十亿 = 1e9 → 1e9 / 1e8 = 10 亿
    elif unit_in == "100mn_USD":
        in_yi = raw        # 已是"亿美元"
    else:
        raise ValueError(f"Unknown unit_in: {unit_in}")

    abs_yi = abs(in_yi)
    sign = "-" if in_yi < 0 else ""
    abs_yi_v = abs(in_yi)

    # 阈值：避免"0.x 万亿"这种小数表达。
    if abs_yi >= 11000:   # ≥ 1.1 万亿
        return f"{sign}{abs_yi_v / 10000:.2f} 万亿美元"
    if abs_yi >= 1000:    # 1000 亿 ~ 1 万亿
        return f"{sign}{abs_yi_v:,.0f} 亿美元"
    if abs_yi >= 10:      # 10 亿 ~ 1000 亿
        return f"{sign}{abs_yi_v:,.1f} 亿美元"
    if abs_yi >= 0.01:    # 0.01 亿 (=100万) ~ 10 亿
        return f"{sign}{abs_yi_v * 100:,.0f} 万美元"
    return f"{sign}{abs_yi_v * 1e8:,.0f} 美元"


def usd_signed(raw: float, *, unit_in: str = "USD") -> str:
    """带 +/- 符号的美元金额（用于差额/同比）。"""
    s = usd(abs(raw), unit_in=unit_in)
    return f"{'+' if raw >= 0 else '-'}{s}"


def pct(value: float, *, decimals: int = 1) -> str:
    """格式化为百分比，带正负号（用于增长率）。"""
    return f"{value:+.{decimals}f}%" if value != 0 else "0%"


def pct_plain(value: float, *, decimals: int = 1) -> str:
    """格式化为百分比，不带符号（用于占比、份额）。"""
    return f"{value:.{decimals}f}%"


def ratio_to_median(value: float, median: float) -> str:
    """比较型表述：把 "高于中位 83.1%" 改为不易误读的"是中位的 1.83 倍"。

    - 当倍数在 [0.5, 2] 之间时用"百分比之差"更直观。
    - 大于 2 倍或小于 0.5 倍时用倍数表达。
    """
    if median == 0 or not median == median:  # NaN guard
        return "—"
    multiple = value / median
    if multiple >= 2:
        return f"是中位的 **{multiple:.2f} 倍**"
    if multiple <= 0.5:
        return f"仅为中位的 **{multiple:.2f} 倍**"
    diff_pct = (value - median) / median * 100
    direction = "高于" if diff_pct >= 0 else "低于"
    return f"{direction}中位 **{abs(diff_pct):.1f}%**"


def value_for_chart(value: float, *, unit_in: str = "USD") -> tuple[float, str]:
    """给图表 Y 轴用：返回 (缩放后的数值, 显示用单位标签)。

    保持图表内单位**一致** — 选一档贴近最大值即可，避免轴上数字过长。
    """
    if unit_in == "USD":
        in_yi = value / _E
    elif unit_in == "USD_mn":
        in_yi = value / 100
    elif unit_in == "USD_bn":
        in_yi = value * 10
    elif unit_in == "100mn_USD":
        in_yi = value
    else:
        raise ValueError(f"Unknown unit_in: {unit_in}")

    abs_yi = abs(in_yi)
    if abs_yi >= 11000:
        return in_yi / 10000, "万亿美元"
    if abs_yi >= 10:
        return in_yi, "亿美元"
    return in_yi * 100, "万美元"
