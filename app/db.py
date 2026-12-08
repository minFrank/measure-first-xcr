"""db.py — SQLite 过程态库（E5 已批：一期建全部表、零写入；写入自二期 /api/work/* 起）。

事实源永远在文件；本库只存操作性数据（任务/进度/闸门/偏好），gitignore。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS episode_state (
  episode      TEXT PRIMARY KEY,
  phase        TEXT NOT NULL DEFAULT 'idle',
  criteria_ref TEXT DEFAULT '',
  status_note  TEXT DEFAULT '',
  updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS run_task (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  episode    TEXT NOT NULL,
  engine     TEXT NOT NULL,
  sample_set TEXT DEFAULT '',
  state      TEXT NOT NULL DEFAULT 'queued',
  attempts   INTEGER DEFAULT 0,
  progress   TEXT DEFAULT '{}',
  log_path   TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_task_ep ON run_task(episode, state);
CREATE TABLE IF NOT EXISTS run_record (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id     INTEGER REFERENCES run_task(id),
  episode     TEXT NOT NULL,
  engine      TEXT NOT NULL,
  started_at  TEXT,
  finished_at TEXT,
  wall_s      REAL,
  cells_total INTEGER,
  cells_ok    INTEGER,
  exit_code   INTEGER,
  note        TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS gate_record (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  episode    TEXT NOT NULL,
  gate_name  TEXT NOT NULL,
  decision   TEXT NOT NULL,
  operator   TEXT NOT NULL,
  comment    TEXT DEFAULT '',
  decided_at TEXT NOT NULL,
  UNIQUE(episode, gate_name)
);
CREATE TABLE IF NOT EXISTS app_setting (
  key        TEXT PRIMARY KEY,
  value      TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingest_batch (          -- 入库批次（v1.3 · W4 可整批回滚）
  batch_id   TEXT PRIMARY KEY,
  pipeline   TEXT NOT NULL,                        -- upload | import | generate
  note       TEXT DEFAULT '',
  state      TEXT NOT NULL DEFAULT 'active',       -- active | rolled_back
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (             -- 写操作审计（v1.3 · W3）
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  action     TEXT NOT NULL,                        -- ingest | rollback
  batch_id   TEXT NOT NULL,
  sample_ids TEXT NOT NULL,                        -- JSON 数组
  detail     TEXT DEFAULT '{}',
  created_at TEXT NOT NULL
);
"""


def db_path():
    """platform.db location (single source for path resolution)."""
    import os as _os
    from pathlib import Path as _P
    return _P(_os.environ.get("OCR_PLATFORM_DB", str(_P(__file__).resolve().parent.parent / "data" / "platform.db")))


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.executescript(SCHEMA)
    con.execute(
        "INSERT OR IGNORE INTO schema_meta(key, value) VALUES('schema_version', '1')"
    )
    con.commit()
    return con
