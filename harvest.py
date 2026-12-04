#!/usr/bin/env python3
"""DecayCurve cohort harvest.

Rebuilds data/cohort-full.json from live CoinGecko (GeckoTerminal) data:
  1. Pages the Solana launchpad pool listings (Pump.fun, PumpSwap, letsBONK,
     Moonshot, Raydium LaunchLab, Boop.fun) and collects unique base tokens.
  2. For every token, fetches its pools and records: first pool creation
     (its "birthday"), deepest pool today (liquidity, 24h volume, 24h trades,
     FDV, price), launchpad attribution and graduation (has a full-AMM pool).

Free-tier friendly: ~2.1s between calls with backoff. A full run is ~500
tokens and ~25 minutes. Then run build_snapshot.py to inject the compact
snapshot into index.html.

Usage: python3 harvest.py
"""
import json, time, sys

OUT = "/home/hatch/workspace/coingecko-hackathon/halflife/data/cohort-full.json"
import subprocess
def get(url):
    for attempt in range(5):
        try:
            out = subprocess.run(["curl","-s","--max-time","40","-H","accept: application/json", url], capture_output=True, timeout=50)
            if out.returncode == 0 and out.stdout:
                return json.loads(out.stdout)
            raise RuntimeError("curl rc=%s" % out.returncode)
        except Exception as e:
            wait = 4*(attempt+1)
            print("retry", attempt, wait, url.split('geckoterminal.com')[-1][:80], e, file=sys.stderr, flush=True)
            time.sleep(wait)
    return None

LAUNCHPADS = {"pump-fun":"Pump.fun","letsbonk-fun":"letsBONK","moonshot":"Moonshot","raydium-launchlab":"Raydium LaunchLab","boop-fun":"Boop.fun"}
LISTINGS = [("pump-fun",10),("pumpswap",6),("letsbonk-fun",4),("moonshot",3),("raydium-launchlab",3),("boop-fun",2)]
AMMS = {"pumpswap","raydium","orca","meteora","meteora-dlmm","raydium-clmm","pancakeswap-v3-solana","fluxbeam","meteora-damm-v2"}

found = {}  # token -> set of listing dexes seen
for dex, pages in LISTINGS:
    for p in range(1, pages+1):
        d = get(f"https://api.geckoterminal.com/api/v2/networks/solana/dexes/{dex}/pools?page={p}")
        if not d or not d.get("data"): break
        for row in d["data"]:
            rel = row.get("relationships", {})
            base = rel.get("base_token", {}).get("data", {}).get("id", "").replace("solana_","")
            if base: found.setdefault(base, set()).add(dex)
        print("listing", dex, p, "tokens:", len(found), file=sys.stderr, flush=True)
        time.sleep(2.1)

print("unique tokens:", len(found), file=sys.stderr, flush=True)
results = []
for i, tok in enumerate(sorted(found)):
    d = get(f"https://api.geckoterminal.com/api/v2/networks/solana/tokens/{tok}/pools?page=1")
    time.sleep(2.1)
    if not d or not d.get("data"):
        continue
    pools = []
    names = {}
    for t in d.get("included", []) or []:
        if t.get("type") == "token":
            names[t["attributes"]["address"]] = (t["attributes"].get("name"), t["attributes"].get("symbol"))
    for row in d["data"]:
        a = row["attributes"]
        rel = row.get("relationships", {})
        dex_id = rel.get("dex", {}).get("data", {}).get("id", "")
        tx = a.get("transactions", {}).get("h24", {}) or {}
        pools.append({
            "dex": dex_id, "created": a.get("pool_created_at"),
            "liq": float(a.get("reserve_in_usd") or 0),
            "vol24": float((a.get("volume_usd") or {}).get("h24") or 0),
            "txns24": int(tx.get("buys") or 0) + int(tx.get("sells") or 0),
            "fdv": float(a.get("fdv_usd") or 0),
            "price": float(a.get("base_token_price_usd") or 0),
        })
    if not pools: continue
    pools.sort(key=lambda x: -x["liq"])
    deepest = pools[0]
    earliest = min((p for p in pools if p["created"]), key=lambda p: p["created"], default=None)
    if not earliest: continue
    launch_dex = earliest["dex"]
    if launch_dex in LAUNCHPADS: pad = LAUNCHPADS[launch_dex]
    elif launch_dex == "pumpswap" or "pumpswap" in found[tok]: pad = "Pump.fun"
    else: pad = "Other"
    graduated = any(p["dex"] in AMMS for p in pools) and launch_dex in LAUNCHPADS
    nm = names.get(tok, (None, None))
    results.append({
        "token": tok, "name": nm[0], "sym": nm[1],
        "launchpad": pad, "launched": earliest["created"],
        "liq": deepest["liq"], "vol24": deepest["vol24"], "txns24": deepest["txns24"],
        "fdv": deepest["fdv"], "price": deepest["price"], "dex_now": deepest["dex"],
        "graduated": graduated, "npools": len(pools),
    })
    if i % 40 == 0:
        print("vitals", i, "/", len(found), "kept:", len(results), file=sys.stderr, flush=True)
        json.dump({"captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tokens": results}, open(OUT, "w"), indent=1)

json.dump({"captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tokens": results}, open(OUT, "w"), indent=1)
print("DONE kept:", len(results), "of", len(found))
