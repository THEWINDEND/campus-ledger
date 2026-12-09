"""用户输入有误时抛出的异常。"""


class LedgerError(Exception):
    """所有“用户输入有误”的情况都抛这个异常，由 cli.main() 统一打印。"""
