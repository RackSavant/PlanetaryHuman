"""SQLite WAL store for CompanyStreamPacket frames.

PK (stream_epoch, seq) — dedupe on replay/backfill overlap is automatic.
meta KV holds last_seq + current_epoch + counters for reconnect logic.
"""

import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS packets (
  stream_epoch INTEGER NOT NULL,
  seq          INTEGER NOT NULL,
  tick         INTEGER,
  kind         TEXT NOT NULL,
  data         TEXT NOT NULL,
  received_at  REAL NOT NULL,
  PRIMARY KEY (stream_epoch, seq)
);
CREATE INDEX IF NOT EXISTS idx_packets_kind ON packets(kind, tick);
CREATE TABLE IF NOT EXISTS meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS epochs (
  stream_epoch INTEGER PRIMARY KEY,
  opened_tick  INTEGER,
  closed_at    REAL
);
"""


class Store:
    def __init__(self, path: str | Path = "ingestor/stream.db"):
        self.db = sqlite3.connect(str(path))
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def get_meta(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set_meta(self, key: str, value) -> None:
        self.db.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)",
            (key, json.dumps(value)),
        )

    @property
    def epoch(self) -> int:
        v = self.get_meta("stream_epoch", "-1")
        return int(v)

    @property
    def last_seq(self) -> int:
        return int(self.get_meta("last_seq", "-1"))

    def note_epoch(self, epoch: int, tick: int) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO epochs(stream_epoch, opened_tick) VALUES(?,?)",
            (epoch, tick),
        )
        self.set_meta("stream_epoch", str(epoch))
        self.set_meta("last_seq", "-1")

    def insert(self, epoch: int, packet: dict) -> bool:
        """Insert one frame; False if duplicate (stream_epoch, seq)."""
        cur = self.db.execute(
            """INSERT OR IGNORE INTO packets
               (stream_epoch, seq, tick, kind, data, received_at)
               VALUES (?,?,?,?,?,?)""",
            (
                epoch,
                packet["seq"],
                packet.get("tick"),
                packet["kind"],
                json.dumps(packet.get("data", {})),
                time.time(),
            ),
        )
        if cur.rowcount:
            self.set_meta("last_seq", str(packet["seq"]))
        return bool(cur.rowcount)

    def commit(self) -> None:
        self.db.commit()

    def counts(self) -> dict:
        rows = self.db.execute(
            "SELECT kind, COUNT(*) FROM packets GROUP BY kind"
        ).fetchall()
        return dict(rows)
