"""所有数据库读写。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass

_SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    description TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class Record:
    """一条账目记录。"""

    id: int
    date: str
    category: str
    amount_cents: int
    description: str


class Store:
    """对 ledger 数据库的读写封装。"""

    def __init__(self, db_path):
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """建表（幂等）。"""
        with closing(self._connect()) as conn:
            conn.execute(_SCHEMA)
            conn.commit()

    def add(self, date, category, amount_cents, description):
        """插入一条记录，返回它的自增 id。"""
        with closing(self._connect()) as conn:
            cur = conn.execute(
                "INSERT INTO records (date, category, amount_cents, description)"
                " VALUES (?, ?, ?, ?)",
                (date, category, amount_cents, description),
            )
            conn.commit()
            return cur.lastrowid

    def list_all(self):
        """返回全部记录，按日期从新到旧、同一天按插入先后倒序。"""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, date, category, amount_cents, description"
                " FROM records ORDER BY date DESC, id DESC"
            ).fetchall()
        return [
            Record(
                id=row["id"],
                date=row["date"],
                category=row["category"],
                amount_cents=row["amount_cents"],
                description=row["description"],
            )
            for row in rows
        ]
