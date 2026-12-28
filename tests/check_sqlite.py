#!/usr/bin/env python3
"""Test the real CLI on synthetic SQLite archives, including uncheckpointed WAL data."""
from contextlib import closing, ExitStack
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
import tempfile

build = runpy.run_path(str(Path(__file__).parent / "fixtures" / "sqlite" / "build.py"))["create"]


def fingerprints(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).digest() for p in root.rglob("*") if p.is_file()}


def verify(binary):
    with tempfile.TemporaryDirectory(prefix="vibe-wrapped-db-") as temp:
        base = Path(temp)
        fixture = base / "synthetic home with spaces"
        scratch = base / "tmp"
        scratch.mkdir()
        build(fixture)
        paths = [fixture / "opencode/opencode.db", fixture / "cursor_grok/globalStorage/state.vscdb"]
        def scan(label, expected, turns):
            before = fingerprints(fixture)
            report = base / (label + ".html")
            result = subprocess.run(
                [str(binary), "--root", str(fixture), "--year", "2026", "--no-llm", "--json", "--out", str(report)],
                cwd=base, capture_output=True, text=True, check=True,
                env={**os.environ, "HOME": str(base), "TMPDIR": str(scratch), "XDG_DATA_HOME": str(base), "XDG_CONFIG_HOME": str(base)},
            )
            data = json.loads(result.stdout)
            tokens = data["tokens"]
            assert [tokens[k] for k in ["input", "output", "cache_read", "cache_write", "total"]] == expected, (label, tokens)
            assert data["turns"] == turns, (label, data["turns"])
            for value in [result.stdout, result.stderr, report.read_text()]:
                assert "PRIVATE-SENTINEL-DO-NOT-EXPORT" not in value
            assert before == fingerprints(fixture), f"{label}: changed a DB or its sidecars"
            assert not list(scratch.iterdir()), f"{label}: temp snapshot left behind"
        baseline = [637, 115, 55, 8, 815]
        scan("rollback", baseline, 3)
        for path in paths:
            with closing(sqlite3.connect(path)) as db:
                assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        assert all(not Path(str(p) + "-wal").exists() for p in paths)
        scan("closed-wal-mode", baseline, 3)
        with ExitStack() as stack:
            db, cursor = [stack.enter_context(closing(sqlite3.connect(p))) for p in paths]
            for connection in [db, cursor]:
                connection.execute("PRAGMA wal_autocheckpoint=0")
            db.execute("INSERT INTO message VALUES ('live','s1',1770000005000,?)", (json.dumps({"role":"assistant","modelID":"gpt-4o","tokens":{"input":11,"output":4}}),))
            cursor.execute("INSERT INTO cursorDiskKV VALUES ('bubbleId:c2:b3',?)", (json.dumps({"type":2,"createdAt":"2026-11-01T00:00:00Z","tokenCount":{"inputTokens":9,"outputTokens":2}}),))
            db.commit()
            cursor.commit()
            assert all(Path(str(p) + "-wal").stat().st_size > 32 for p in paths)
            scan("live-wal", [657, 121, 55, 8, 841], 5)
    print("SQLite checks passed: rollback, closed WAL and live WAL (uncheckpointed rows), privacy and source integrity.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 tests/check_sqlite.py ./agent-wrapped")
    verify(Path(sys.argv[1]).resolve())
