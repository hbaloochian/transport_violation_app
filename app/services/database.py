from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from typing import Any

class Database:
    def __init__(self, path: str = "transport_app.sqlite3"):
        self.path = path
        self._init()

    def _connect(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        return con

    def _init(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True) if str(Path(self.path).parent) != "." else None
        with self._connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
            con.execute("""CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL, inquiry_type TEXT NOT NULL,
                plate TEXT, national_id TEXT, violation_type TEXT NOT NULL,
                latitude REAL, longitude REAL, officer_report TEXT,
                plate_image TEXT, photo1 TEXT, photo2 TEXT, audio_path TEXT,
                status TEXT NOT NULL DEFAULT 'pending', payload TEXT NOT NULL)""")
            con.execute("""CREATE TABLE IF NOT EXISTS inquiry_cache (
                cache_key TEXT PRIMARY KEY, response TEXT NOT NULL, saved_at TEXT NOT NULL)""")

    def get_setting(self, key: str, default: Any = None):
        with self._connect() as con:
            row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return json.loads(row["value"]) if row else default

    def set_setting(self, key: str, value: Any):
        with self._connect() as con:
            con.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, json.dumps(value, ensure_ascii=False)))

    def save_violation(self, payload: dict) -> int:
        fields = ("created_at","inquiry_type","plate","national_id","violation_type",
                  "latitude","longitude","officer_report","plate_image","photo1","photo2","audio_path")
        values = [payload.get(k) for k in fields]
        with self._connect() as con:
            cur = con.execute(
                f"INSERT INTO violations({','.join(fields)},status,payload) "
                f"VALUES({','.join('?' for _ in fields)},'pending',?)",
                values + [json.dumps(payload, ensure_ascii=False)])
            return int(cur.lastrowid)

    def list_violations(self, limit: int = 200):
        with self._connect() as con:
            rows = con.execute("SELECT * FROM violations ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def pending_violations(self, limit: int = 50):
        with self._connect() as con:
            rows = con.execute("SELECT * FROM violations WHERE status='pending' ORDER BY id LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def mark_synced(self, violation_id: int):
        with self._connect() as con:
            con.execute("UPDATE violations SET status='synced' WHERE id=?", (violation_id,))
