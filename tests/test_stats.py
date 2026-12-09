"""stats.py 的测试：按月汇总金额。"""

from ledger.stats import sum_by_month
from ledger.store import Record


def make_record(date, amount_cents, category="餐饮"):
    """构造一条最小化的 Record，方便测试。"""
    return Record(
        id=0,
        date=date,
        category=category,
        amount_cents=amount_cents,
        description="测试",
    )


def test_sum_by_month_empty_returns_empty_dict():
    assert sum_by_month([]) == {}


def test_sum_by_month_single_record():
    records = [make_record("2026-12-01", 1250)]
    assert sum_by_month(records) == {"2026-12": 1250}


def test_sum_by_month_sums_records_in_same_month():
    records = [
        make_record("2026-12-01", 1250),
        make_record("2026-12-15", 800),
        make_record("2026-12-31", 4500),
    ]
    assert sum_by_month(records) == {"2026-12": 6550}


def test_sum_by_month_groups_by_month():
    records = [
        make_record("2026-11-30", 1000),
        make_record("2026-12-01", 1250),
        make_record("2026-12-02", 800),
        make_record("2027-01-01", 300),
    ]
    assert sum_by_month(records) == {
        "2026-11": 1000,
        "2026-12": 2050,
        "2027-01": 300,
    }


def test_sum_by_month_ignores_input_order():
    records = [
        make_record("2026-12-02", 800),
        make_record("2026-11-30", 1000),
        make_record("2026-12-01", 1250),
    ]
    assert sum_by_month(records) == {"2026-12": 2050, "2026-11": 1000}
