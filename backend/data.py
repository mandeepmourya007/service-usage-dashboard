"""Load and normalize service usage records from the configured JSON file."""

from __future__ import annotations

import json
import os
from pathlib import Path
import hashlib
import sqlite3
import tempfile
import threading

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "service-usage.json"


class UsageRepository:
    """Repository pattern: isolate storage access from dashboard calculations."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.environ.get("USAGE_DATA_PATH", DEFAULT_DATA_PATH))
        self._cache_dir = tempfile.TemporaryDirectory(prefix="service-usage-cache-")
        self._cache_path = Path(self._cache_dir.name) / "usage.sqlite3"
        self._cache_signature = None
        self._cache_lock = threading.Lock()

    def iter_records(self, chunk_size: int = 64 * 1024):
        """Yield cached records; rebuild with bounded memory when the file changes."""
        self._ensure_cache(chunk_size)
        database = sqlite3.connect(self._cache_path)
        try:
            for (payload,) in database.execute("SELECT payload FROM usage"):
                yield json.loads(payload)
        finally:
            database.close()

    def _ensure_cache(self, chunk_size: int) -> None:
        stat = self.path.stat()
        signature = (stat.st_mtime_ns, stat.st_size)
        with self._cache_lock:
            database = sqlite3.connect(self._cache_path)
            try:
                database.execute("CREATE TABLE IF NOT EXISTS usage (fingerprint BLOB PRIMARY KEY, payload TEXT NOT NULL)")
                if signature == self._cache_signature:
                    return
                database.execute("DELETE FROM usage")
                for record in iter_json_array(self.path, chunk_size):
                    cleaned = normalize_record(record)
                    if cleaned is None:
                        continue
                    payload = json.dumps(cleaned, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                    fingerprint = hashlib.sha256(payload.encode("utf-8")).digest()
                    database.execute("INSERT OR IGNORE INTO usage VALUES (?, ?)", (fingerprint, payload))
                database.commit()
                self._cache_signature = signature
            except Exception:
                database.rollback()
                raise
            finally:
                database.close()


def iter_json_array(path: str | Path, chunk_size: int = 64 * 1024):
    """Incrementally decode a top-level JSON array using bounded input reads."""
    decoder = json.JSONDecoder()
    with Path(path).open("r", encoding="utf-8") as source:
        buffer = ""
        position = 0
        eof = False
        started = False
        expecting_value = True
        while True:
            while position >= len(buffer) and not eof:
                buffer = ""
                position = 0
                chunk = source.read(chunk_size)
                if chunk == "":
                    eof = True
                else:
                    buffer = chunk
            while position < len(buffer) and buffer[position].isspace():
                position += 1
            if not started:
                if position >= len(buffer):
                    if eof:
                        raise ValueError("Usage data is empty")
                    continue
                if buffer[position] != "[":
                    raise ValueError("Usage data must be a JSON array")
                position += 1
                started = True
                continue
            while position >= len(buffer) and not eof:
                chunk = source.read(chunk_size)
                if chunk == "":
                    eof = True
                else:
                    buffer = buffer[position:] + chunk
                    position = 0
            while position < len(buffer) and buffer[position].isspace():
                position += 1
            if position < len(buffer) and buffer[position] == "]":
                return
            if not expecting_value:
                if position >= len(buffer):
                    raise ValueError("Unexpected end of JSON array")
                if buffer[position] != ",":
                    raise ValueError("Expected comma between usage records")
                position += 1
                expecting_value = True
                continue
            try:
                record, end = decoder.raw_decode(buffer, position)
            except json.JSONDecodeError:
                if eof:
                    raise
                chunk = source.read(chunk_size)
                if chunk == "":
                    eof = True
                buffer = buffer[position:] + chunk
                position = 0
                continue
            yield record
            position = end
            expecting_value = False


def normalize_records(records: list[dict]) -> list[dict]:
    """Normalize service keys, discard exact duplicates, and mark invalid values."""
    cleaned = []
    seen = set()
    for original in records:
        record = normalize_record(original)
        if record is None:
            continue
        signature = tuple(sorted((key, repr(value)) for key, value in record.items()))
        if signature in seen:
            continue
        seen.add(signature)
        cleaned.append(record)
    return cleaned


def normalize_record(original: object) -> dict | None:
    if not isinstance(original, dict):
        return None
    record = dict(original)
    name = str(record.get("service", "")).strip().lower()
    if not name or not record.get("date"):
        return None
    record["service"] = name
    record["p95_ms"] = record.get("p95_ms") if _nonnegative_number(record.get("p95_ms")) else None
    record["cost_usd"] = record.get("cost_usd") if _nonnegative_number(record.get("cost_usd")) else 0
    for metric in ("requests", "errors"):
        value = record.get(metric)
        record[metric] = value if _nonnegative_number(value) else 0
    return record


def _nonnegative_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
