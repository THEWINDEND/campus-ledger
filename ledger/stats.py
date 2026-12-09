"""统计计算。这里只放纯函数，不访问数据库；取数据交给 store。"""


def sum_by_month(records):
    """按月份汇总总金额（单位：分）。

    入参是 Record 列表，返回 {月份 "YYYY-MM": 该月总金额（分）}。
    没有记录时返回空字典。
    """
    totals = {}
    for record in records:
        month = record.date[:7]
        totals[month] = totals.get(month, 0) + record.amount_cents
    return totals
