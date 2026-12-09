"""cli.py 的测试：add 命令的参数解析、校验和输出。"""

import csv
from argparse import Namespace
from datetime import date

import pytest

from ledger.cli import cmd_add, cmd_export, cmd_list, cmd_stats, main
from ledger.errors import LedgerError
from ledger.store import Store


def make_args(**overrides):
    """构造一个模拟 argparse 解析结果的 Namespace。"""
    defaults = dict(
        amount="12.5",
        description="午饭",
        category="其他",
        date=None,
        db=None,
    )
    defaults.update(overrides)
    return Namespace(**defaults)


def test_cmd_add_writes_and_returns_message(tmp_path):
    db = str(tmp_path / "test.db")
    args = make_args(db=db, date="2026-12-01", category="餐饮")

    message = cmd_add(args)

    assert message == "已记录 #1：2026-12-01 餐饮 12.50 元 午饭"
    records = Store(db).list_all()
    assert len(records) == 1
    assert records[0].amount_cents == 1250
    assert records[0].category == "餐饮"


def test_cmd_add_uses_defaults_when_omitted(tmp_path):
    db = str(tmp_path / "test.db")
    args = make_args(db=db, amount="45", description="教材")

    message = cmd_add(args)

    assert message == f"已记录 #1：{date.today().isoformat()} 其他 45.00 元 教材"


def test_cmd_add_rejects_bad_amount(tmp_path):
    db = str(tmp_path / "test.db")
    for bad in ["abc", "0", "-5", "12.345"]:
        with pytest.raises(LedgerError):
            cmd_add(make_args(db=db, amount=bad))


def test_cmd_add_rejects_empty_description(tmp_path):
    db = str(tmp_path / "test.db")
    with pytest.raises(LedgerError, match="说明"):
        cmd_add(make_args(db=db, description="   "))


def test_cmd_add_rejects_bad_date(tmp_path):
    db = str(tmp_path / "test.db")
    for bad in ["2026-02-30", "2026-1-5", "2026-13-01", "abc"]:
        with pytest.raises(LedgerError):
            cmd_add(make_args(db=db, date=bad))


def test_main_success_prints_to_stdout(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    code = main(["--db", db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01"])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == "已记录 #1：2026-12-01 餐饮 12.50 元 午饭"


def test_main_error_prints_to_stderr_and_returns_2(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    code = main(["--db", db, "add", "abc", "午饭"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("错误：")


def test_db_path_from_env(monkeypatch, tmp_path):
    db = str(tmp_path / "env.db")
    monkeypatch.setenv("LEDGER_DB", db)
    code = main(["add", "10", "测试"])
    assert code == 0
    assert len(Store(db).list_all()) == 1


def test_db_flag_overrides_env(monkeypatch, tmp_path):
    env_db = str(tmp_path / "env.db")
    flag_db = str(tmp_path / "flag.db")
    monkeypatch.setenv("LEDGER_DB", env_db)
    code = main(["--db", flag_db, "add", "10", "测试"])
    assert code == 0
    assert len(Store(flag_db).list_all()) == 1
    assert Store(env_db).list_all() == []


def make_list_args(**overrides):
    """构造 list 命令的模拟 argparse 解析结果。"""
    defaults = dict(limit="10", db=None)
    defaults.update(overrides)
    return Namespace(**defaults)


def test_cmd_list_empty_returns_notice(tmp_path):
    db = str(tmp_path / "test.db")
    assert cmd_list(make_list_args(db=db)) == "还没有记录。"


def test_cmd_list_returns_rows_newest_first(tmp_path):
    db = str(tmp_path / "test.db")
    store = Store(db)
    store.add("2026-12-01", "餐饮", 1250, "午饭")
    store.add("2026-12-02", "学习", 4500, "教材")
    store.add("2026-12-01", "餐饮", 800, "奶茶")

    output = cmd_list(make_list_args(db=db))

    lines = output.split("\n")
    assert lines[0] == "编号\t日期\t分类\t金额(元)\t说明"
    # 日期新的在前，同一天后记的（id 大）在前
    assert lines[1] == "2\t2026-12-02\t学习\t45.00\t教材"
    assert lines[2] == "3\t2026-12-01\t餐饮\t8.00\t奶茶"
    assert lines[3] == "1\t2026-12-01\t餐饮\t12.50\t午饭"


def test_cmd_list_respects_limit(tmp_path):
    db = str(tmp_path / "test.db")
    store = Store(db)
    for i in range(1, 4):
        store.add(f"2026-12-0{i}", "其他", 100 * i, f"记录{i}")

    output = cmd_list(make_list_args(db=db, limit="2"))

    lines = output.split("\n")
    assert len(lines) == 3  # 表头 + 2 行
    assert lines[1].startswith("3\t")


def test_cmd_list_rejects_bad_limit(tmp_path):
    db = str(tmp_path / "test.db")
    for bad in ["abc", "0", "-5", "1.5", "²"]:
        with pytest.raises(LedgerError, match="条数"):
            cmd_list(make_list_args(db=db, limit=bad))


def test_main_list_success(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    assert main(["--db", db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01"]) == 0
    capsys.readouterr()  # 清掉 add 的输出

    code = main(["--db", db, "list"])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip().split("\n")[0] == "编号\t日期\t分类\t金额(元)\t说明"
    assert "午饭" in captured.out


def test_main_list_empty_prints_notice(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    code = main(["--db", db, "list"])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == "还没有记录。"


def test_main_list_bad_limit_returns_2(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    code = main(["--db", db, "list", "-n", "abc"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.err.startswith("错误：")


def make_stats_args(**overrides):
    """构造 stats 命令的模拟 argparse 解析结果。"""
    defaults = dict(month=None, db=None)
    defaults.update(overrides)
    return Namespace(**defaults)


def test_cmd_stats_empty_month_returns_notice(tmp_path):
    db = str(tmp_path / "test.db")
    assert cmd_stats(make_stats_args(db=db, month="2026-12")) == "2026-12 没有记录。"


def test_cmd_stats_filters_month_and_sorts_categories(tmp_path):
    db = str(tmp_path / "test.db")
    store = Store(db)
    store.add("2026-12-01", "餐饮", 1250, "午饭")
    store.add("2026-12-02", "餐饮", 800, "奶茶")
    store.add("2026-12-03", "交通", 3000, "公交")
    store.add("2026-12-04", "学习", 1000, "教材")
    store.add("2026-12-05", "娱乐", 1000, "电影")
    store.add("2026-11-30", "餐饮", 9999, "上个月")  # 不应计入

    output = cmd_stats(make_stats_args(db=db, month="2026-12"))

    # 金额相同时“学习”(xué) 应排在“娱乐”(yú) 前，这是拼音序而非码位序。
    assert output.split("\n") == [
        "2026-12 共 5 笔，合计 70.50 元",
        "交通 30.00 元",
        "餐饮 20.50 元",
        "学习 10.00 元",
        "娱乐 10.00 元",
    ]


def test_cmd_stats_defaults_to_current_month(tmp_path):
    db = str(tmp_path / "test.db")
    today = date.today()
    Store(db).add(today.isoformat(), "餐饮", 1250, "午饭")

    output = cmd_stats(make_stats_args(db=db))

    month = today.strftime("%Y-%m")
    assert output == f"{month} 共 1 笔，合计 12.50 元\n餐饮 12.50 元"


def test_cmd_stats_rejects_bad_month(tmp_path):
    db = str(tmp_path / "test.db")
    for bad in ["2026-1", "2026-13", "2026-01-02", "abc", ""]:
        with pytest.raises(LedgerError, match="月份"):
            cmd_stats(make_stats_args(db=db, month=bad))


def test_main_stats_success(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    assert main(["--db", db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01"]) == 0
    capsys.readouterr()  # 清掉 add 的输出

    code = main(["--db", db, "stats", "-m", "2026-12"])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip().split("\n")[0] == "2026-12 共 1 笔，合计 12.50 元"


def test_main_stats_bad_month_returns_2(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    code = main(["--db", db, "stats", "-m", "2026-13"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("错误：")


def make_export_args(**overrides):
    """构造 export 命令的模拟 argparse 解析结果。"""
    defaults = dict(path="out.csv", month=None, db=None)
    defaults.update(overrides)
    return Namespace(**defaults)


def test_cmd_export_writes_oldest_first_and_returns_message(tmp_path):
    db = str(tmp_path / "test.db")
    store = Store(db)
    store.add("2026-12-02", "学习", 4500, "教材")
    store.add("2026-12-01", "餐饮", 1250, "午饭")
    csv_path = tmp_path / "out.csv"

    message = cmd_export(make_export_args(db=db, path=str(csv_path)))

    assert message == f"已导出 2 条记录到 {csv_path}"
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    assert rows[1][0] == "2026-12-01"
    assert rows[2][0] == "2026-12-02"


def test_cmd_export_filters_month(tmp_path):
    db = str(tmp_path / "test.db")
    store = Store(db)
    store.add("2026-12-01", "餐饮", 1250, "午饭")
    store.add("2026-11-30", "餐饮", 800, "奶茶")
    csv_path = tmp_path / "out.csv"

    message = cmd_export(make_export_args(db=db, path=str(csv_path), month="2026-11"))

    assert message == f"已导出 1 条记录到 {csv_path}"
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    assert len(rows) == 2
    assert rows[1][0] == "2026-11-30"


def test_cmd_export_rejects_bad_month(tmp_path):
    db = str(tmp_path / "test.db")
    with pytest.raises(LedgerError, match="月份"):
        cmd_export(make_export_args(db=db, path=str(tmp_path / "out.csv"), month="2026-13"))


def test_cmd_export_rejects_unwritable_path(tmp_path):
    db = str(tmp_path / "test.db")
    bad_path = tmp_path / "不存在的目录" / "out.csv"
    with pytest.raises(LedgerError, match="无法写入文件"):
        cmd_export(make_export_args(db=db, path=str(bad_path)))


def test_main_export_success(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    assert main(["--db", db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01"]) == 0
    capsys.readouterr()  # 清掉 add 的输出
    csv_path = tmp_path / "out.csv"

    code = main(["--db", db, "export", str(csv_path)])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == f"已导出 1 条记录到 {csv_path}"
