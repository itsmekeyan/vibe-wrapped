"""Generate small synthetic native DBs in an EMPTY output directory (never read user logs)."""
import argparse
import json
from pathlib import Path
import sqlite3


def create(root):
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("output directory must be empty")
    oc = root / "opencode" / "opencode.db"
    oc.parent.mkdir()
    with sqlite3.connect(oc) as db:
        db.execute("CREATE TABLE message(id TEXT PRIMARY KEY, session_id TEXT, time_created INTEGER, data TEXT)")
        db.execute("CREATE TABLE session_message(id TEXT PRIMARY KEY, session_id TEXT, type TEXT, seq INTEGER, time_created INTEGER, time_updated INTEGER, data TEXT)")
        db.execute("CREATE TABLE credential(id TEXT, data TEXT)")
        db.execute("INSERT INTO credential VALUES ('synthetic','PRIVATE-SENTINEL-DO-NOT-EXPORT')")
        stamp = 1770000000000
        v1 = {"role": "assistant", "modelID": "gpt-4o", "tokens": {"input": 145, "output": 26, "reasoning": 4, "cache": {"read": 35, "write": 3}}}
        db.execute("INSERT INTO message VALUES (?,?,?,?)", ("m1", "s1", stamp, json.dumps(v1)))
        db.execute("INSERT INTO message VALUES ('broken','s1',1,'not json')")
        v2 = {"model": {"id": "gpt-4o"}, "tokens": {"input": 80, "output": 17, "reasoning": 2, "cache": {"read": 20, "write": 5}}}
        db.execute("INSERT INTO session_message VALUES (?,?,?,?,?,?,?)", ("m2", "s1", "assistant", 2, stamp + 3000, stamp + 3500, json.dumps(v2)))
        db.execute("INSERT INTO session_message VALUES (?,?,?,?,?,?,?)", ("m3", "s1", "user", 3, stamp + 4000, stamp + 4500, json.dumps({"text": "PRIVATE-SENTINEL-DO-NOT-EXPORT"})))
    cursor = root / "cursor_grok" / "globalStorage" / "state.vscdb"
    cursor.parent.mkdir(parents=True)
    with sqlite3.connect(cursor) as db:
        db.execute("CREATE TABLE cursorDiskKV(key TEXT PRIMARY KEY,value TEXT)")
        good = {"type": 2, "createdAt": "2026-06-01T13:12:05Z", "modelInfo": {"modelName": "claude-sonnet-4-5"}, "tokenCount": {"inputTokens": 412, "outputTokens": 66}, "text": "PRIVATE-SENTINEL-DO-NOT-EXPORT"}
        db.execute("INSERT INTO cursorDiskKV VALUES (?,?)", ("bubbleId:c1:b1", json.dumps(good)))
        good["tokenCount"] = {"inputTokens": 0, "outputTokens": 0}
        db.execute("INSERT INTO cursorDiskKV VALUES (?,?)", ("bubbleId:c1:b2", json.dumps(good)))
        db.execute("INSERT INTO cursorDiskKV VALUES ('other','PRIVATE-SENTINEL-DO-NOT-EXPORT')")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    create(parser.parse_args().output)
