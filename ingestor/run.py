"""Live ingestor loop. Run: python -m ingestor.run

State machine per PROTOCOL_ICD §4:
  mint wst ticket -> connect wss://.../ws/company/stream?ticket=..&after_seq=..
  -> hello frame (epoch/gap checks) -> store packets -> stream_lagged ->
  HTTP backfill loop -> reconnect with 0.5/1/2/5s backoff + fresh ticket.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import websockets
from dotenv import load_dotenv

from ingestor.db import Store
from swarm.client import Client, ws_base

BACKOFF = (0.5, 1.0, 2.0, 5.0)
DB_PATH = Path(__file__).resolve().parent / "stream.db"


def backfill(cli: Client, store: Store) -> int:
    """Pull ring-buffer pages until has_more=false. Returns packets stored."""
    n = 0
    after = max(store.last_seq, 0)
    while True:
        page = cli.stream_backfill(after_seq=after, limit=1000)
        epoch = page.get("stream_epoch", store.epoch)
        for pkt in page.get("packets", []):
            store.insert(epoch, pkt)
            n += 1
            after = max(after, pkt["seq"])
        store.commit()
        if not page.get("has_more"):
            return n


def handle_hello(store: Store, hello: dict) -> None:
    epoch = hello["stream_epoch"]
    latest = hello["latest_seq"]
    if epoch != store.epoch or latest < store.last_seq:
        print(f"[ingestor] epoch change {store.epoch} -> {epoch}; resetting last_seq")
        store.note_epoch(epoch, hello.get("current_tick", 0))
    else:
        store.set_meta("stream_epoch", str(epoch))
    if hello.get("buffer_evicted_before_seq") is not None:
        print(
            f"[ingestor] WARNING gap: seq {store.last_seq}.."
            f"{hello['buffer_evicted_before_seq']} evicted server-side"
        )
    store.commit()


async def consume(cli: Client, store: Store) -> None:
    ticket = cli.ws_ticket()
    after = max(store.last_seq, 0)
    url = f"{ws_base(cli.base)}/ws/company/stream?ticket={ticket}&after_seq={after}"
    async with websockets.connect(url, ping_interval=20, max_queue=500) as ws:
        async for raw in ws:
            frame = json.loads(raw)
            kind = frame.get("kind")
            if kind == "hello":
                handle_hello(store, frame)
                print(f"[ingestor] hello epoch={frame['stream_epoch']} "
                      f"latest_seq={frame['latest_seq']}")
                continue
            if kind == "stream_lagged":
                print(f"[ingestor] lagged, skipped={frame.get('skipped')} — backfilling")
                backfill(cli, store)
                continue
            store.insert(store.epoch, frame)
            store.commit()


async def main() -> None:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    cli = Client()
    store = Store(DB_PATH)
    attempt = 0
    while True:
        try:
            await consume(cli, store)
            attempt = 0
        except (websockets.WebSocketException, OSError) as e:
            wait = BACKOFF[min(attempt, len(BACKOFF) - 1)]
            print(f"[ingestor] disconnected ({e}); retry in {wait}s")
            await asyncio.sleep(wait)
            attempt += 1


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
