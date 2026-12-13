import os
import re
import sqlite3
from datetime import datetime, timezone

VALID_LABEL_RE = re.compile(r"^[A-Z0-9]$")


class LabelDatabase:
    """SQLite database manager storing one table per label (e.g., label_V)."""

    def __init__(self, db_path=None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(base_dir, "labelmap.db")
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=5.0)

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")

    @staticmethod
    def normalize_label(label):
        normalized = str(label).strip().upper()
        if not VALID_LABEL_RE.match(normalized):
            raise ValueError(f"Invalid label '{label}'. Must be a single A-Z or 0-9 character.")
        return normalized

    @classmethod
    def _table_name(cls, label):
        return f"label_{cls.normalize_label(label)}"

    def _table_exists(self, conn, table_name):
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1;",
            (table_name,),
        ).fetchone()
        return row is not None

    def ensure_label_table(self, conn, label):
        table = self._table_name(label)
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {table} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                is_dir INTEGER NOT NULL DEFAULT 0,
                added_at TEXT NOT NULL
            );
            """
        )
        return table

    def add_label(self, label, paths):
        """Add a label to one or more file/folder paths."""
        now = datetime.now(timezone.utc).isoformat()
        added = 0
        with self._connect() as conn:
            table = self.ensure_label_table(conn, label)
            for raw_path in paths:
                abs_path = os.path.abspath(raw_path)
                is_dir = 1 if os.path.isdir(abs_path) else 0
                cur = conn.execute(
                    f"INSERT OR IGNORE INTO {table} (path, is_dir, added_at) VALUES (?, ?, ?);",
                    (abs_path, is_dir, now),
                )
                added += cur.rowcount
            conn.commit()
        return added

    def remove_label(self, label, paths):
        """Remove a label from one or more file/folder paths."""
        table = self._table_name(label)
        removed = 0
        with self._connect() as conn:
            if not self._table_exists(conn, table):
                return 0
            for raw_path in paths:
                abs_path = os.path.abspath(raw_path)
                cur = conn.execute(f"DELETE FROM {table} WHERE path = ?;", (abs_path,))
                removed += cur.rowcount

            # Clean up empty label tables
            remaining = conn.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0]
            if remaining == 0:
                conn.execute(f"DROP TABLE IF EXISTS {table};")
            conn.commit()
        return removed

    def get_all_labels(self):
        """Return a sorted list of all active label keys."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'label_%' ORDER BY name;"
            ).fetchall()
        return [name[len("label_"):] for (name,) in rows if len(name) == len("label_") + 1]

    def get_labels_for_path(self, path):
        """Return a sorted list of labels assigned to the given path."""
        abs_path = os.path.abspath(path)
        labels = []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'label_%' ORDER BY name;"
            ).fetchall()
            for (table,) in rows:
                found = conn.execute(
                    f"SELECT 1 FROM {table} WHERE path = ? LIMIT 1;",
                    (abs_path,),
                ).fetchone()
                if found:
                    labels.append(table[len("label_"):])
        return labels

    def get_paths_for_label(self, label):
        """Return all stored paths for a specific label."""
        table = self._table_name(label)
        with self._connect() as conn:
            if not self._table_exists(conn, table):
                return []
            rows = conn.execute(f"SELECT path FROM {table} ORDER BY path;").fetchall()
        return [r[0] for r in rows]