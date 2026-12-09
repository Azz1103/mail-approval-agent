"""The business database contains known materials and the simulation outbox."""

from contextlib import closing
from pathlib import Path
import sqlite3


class Storage:
    def __init__(self, path: Path):
        self.path = path
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS materials (
                    case_id TEXT NOT NULL,
                    item TEXT NOT NULL,
                    PRIMARY KEY (case_id, item)
                );
                CREATE TABLE IF NOT EXISTS outbox (
                    task_id TEXT PRIMARY KEY,
                    message_id TEXT NOT NULL,
                    draft TEXT NOT NULL
                );
            """)
            connection.execute(
                "INSERT OR IGNORE INTO materials VALUES (?, ?)",
                ("HP-1042", "设备型号"),
            )

    def find_materials(self, case_id: str) -> list[str]:
        with closing(sqlite3.connect(self.path)) as connection:
            rows = connection.execute(
                "SELECT item FROM materials WHERE case_id = ? ORDER BY item",
                (case_id,),
            ).fetchall()
        return [row[0] for row in rows]

    def record_send(self, task_id: str, message_id: str, draft: str) -> None:
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(
                """
                INSERT INTO outbox (task_id, message_id, draft) VALUES (?, ?, ?)
                ON CONFLICT(task_id) DO NOTHING
                """,
                (task_id, message_id, draft),
            )

    def count_sends(self, task_id: str) -> int:
        with closing(sqlite3.connect(self.path)) as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM outbox WHERE task_id = ?", (task_id,)
            ).fetchone()
        return row[0]
