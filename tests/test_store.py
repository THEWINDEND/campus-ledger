"""store.py 的测试：建表、插入、查询。"""

from ledger.store import Record, Store


def test_add_and_list_all(tmp_path):
    store = Store(tmp_path / "test.db")
    id1 = store.add("2026-12-01", "餐饮", 1250, "午饭")
    id2 = store.add("2026-12-02", "学习", 4500, "教材")

    assert id1 == 1
    assert id2 == 2

    records = store.list_all()
    assert records == [
        Record(id=2, date="2026-12-02", category="学习", amount_cents=4500, description="教材"),
        Record(id=1, date="2026-12-01", category="餐饮", amount_cents=1250, description="午饭"),
    ]


def test_same_day_orders_latest_insert_first(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add("2026-12-01", "餐饮", 800, "奶茶")
    store.add("2026-12-01", "餐饮", 1200, "晚饭")

    assert [r.id for r in store.list_all()] == [2, 1]


def test_list_all_empty(tmp_path):
    store = Store(tmp_path / "test.db")
    assert store.list_all() == []


def test_records_persist_after_reopen(tmp_path):
    db = tmp_path / "test.db"
    Store(db).add("2026-12-01", "其他", 100, "测试")

    reopened = Store(db)
    assert len(reopened.list_all()) == 1
    assert reopened.list_all()[0].description == "测试"


def test_list_limits_count_and_orders_newest_first(tmp_path):
    store = Store(tmp_path / "test.db")
    store.add("2026-12-01", "餐饮", 800, "奶茶")
    store.add("2026-12-02", "学习", 4500, "教材")
    store.add("2026-12-03", "交通", 300, "地铁")

    records = store.list(2)

    assert [r.id for r in records] == [3, 2]


def test_list_returns_empty(tmp_path):
    store = Store(tmp_path / "test.db")
    assert store.list(10) == []
