#!/usr/bin/env python3
"""
Canary engine for the data broker tool.

Generates unique, traceable variants of your personal info ("canaries") — one per
source you hand data to — then matches text found in the wild back to the source
that leaked it.

The data looks like normal info with a tiny typo. Only you know the tag map.

Usage:
    python3 canary.py mint   --name "Jon Smith" --email jon@example.com --source "Spokeo"
    python3 canary.py trace  "found this: Jon Q-B Smith apt 102"
    python3 canary.py list

Tags are stored in canaries.json (gitignored — it links real identity to tags).
"""

import sys
import json
import argparse
import hashlib
from pathlib import Path
from datetime import date

STORE = Path(__file__).parent / "canaries.json"

# Distinct middle-initial tokens used as the visible canary. Short, plausible,
# unlikely to collide with a real middle initial people would question.
TOKENS = ["Q-A", "Q-B", "Q-C", "Q-D", "Q-E", "Q-F", "Q-G", "Q-H", "Q-J", "Q-K",
          "Q-L", "Q-M", "Q-N", "Q-P", "Q-R", "Q-S", "Q-T", "Q-V", "Q-W", "Q-X"]


def load():
    if STORE.exists():
        return json.loads(STORE.read_text())
    return {"canaries": []}


def save(data):
    STORE.write_text(json.dumps(data, indent=2))


def next_token(data):
    used = {c["token"] for c in data["canaries"]}
    for t in TOKENS:
        if t not in used:
            return t
    # ran out of preset tokens — derive a stable one
    return "Q" + str(len(data["canaries"]))


def mint(name, email, source, apt_base=100):
    """Create a canary variant of the user's info for one source."""
    data = load()
    token = next_token(data)
    idx = len(data["canaries"])

    parts = name.split()
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    tagged_name = f"{first} {token} {last}".strip()

    # email alias tag (works on gmail/most providers via +tag)
    if "@" in email:
        local, domain = email.split("@", 1)
        tag = source.lower().replace(" ", "")
        tagged_email = f"{local}+{tag}@{domain}"
    else:
        tagged_email = email

    apt = apt_base + idx  # unique apartment/unit number per source

    canary = {
        "source": source,
        "token": token,
        "tagged_name": tagged_name,
        "tagged_email": tagged_email,
        "tagged_apt": str(apt),
        "real_name": name,
        "minted": date.today().isoformat(),
        "id": hashlib.sha1(f"{source}{token}".encode()).hexdigest()[:8],
    }
    data["canaries"].append(canary)
    save(data)

    print(f"\n✓ Canary minted for: {source}")
    print(f"  When you give {source} your info, use THESE variants:")
    print(f"    Name:  {canary['tagged_name']}")
    print(f"    Email: {canary['tagged_email']}")
    print(f"    Unit:  {canary['tagged_apt']}")
    print(f"  (token {token} — anything showing this traces back to {source})\n")
    return canary


def trace(found_text):
    """Given text found on a broker site, identify which source leaked it."""
    data = load()
    text = found_text.lower()
    hits = []
    for c in data["canaries"]:
        signals = []
        if c["token"].lower() in text:
            signals.append(f"token {c['token']}")
        if c["tagged_email"].lower() in text:
            signals.append("tagged email")
        if c["tagged_apt"] and c["tagged_apt"] in text:
            signals.append(f"unit {c['tagged_apt']}")
        if signals:
            hits.append((c, signals))

    print()
    if not hits:
        print("No canary matched. Either this data predates your canaries, or it")
        print("came from a source you haven't tagged yet.")
    else:
        for c, signals in hits:
            print(f"🎯 LEAK TRACED → {c['source']}")
            print(f"   matched on: {', '.join(signals)}")
            print(f"   minted {c['minted']}  (id {c['id']})")
    print()
    return hits


def list_canaries():
    data = load()
    cs = data["canaries"]
    if not cs:
        print("\nNo canaries minted yet. Run:  python3 canary.py mint --name ... --email ... --source ...\n")
        return
    print(f"\n{'SOURCE':<22}{'TOKEN':<8}{'TAGGED NAME':<24}{'UNIT'}")
    print("-" * 62)
    for c in cs:
        print(f"{c['source']:<22}{c['token']:<8}{c['tagged_name']:<24}{c['tagged_apt']}")
    print(f"\n{len(cs)} canary(ies) planted.\n")


def main():
    p = argparse.ArgumentParser(description="Canary engine — tag and trace your data")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("mint", help="create a canary for a source")
    m.add_argument("--name", required=True)
    m.add_argument("--email", required=True)
    m.add_argument("--source", required=True)

    t = sub.add_parser("trace", help="trace found text back to its source")
    t.add_argument("text")

    sub.add_parser("list", help="list all planted canaries")

    args = p.parse_args()
    if args.cmd == "mint":
        mint(args.name, args.email, args.source)
    elif args.cmd == "trace":
        trace(args.text)
    elif args.cmd == "list":
        list_canaries()


if __name__ == "__main__":
    main()
