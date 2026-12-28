#!/usr/bin/env python3
"""Generate reproducible *synthetic* logs for the README demo. Never reads local agent logs.

python3 scripts/make_demo.py /tmp/vibe-wrapped-demo
agent-wrapped --root /tmp/vibe-wrapped-demo --year 2026 --no-llm
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random

HARNESS = ("claude", "codex", "opencode", "pi", "omp", "cursor_grok", "gemini")
MODELS = ("claude-sonnet-4-6", "gpt-5.3-codex", "claude-opus-4-6", "gpt-5.4",
          "claude-haiku-4-5", "grok-4.7", "gemini-3.8-flash")


def write(path, data, lines=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    compact = lambda item: json.dumps(item, separators=(",", ":"))
    path.write_text(("\n".join(map(compact, data)) if lines else compact(data)) + "\n")


def synthetic_session(root, sid, k, start, rng):
    model = MODELS[k]
    n = rng.randint(3, 13)
    step = rng.randint(2, 8)
    rows = []
    tokens = 0
    for i in range(n):
        when = start + timedelta(minutes=i * step)
        ts = when.isoformat().replace("+00:00", "Z")
        fresh, answer = rng.randint(600, 6400), rng.randint(150, 1350)
        cached, written = rng.randint(0, 13000), rng.randint(0, 1800) if k in (0, 2, 3, 4) else 0
        tokens += fresh + answer + cached + written
        mid = f"{sid}-m{i}"
        if k == 0:
            row = dict(type="assistant", uuid=mid, sessionId=sid, timestamp=ts, message={
                "id": mid, "role": "assistant", "model": model, "usage": dict(input_tokens=fresh,
                 output_tokens=answer, cache_read_input_tokens=cached, cache_creation_input_tokens=written)})
        elif k == 1:
            row = dict(type="token_usage_record", timestamp=ts, payload=dict(response_id=mid, session_id=sid,
                model=model, usage=dict(input_tokens=fresh+cached, output_tokens=answer, cached_input_tokens=cached)))
        elif k == 2:
            row = dict(id=mid, role="assistant", sessionID=sid, modelID=model,
                time={"created": int(when.timestamp()*1000)}, tokens=dict(input=fresh, output=answer,
                reasoning=0, cache={"read": cached, "write": written}))
            write(root/"storage"/"message"/sid/("msg_"+mid+".json"), row)
        elif k in (3, 4):
            row = dict(id=mid, type="message", timestamp=ts, message=dict(role="assistant", model=model,
                usage=dict(input=fresh, output=answer, cacheRead=cached, cacheWrite=written)))
        elif k == 5:
            row = dict(turnNumber=i+1, endedAt=ts, primaryModelId=model, inputTokens=fresh+cached,
                outputTokens=answer, cachedReadTokens=cached, cacheCreationTokens=0)
        else:
            row = dict(id=mid, type="gemini", timestamp=ts, model=model,
                tokens=dict(input=fresh+cached, cached=cached, output=answer, thoughts=0, tool=0))
        rows.append(row)
    if k == 0:
        write(root/"demo"/(sid+".jsonl"), rows, lines=True)
    elif k == 1:
        write(root/("rollout-"+sid+".jsonl"), [dict(type="session_meta", payload={"id":sid})]+rows, lines=True)
    elif k in (3, 4):
        write(root/"demo"/(sid+".jsonl"), [dict(type="session", version=3, id=sid)]+rows, lines=True)
    elif k == 5:
        write(root/"sessions"/sid/"usage.json", dict(sessionId=sid, turns=rows))
    elif k == 6:
        write(root/"demo"/"chats"/("session-"+sid+".json"), dict(sessionId=sid, messages=rows))
    return n, tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("destination", type=Path, help="new directory (will not overwrite)")
    parser.add_argument("--year", type=int, default=2026, choices=range(1970, 9999), metavar="YYYY")
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    rng = random.Random(20261228)
    start = datetime(args.year, 1, 1, tzinfo=timezone.utc)
    end = datetime(args.year+1, 1, 1, tzinfo=timezone.utc)
    made = turns = tokens = 0
    for day in range((end-start).days):
        date = start + timedelta(days=day)
        # One midsummer streak, a quieter winter and a late-year push.
        if not (135 <= day <= 147 or day < 7):
            probability = .23 + .016*date.month + (.1 if date.weekday() in (1, 2, 3) else 0)
            if rng.random() > probability:
                continue
        for _ in range(1 + int(rng.random()<.13)):
            k = made if made < 7 else rng.choices(range(7), weights=(36,26,12,10,8,3,5))[0]
            hour = rng.choices((2,7,10,12,14,16,18,20,22), weights=(1,2,4,6,9,12,8,4,3))[0]
            n, t = synthetic_session(args.destination/HARNESS[k], f"demo-{made:04d}", k,
                                     date+timedelta(hours=hour, minutes=rng.randrange(50)), rng)
            turns += n; tokens += t; made += 1
    print(json.dumps({"synthetic": True, "year": args.year, "sessions": made, "turns": turns, "tokens": tokens}))


if __name__ == "__main__":
    main()
