#!/usr/bin/env python3
"""Exposure scan: which brokers actually list you right now.

Reads your identity from dossier.json (local, gitignored PII), drives a headless Chromium
(scan.js) across every reseller with a public search page, and reports LISTED / POSSIBLE /
CLEAR / BLOCKED. Aggregators have no public search, so they show NO_PUBLIC_SEARCH (target
those via DSAR: python3 dsar.py). Results are written to scan-results.json (gitignored).

Usage: python3 scan.py
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
NODE_MODULES = "/Users/larry/AIOS/AIS-OS/node_modules"

STATUS_ORDER = ["LISTED", "POSSIBLE", "BLOCKED", "NO_PUBLIC_SEARCH", "CLEAR"]
MARK = {"LISTED": "🔴 LISTED", "POSSIBLE": "🟠 MAYBE ", "CLEAR": "🟢 CLEAR ",
        "BLOCKED": "⚪ BLOCKED", "NO_PUBLIC_SEARCH": "◾ DSAR-ONLY"}


def main():
    dossier = json.loads((HERE / "dossier.json").read_text())
    brokers = json.loads((HERE / "brokers.json").read_text())["brokers"]

    # primary name variant = the legal first/last; city/state = most recent address
    full = dossier["names"][0].split()
    first, last = full[0], full[-1]
    addr = dossier["addresses"][0]
    city = addr["city"] if isinstance(addr, dict) else str(addr)
    state = addr.get("state", dossier.get("residence_state", "")) if isinstance(addr, dict) else dossier.get("residence_state", "")

    job = {"names": dossier["names"], "first": first, "last": last,
           "city": city, "state": state,
           "brokers": [{"name": b["name"], "search_url": b.get("search_url")} for b in brokers]}

    print(f"Scanning exposure for {first} {last} ({city}, {state}) across {len(brokers)} brokers...")
    print("(headless, read-only — nothing is submitted)\n")

    proc = subprocess.run(
        ["node", str(HERE / "scan.js")],
        input=json.dumps(job), capture_output=True, text=True,
        env={"NODE_PATH": NODE_MODULES, "PATH": "/usr/local/bin:/usr/bin:/bin"},
        timeout=300,
    )
    if proc.returncode != 0:
        print("scan.js error:\n", proc.stderr[-800:])
        return

    results = json.loads(proc.stdout)
    cover = {b["name"]: b.get("keenly_covers") for b in brokers}
    layer = {b["name"]: b["layer"] for b in brokers}
    results.sort(key=lambda r: STATUS_ORDER.index(r["status"]) if r["status"] in STATUS_ORDER else 9)

    print("=" * 64)
    for r in results:
        tag = "keenly" if cover.get(r["name"]) else "GAP(root)"
        print(f"  {MARK.get(r['status'], r['status']):11} {r['name']:22} [{layer.get(r['name']):10}] {tag}")
        if r.get("detail"):
            print(f"              └ {r['detail']}")
    print("=" * 64)

    listed = [r for r in results if r["status"] in ("LISTED", "POSSIBLE")]
    gaps = [b["name"] for b in brokers if not b.get("keenly_covers")]
    print(f"\n  LISTED/MAYBE now: {len(listed)}  |  root gaps Keenly skips: {len(gaps)} ({', '.join(gaps)})")
    print("  Next: python3 dsar.py access --all   → generate removal letters for the roots")

    (HERE / "scan-results.json").write_text(json.dumps(results, indent=2))
    print("  Saved scan-results.json (local)")


if __name__ == "__main__":
    main()
