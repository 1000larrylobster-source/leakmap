#!/usr/bin/env python3
"""Removal orchestrator: turn a scan into a complete, prioritized removal packet.

Reads dossier.json (you), scan-results.json (what's listed), brokers.json (how to remove), and
generates the right removal artifact per broker via dsar.py. STAGE-ONLY by default: it writes the
letters to requests/ and prints an action plan. It sends nothing. Actually filing (emailing a
broker, submitting a form) stays a human go because it goes out under your name with your PII.

Strategy: our leverage is the ROOT (aggregators Keenly skips). Resellers that are still LISTED
after Keenly's window are flagged, but we do not double-file what Keenly already works.

Usage:
  python3 remove.py            # generate the packet + plan (nothing sent)
  python3 remove.py --send     # (guarded) email the email-channel requests — asks first
"""
import json
import sys
from datetime import date
from pathlib import Path

import dsar  # reuse the letter generators

HERE = Path(__file__).parent


def load(name):
    return json.loads((HERE / name).read_text())


def main():
    send = "--send" in sys.argv
    dossier = load("dossier.json")
    brokers = load("brokers.json")["brokers"]
    scan = {r["name"]: r for r in json.loads((HERE / "scan-results.json").read_text())} \
        if (HERE / "scan-results.json").exists() else {}

    name = dossier["names"][0]
    email = (dossier.get("emails") or ["your-email@example.com"])[0]
    state = dossier.get("residence_state", "TX")

    plan = {"file_now_root": [], "verify_reseller": [], "manual_form": []}
    generated = []

    for b in brokers:
        bn = b["name"]
        status = scan.get(bn, {}).get("status", "UNKNOWN")
        is_gap = not b.get("keenly_covers")  # aggregators = our leverage
        method = b.get("opt_out_method")

        if is_gap:
            # generate a deletion request for every root aggregator (they re-feed everything)
            try:
                path = dsar.run_for(dsar.find_broker(bn), "delete", name, email, state)
                generated.append((bn, method, path))
            except Exception as e:
                generated.append((bn, method, f"ERROR: {e}"))
            (plan["file_now_root"] if method == "email" else plan["manual_form"]).append(bn)
        else:
            # reseller: Keenly's lane. Only flag if STILL listed (its window may not have run yet).
            if status in ("LISTED", "POSSIBLE"):
                plan["verify_reseller"].append(f"{bn} ({status})")

    # write the human-readable plan
    lines = [f"# Removal plan — {date.today().isoformat()}", "",
             f"Subject: {name} | {state} | {email}", "",
             "## 1. FILE NOW — root aggregators (email channel, the gap Keenly skips)"]
    lines += [f"  - {n}" for n in plan["file_now_root"]] or ["  (none)"]
    lines += ["", "## 2. FILE — root aggregators (web form, needs browser/manual)"]
    lines += [f"  - {n}" for n in plan["manual_form"]] or ["  (none)"]
    lines += ["", "## 3. VERIFY — resellers still listed after Keenly's window (do NOT double-file yet)"]
    lines += [f"  - {n}" for n in plan["verify_reseller"]] or ["  (none listed)"]
    lines += ["", "Letters staged in requests/. Nothing has been sent.",
              "To file the email-channel ones: python3 remove.py --send"]
    (HERE / "requests" / "REMOVAL-PLAN.md").write_text("\n".join(lines))

    print("\n".join(lines))
    print(f"\n  Generated {len([g for g in generated if 'ERROR' not in str(g[2])])} letters "
          f"in requests/  (staged, not sent)")

    if send:
        print("\n  --send requested. Email-channel filing goes out under your name to real")
        print("  companies. This step is a human go: review requests/ then wire the broker")
        print("  privacy addresses + SMTP. Not auto-sending from an unattended run.")


if __name__ == "__main__":
    main()
