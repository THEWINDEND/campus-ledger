"""money.py 的测试：金额在“元”的文本和“分”的整数之间转换。"""

import pytest

from ledger.errors import LedgerError
from ledger.money import format_amount, parse_amount


def test_parse_integer_yuan():
    assert parse_amount("12") == 1200
    assert parse_amount("45") == 4500


def test_parse_decimal_yuan():
    assert parse_amount("12.5") == 1250
    assert parse_amount("0.01") == 1
    assert parse_amount("12.50") == 1250


def test_parse_rejects_non_number():
    for bad in ["abc", "", "12.5x", "1.2.3"]:
        with pytest.raises(LedgerError, match="金额不是数字"):
            parse_amount(bad)


def test_parse_rejects_zero_and_negative():
    for bad in ["0", "-5", "-0.01"]:
        with pytest.raises(LedgerError, match="金额必须大于 0"):
            parse_amount(bad)


def test_parse_rejects_more_than_two_decimals():
    for bad in ["12.345", "0.001"]:
        with pytest.raises(LedgerError, match="金额最多两位小数"):
            parse_amount(bad)


def test_format_cents_to_yuan():
    assert format_amount(1250) == "12.50"
    assert format_amount(600) == "6.00"
    assert format_amount(1) == "0.01"
    assert format_amount(10000) == "100.00"


def test_parse_then_format_round_trip():
    assert format_amount(parse_amount("12.5")) == "12.50"
    assert format_amount(parse_amount("0.01")) == "0.01"
