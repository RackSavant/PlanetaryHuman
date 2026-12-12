"""Persistent WebSocket ingestor: /ws/company/stream -> SQLite WAL.

Packets keyed by (stream_epoch, seq); hello-epoch resets and stream_lagged
HTTP backfills handled per PROTOCOL_ICD §4.
"""
