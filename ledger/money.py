"""金额在“元”的文本和“分”的整数之间转换。"""

from decimal import Decimal, InvalidOperation

from ledger.errors import LedgerError


def parse_amount(text: str) -> int:
    """把“元”的文本解析成“分”的整数。

    只接受大于 0、最多两位小数的数字，否则抛 LedgerError。
    """
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError, TypeError):
        raise LedgerError(f"金额不是数字：{text}")
    if not value.is_finite():
        raise LedgerError(f"金额不是数字：{text}")
    if value <= 0:
        raise LedgerError("金额必须大于 0")
    # 放大 100 倍后不是整数，说明超过两位小数
    scaled = value * 100
    if scaled != scaled.to_integral_value():
        raise LedgerError("金额最多两位小数")
    return int(scaled)


def format_amount(cents: int) -> str:
    """把“分”的整数格式化成“元”的文本，保留两位小数。"""
    return f"{cents // 100}.{cents % 100:02d}"
