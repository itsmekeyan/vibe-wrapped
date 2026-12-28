#!/usr/bin/env python3
"""Run the compiled CLI against synthetic files and fake providers; never use real logs."""
import errno
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
BINARY = Path(sys.argv[1] if len(sys.argv) == 2 else "./agent-wrapped").resolve(strict=True)
MOCK = {
    "archetype_title": "Fixture narrator", "archetype_tagline": "A local rehearsal.",
    "year_story": "A synthetic year. The counts add up. No external calls occurred.",
    "fun_roasts": ["One", "Two", "Three"], "next_year_tips": ["Four", "Five", "Six"],
}


def digest_tree(root):
    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file()}


def interactive(args, env, cwd, choice):
    master, slave = pty.openpty()
    proc = subprocess.Popen(args, cwd=cwd, env=env, stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    output = bytearray()
    answered = False
    try:
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            if select.select([master], [], [], 0.2)[0]:
                try:
                    chunk = os.read(master, 8192)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not chunk:
                    break
                output.extend(chunk)
                if not answered and b"Choose 1, 2 or 3" in output:
                    os.write(master, (choice + "\n").encode("ascii"))
                    answered = True
            elif proc.poll() is not None:
                break
        assert proc.wait(timeout=2) == 0 and answered, output.decode(errors="replace")
    finally:
        os.close(master)
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        home, mocks, data = work / "home", work / "bin", work / "logs"
        home.mkdir()
        mocks.mkdir()
        shutil.copytree(HERE / "fixtures", data)
        marker, calls = "PRIVATE_SENTINEL_6D28", work / "calls.jsonl"
        line = {
            "type": "assistant", "sessionId": marker, "cwd": "/tmp/" + marker,
            "requestId": "req-" + marker, "timestamp": "2026-12-01T15:00:00Z",
            "message": {"role": "assistant", "id": "msg-" + marker, "model": "gpt-" + marker,
                        "content": [{"type": "text", "text": marker}],
                        "usage": {"input_tokens": 157, "output_tokens": 13}},
        }
        (data / "claude" / "secret-fixture.jsonl").write_text(json.dumps(line) + "\n")
        expected_sources = digest_tree(data)
        for provider in ("claude", "codex"):
            mock = mocks / provider
            mock.write_text(
                f"#!{sys.executable}\nimport json, sys, os\n"
                f"with open({str(calls)!r}, 'a') as out: "
                "out.write(json.dumps({'argv':sys.argv,'cwd':os.getcwd()})+'\\n')\n"
                f"print({json.dumps(MOCK)!r})\n"
            )
            mock.chmod(0o755)
        opened = work / "opened"
        for name in ("open", "xdg-open"):
            opener = mocks / name
            opener.write_text(f"#!{sys.executable}\nimport pathlib,sys\n"
                              f"pathlib.Path({str(opened)!r}).write_text(sys.argv[1])\n")
            opener.chmod(0o755)
        env = {"HOME": str(home), "PATH": f"{mocks}:/usr/bin:/bin",
               "TMPDIR": str(work), "LANG": "C.UTF-8"}
        def args(name, *extra):
            return [str(BINARY), "--year", "2026", "--root", str(data),
                    "--out", str(work / (name + ".html")), *extra]
        def run(name, *extra):
            return subprocess.run(args(name, *extra), env=env, cwd=work, capture_output=True,
                                  text=True, timeout=25, check=False)
        result = run("plain", "--json", "--open")
        assert result.returncode == 0, result.stderr
        plain = json.loads(result.stdout)
        assert not calls.exists()
        assert Path(opened.read_text()) == work / "plain.html"
        assert len(plain["scan_summary"]) == 7 and all(x["events_parsed"] for x in plain["scan_summary"])
        assert plain["turns"] and plain["tokens"]["total"] == sum(
            plain["tokens"][k] for k in ("input", "output", "cache_read", "cache_write"))
        assert marker not in result.stdout and marker not in (work / "plain.html").read_text()
        assert (work / "plain.html").stat().st_mode & 0o077 == 0
        assert run("plain").returncode == 2
        assert run("plain", "--force", "--no-llm").returncode == 0
        assert run("overlap", "--path", f"pi={data / 'omp'}").returncode == 2
        assert run("bad", "--year", "yesterday").returncode == 2
        assert run("source", "--force", "--json", str(next((data / "gemini").rglob("*.json")))).returncode == 2
        (work / "linked").symlink_to(data / "claude", target_is_directory=True)
        assert run("linked/report", "--force").returncode == 2
        assert not (data / "claude" / "report.html").exists()
        (work / "unsafe.html").symlink_to(work / "plain.html")
        assert run("unsafe", "--force").returncode == 2
        for name, choice in (("claude", "1"), ("codex", "2"), ("skip", "3")):
            out = work / (name + ".json")
            interactive(args(name, "--json", str(out)), env, work, choice)
            report = json.loads(out.read_text())
            assert report["tokens"] == plain["tokens"]
            assert (report["story"]["archetype_title"] == MOCK["archetype_title"]) == (name != "skip")
            assert marker not in out.read_text()
        log = [json.loads(s) for s in calls.read_text().splitlines()]
        assert [Path(e["argv"][0]).name for e in log] == ["claude", "codex"]
        for e in log:
            payload = json.dumps(e["argv"])
            assert marker not in payload and str(data) not in payload and "session_id" not in payload
            assert not Path(e["cwd"]).exists(), "disposable provider working directory was not removed"
        (mocks / "codex").write_text(f"#!{sys.executable}\nprint('not JSON')\n")
        interactive(args("invalid", "--json", str(work / "invalid.json")), env, work, "2")
        assert json.loads((work / "invalid.json").read_text())["story"] == plain["story"]
        assert digest_tree(data) == expected_sources, "source logs changed"
        print("PASS · native CLI, seven adapters, safe output, opt-in AI, two mock providers, fallback and privacy")


if __name__ == "__main__":
    main()
