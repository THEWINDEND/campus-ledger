"""命令行参数解析，只负责解析、校验输入和打印。"""

import argparse
import os
import sys
from datetime import date, datetime

from ledger.errors import LedgerError
from ledger.exporter import write_csv
from ledger.money import format_amount, parse_amount
from ledger.stats import sum_by_category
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


def _parse_month(text):
    """校验月份是合法的 YYYY-MM，返回原文；不合法则抛 LedgerError。"""
    try:
        parsed = datetime.strptime(text, "%Y-%m")
    except (ValueError, TypeError):
        raise LedgerError(f"月份格式不对：{text}")
    # 格式化回去必须和原文完全一致，拒绝 2026-1 这类写法
    if parsed.strftime("%Y-%m") != text:
        raise LedgerError(f"月份格式不对：{text}")
    return text


def _parse_limit(text):
    """校验条数是正整数，返回 int；不合法则抛 LedgerError。"""
    try:
        value = int(text)
    except (ValueError, TypeError):
        raise LedgerError(f"条数必须是正整数：{text}")
    if value <= 0:
        raise LedgerError(f"条数必须是正整数：{text}")
    return value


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

    p_list = sub.add_parser("list", help="看列表")
    p_list.add_argument("-n", "--limit", default="10", help="显示条数（默认 10）")

    p_stats = sub.add_parser("stats", help="按月统计")
    p_stats.add_argument("-m", "--month", help="月份 YYYY-MM（默认本月）")

    p_export = sub.add_parser("export", help="导出 CSV，可以用 Excel 打开")
    p_export.add_argument("path", help="CSV 文件路径")
    p_export.add_argument("-m", "--month", help="月份 YYYY-MM（不填则导出全部）")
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


def cmd_list(args):
    """执行 list：读取最近的 N 条记录，返回要打印的文本。"""
    limit = _parse_limit(args.limit)
    store = Store(args.db)
    records = store.list(limit)
    if not records:
        return "还没有记录。"
    header = ["编号", "日期", "分类", "金额(元)", "说明"]
    lines = ["\t".join(header)]
    for r in records:
        lines.append(
            "\t".join([str(r.id), r.date, r.category, format_amount(r.amount_cents), r.description])
        )
    return "\n".join(lines)


def cmd_stats(args):
    """执行 stats：按月份汇总笔数、总额和各分类金额，返回要打印的文本。"""
    if args.month is not None:
        month = _parse_month(args.month)
    else:
        month = date.today().strftime("%Y-%m")
    store = Store(args.db)
    records = [r for r in store.list_all() if r.date[:7] == month]
    if not records:
        return f"{month} 没有记录。"
    total_cents = sum(r.amount_cents for r in records)
    lines = [f"{month} 共 {len(records)} 笔，合计 {format_amount(total_cents)} 元"]
    for category, cents in sum_by_category(records).items():
        lines.append(f"{category} {format_amount(cents)} 元")
    return "\n".join(lines)


def cmd_export(args):
    """执行 export：按月份筛选记录，按日期从旧到新写入 CSV，返回要打印的文本。"""
    store = Store(args.db)
    records = sorted(store.list_all(), key=lambda r: (r.date, r.id))
    if args.month is not None:
        month = _parse_month(args.month)
        records = [r for r in records if r.date[:7] == month]
    try:
        count = write_csv(records, args.path)
    except OSError as error:
        raise LedgerError(f"无法写入文件 {args.path}：{error.strerror}") from None
    return f"已导出 {count} 条记录到 {args.path}"


def main(argv=None):
    """入口：解析参数、分发到子命令，统一处理错误并返回退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    args.db = _resolve_db_path(args.db)
    try:
        if args.command == "add":
            message = cmd_add(args)
        elif args.command == "list":
            message = cmd_list(args)
        elif args.command == "stats":
            message = cmd_stats(args)
        elif args.command == "export":
            message = cmd_export(args)
        else:
            raise LedgerError(f"未知命令：{args.command}")
        print(message)
        return 0
    except LedgerError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2
