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


def _pinyin_sort_key(name):
    """分类名按拼音排序用的键。

    GB2312 的一级汉字（编码 0xB0A1–0xD7F9）是按拼音排列的，所以直接比较
    编码字节就能得到近似的拼音序。不在 GB2312 里的字符（生僻字、繁体字、
    表情等）退回 Unicode，并排在所有 GB2312 字符之后。
    """
    keys = []
    for char in name:
        try:
            data = char.encode("gb2312")
        except UnicodeEncodeError:
            keys.append((1, char))
        else:
            keys.append((0, data))
    return keys


def sum_by_category(records):
    """按分类汇总金额（单位：分）。

    入参是 Record 列表，返回 {分类: 该分类总金额（分）}。
    按金额从大到小排序，金额相同时按分类名的拼音排序；没有记录时返回空字典。
    """
    totals = {}
    for record in records:
        totals[record.category] = totals.get(record.category, 0) + record.amount_cents
    ordered = sorted(
        totals.items(),
        key=lambda item: (-item[1], _pinyin_sort_key(item[0])),
    )
    return dict(ordered)
