import os
import re
import sqlite3
from datetime import datetime, timezone


LABEL_PATTERN = re.compile(r"^[A-Z0-9]$")
TABLE_PREFIX = "label_"


class LabelDatabase:
    """SQLite database manager that creates a dedicated table for each label."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._path_cache = {}  # {path: set(labels)}
        self._init_database()
        self._load_cache()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_database(self) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with self._connect():
            pass

    @staticmethod
    def sanitize_label(label: str) -> str:
        clean = (label or "").strip().upper()
        if not LABEL_PATTERN.match(clean):
            raise ValueError("Label must be a single English letter (A-Z) or digit (0-9).")
        return clean

    @classmethod
    def _table_name(cls, label: str) -> str:
        return f"{TABLE_PREFIX}{cls.sanitize_label(label)}"

    def _table_exists(self, conn: sqlite3.Connection, table_name: str) -> bool:
        cursor = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        )
        return cursor.fetchone() is not None

    def _ensure_label_table(self, conn: sqlite3.Connection, table_name: str) -> None:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS "{table_name}" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                is_dir INTEGER NOT NULL DEFAULT 0,
                added_at TEXT NOT NULL
            )
            """
        )

    def _load_cache(self) -> None:
        self._path_cache.clear()
        with self._connect() as conn:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE ?",
                (f"{TABLE_PREFIX}%",),
            ).fetchall()

            for (table_name,) in tables:
                label = table_name[len(TABLE_PREFIX):]
                if not LABEL_PATTERN.match(label):
                    continue
                rows = conn.execute(f'SELECT path FROM "{table_name}"').fetchall()
                for (path,) in rows:
                    self._path_cache.setdefault(path, set()).add(label)

    def add_label(self, label: str, paths: list) -> int:
        clean_label = self.sanitize_label(label)
        table_name = self._table_name(clean_label)
        timestamp = datetime.now(timezone.utc).isoformat()
        added_count = 0

        with self._connect() as conn:
            self._ensure_label_table(conn, table_name)
            for path in paths:
                is_dir = 1 if os.path.isdir(path) else 0
                cursor = conn.execute(
                    f'INSERT OR IGNORE INTO "{table_name}" (path, is_dir, added_at) VALUES (?, ?, ?)',
                    (path, is_dir, timestamp),
                )
                if cursor.rowcount > 0:
                    added_count += 1
                self._path_cache.setdefault(path, set()).add(clean_label)

        return added_count

    def remove_label(self, label: str, paths: list) -> int:
        clean_label = self.sanitize_label(label)
        table_name = self._table_name(clean_label)
        removed_count = 0

        with self._connect() as conn:
            if not self._table_exists(conn, table_name):
                return 0

            for path in paths:
                cursor = conn.execute(
                    f'DELETE FROM "{table_name}" WHERE path = ?',
                    (path,),
                )
                if cursor.rowcount > 0:
                    removed_count += 1
                if path in self._path_cache:
                    self._path_cache[path].discard(clean_label)
                    if not self._path_cache[path]:
                        del self._path_cache[path]

            remaining = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
            if remaining == 0:
                conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')

        return removed_count

    def get_labels_for_path(self, path: str) -> list:
        labels = self._path_cache.get(path)
        return sorted(labels) if labels else []

    def get_labels_for_paths(self, paths: list) -> list:
        combined = set()
        for path in paths:
            combined.update(self._path_cache.get(path, ()))
        return sorted(combined)

    def list_all_labels(self) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE ?",
                (f"{TABLE_PREFIX}%",),
            ).fetchall()
        labels = [name[len(TABLE_PREFIX):] for (name,) in rows]
        return sorted(lbl for lbl in labels if LABEL_PATTERN.match(lbl))

    def get_paths_for_label(self, label: str) -> list:
        table_name = self._table_name(label)
        with self._connect() as conn:
            if not self._table_exists(conn, table_name):
                return []
            rows = conn.execute(f'SELECT path FROM "{table_name}" ORDER BY path ASC').fetchall()
        return [row[0] for row in rows]