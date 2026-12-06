"""Experiment log: one JSON line per tuning round (experiments/log.jsonl in the user data folder)."""
import json
import time

from . import userdata


def read(limit=10, log=None):
    """Most recent rounds, newest last."""
    log = log or userdata.log_path()
    if limit <= 0 or not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()][-limit:]


def append(log=None, **fields):
    """Append a round and return its id (max existing id + 1)."""
    log = log or userdata.log_path()
    log.parent.mkdir(parents=True, exist_ok=True)
    entries = read(10**9, log)
    entry = {"id": max((e["id"] for e in entries), default=0) + 1, "date": time.strftime("%Y-%m-%d %H:%M"), **fields}
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry["id"]
