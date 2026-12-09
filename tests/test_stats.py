"""stats.py 的测试：按月、按分类汇总金额。"""

from ledger.stats import sum_by_category, sum_by_month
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


def test_sum_by_category_empty_returns_empty_dict():
    # 空月份（没有记录）返回空字典
    assert sum_by_category([]) == {}


def test_sum_by_category_sums_each_category():
    records = [
        make_record("2026-12-01", 1250, category="餐饮"),
        make_record("2026-12-02", 800, category="餐饮"),
        make_record("2026-12-03", 3000, category="交通"),
        make_record("2026-12-04", 4500, category="学习"),
    ]
    assert sum_by_category(records) == {
        "学习": 4500,
        "交通": 3000,
        "餐饮": 2050,
    }


def test_sum_by_category_sorted_by_amount_desc_then_name():
    # 金额从大到小；金额相同时按分类名排序（“交通” < “娱乐”）
    records = [
        make_record("2026-12-01", 3000, category="交通"),
        make_record("2026-12-02", 1000, category="学习"),
        make_record("2026-12-03", 2000, category="餐饮"),
        make_record("2026-12-04", 3000, category="娱乐"),
    ]
    result = sum_by_category(records)
    assert list(result.items()) == [
        ("交通", 3000),
        ("娱乐", 3000),
        ("餐饮", 2000),
        ("学习", 1000),
    ]


def test_sum_by_category_ties_sorted_by_pinyin():
    # “阿”(a) 的 Unicode 码位比“波”(bo) 大，但拼音序里“阿”在前，
    # 用这个例子确认排序不是按码位。
    records = [
        make_record("2026-12-01", 1000, category="波"),
        make_record("2026-12-02", 1000, category="阿"),
    ]
    assert list(sum_by_category(records).items()) == [("阿", 1000), ("波", 1000)]
