"""cli.py 的测试：add 命令的参数解析、校验和输出。"""

from argparse import Namespace
from datetime import date

import pytest

from ledger.cli import cmd_add, main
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
