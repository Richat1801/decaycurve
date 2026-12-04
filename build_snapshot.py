#!/usr/bin/env python3
"""Inject the cohort snapshot into index.html.

Reads data/cohort-full.json (produced by harvest.py), compacts each token to
the fields the dashboard uses, and replaces the /*__SNAPSHOT__*/null marker
in index.html with the snapshot object.

Usage: python3 build_snapshot.py [path-to-cohort-full.json]
"""
import json, sys, re, os

src_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("data", "cohort-full.json")
here = os.path.dirname(os.path.abspath(__file__))
if not os.path.isabs(src_path):
    src_path = os.path.join(here, src_path)

raw = json.load(open(src_path))
from datetime import datetime, timezone

def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())

captured = raw["captured_at"]
if isinstance(captured, str):
    cap_ts = ts(captured)
else:
    cap_ts = int(captured)

tokens = []
for t in raw["tokens"]:
    tokens.append({
        "t": ts(t["launched"]),
        "l": round(float(t["liq"]), 2),
        "x": int(t["txns24"]),
        "v": round(float(t["vol24"]), 2),
        "f": round(float(t["fdv"]), 2),
        "g": 1 if t["graduated"] else 0,
        "p": t["launchpad"],
        "n": t.get("name"),
        "s": t.get("sym"),
        "a": t["token"],
    })

snapshot = {"captured_at": cap_ts, "tokens": tokens}
blob = json.dumps(snapshot, separators=(",", ":"), ensure_ascii=False)

index_path = os.path.join(here, "index.html")
html = open(index_path).read()
if "/*__SNAPSHOT__*/" in html:
    html = html.replace("/*__SNAPSHOT__*/null", "/*__SNAPSHOT__*/" + blob)
elif "/*__SNAPSHOT__*/{" in html:
    html = re.sub(r"/\*__SNAPSHOT__\*/\{.*?\}\};", "/*__SNAPSHOT__*/" + blob + "};", html, count=1, flags=re.S)
    # the regex above may leave a stray structure; safer fallback below
else:
    raise SystemExit("snapshot marker not found in index.html")
open(index_path, "w").write(html)
print(f"injected {len(tokens)} tokens, snapshot {len(blob)} bytes, captured_at={captured}")
