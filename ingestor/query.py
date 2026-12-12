"""Query helpers over the packet store. python -m ingestor.query [kind]"""

import json
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).resolve().parent / "stream.db"


def conn(path: str | Path = DB) -> sqlite3.Connection:
    c = sqlite3.connect(str(path))
    c.row_factory = sqlite3.Row
    return c


def latest(kind: str | None = None, n: int = 10, path=DB):
    q = "SELECT * FROM packets"
    args = ()
    if kind:
        q += " WHERE kind=?"
        args = (kind,)
    q += " ORDER BY stream_epoch DESC, seq DESC LIMIT ?"
    args += (n,)
    for r in conn(path).execute(q, args).fetchall():
        yield dict(r) | {"data": json.loads(r["data"])}


def receipts(path=DB):
    return latest("action_receipt", 50, path)


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else None
    for p in latest(kind, int(sys.argv[2]) if len(sys.argv) > 2 else 10):
        print(p["seq"], p["tick"], p["kind"], json.dumps(p["data"])[:200])
