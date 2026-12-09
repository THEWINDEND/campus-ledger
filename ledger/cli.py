"""命令行参数解析，只负责解析、校验输入和打印。"""

import argparse
import os
import sys
from datetime import date, datetime

from ledger.errors import LedgerError
from ledger.money import format_amount, parse_amount
from ledger.store import Store


def _parse_date(text):
    """校验日期，返回合法的 YYYY-MM-DD 字符串；不合法则抛 LedgerError。"""
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise LedgerError(f"日期格式不对：{text}")
    # 格式化回去必须和原文完全一致，拒绝 2026-1-5 这类写法
    if parsed.strftime("%Y-%m-%d") != text:
        raise LedgerError(f"日期格式不对：{text}")
    return text


def _resolve_db_path(db_arg):
    """确定数据库文件路径：--db 优先，其次 LEDGER_DB，最后默认 ledger.db。"""
    if db_arg:
        return db_arg
    return os.environ.get("LEDGER_DB", "ledger.db")


def build_parser():
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(prog="ledger", description="校园记账本")
    parser.add_argument("--db", help="数据库文件路径（默认当前目录下的 ledger.db）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="记一笔")
    p_add.add_argument("amount", help="金额（元）")
    p_add.add_argument("description", help="说明")
    p_add.add_argument("-c", "--category", default="其他", help="分类（默认“其他”）")
    p_add.add_argument("-d", "--date", help="日期 YYYY-MM-DD（默认今天）")
    return parser


def cmd_add(args):
    """执行 add：校验输入、写入数据库，返回要打印的提示文本。"""
    amount_cents = parse_amount(args.amount)
    if not args.description.strip():
        raise LedgerError("说明不能为空")
    if args.date:
        record_date = _parse_date(args.date)
    else:
        record_date = date.today().isoformat()
    store = Store(args.db)
    record_id = store.add(record_date, args.category, amount_cents, args.description)
    return (
        f"已记录 #{record_id}：{record_date} {args.category} "
        f"{format_amount(amount_cents)} 元 {args.description}"
    )


def main(argv=None):
    """入口：解析参数、分发到子命令，统一处理错误并返回退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    args.db = _resolve_db_path(args.db)
    try:
        if args.command != "add":
            raise LedgerError(f"未知命令：{args.command}")
        message = cmd_add(args)
        print(message)
        return 0
    except LedgerError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2
