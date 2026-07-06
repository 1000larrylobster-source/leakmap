#!/usr/bin/env python3
"""
DSAR generator — Data Subject Access (and deletion) Request letters.

Generates the correct legal request for each broker based on your jurisdiction,
pre-filled with your info. The access request specifically demands the SOURCES
your data came from and the THIRD PARTIES it was sold/shared to — that's the
legal way to map the data-flow graph (pairs with the canary engine's forward trace).

Usage:
    python3 dsar.py access --name "Jon Smith" --email jon@example.com --state CA --broker Spokeo
    python3 dsar.py access --name "Jon Smith" --email jon@example.com --state CA --all
    python3 dsar.py delete --name "Jon Smith" --email jon@example.com --state CA --broker Radaris

Not legal advice. Rights and response windows vary; verify for your jurisdiction.
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import date

BASE = Path(__file__).parent
REGISTRY = BASE / "brokers.json"
OUT_DIR = BASE / "requests"

# Jurisdiction -> the framework to cite. Conservative + accurate.
JURISDICTIONS = {
    "CA": {
        "name": "California",
        "law": "the California Consumer Privacy Act, as amended by the CPRA (Cal. Civ. Code § 1798.100 et seq.)",
        "access_cite": "my right to know under Cal. Civ. Code § 1798.110 and § 1798.115",
        "delete_cite": "my right to delete under Cal. Civ. Code § 1798.105",
        "window": "45 days",
    },
    "EU": {
        "name": "the EU/EEA",
        "law": "the EU General Data Protection Regulation (Regulation (EU) 2016/679)",
        "access_cite": "my right of access under GDPR Article 15",
        "delete_cite": "my right to erasure under GDPR Article 17",
        "window": "one month",
    },
    "UK": {
        "name": "the United Kingdom",
        "law": "the UK GDPR and the Data Protection Act 2018",
        "access_cite": "my right of access under UK GDPR Article 15",
        "delete_cite": "my right to erasure under UK GDPR Article 17",
        "window": "one month",
    },
    "VA": {"name": "Virginia", "law": "the Virginia Consumer Data Protection Act (VCDPA)",
           "access_cite": "my right to access under the VCDPA",
           "delete_cite": "my right to delete under the VCDPA", "window": "45 days"},
    "CO": {"name": "Colorado", "law": "the Colorado Privacy Act (CPA)",
           "access_cite": "my right to access under the CPA",
           "delete_cite": "my right to delete under the CPA", "window": "45 days"},
    "TX": {"name": "Texas", "law": "the Texas Data Privacy and Security Act (TDPSA)",
           "access_cite": "my right to access under the TDPSA",
           "delete_cite": "my right to delete under the TDPSA", "window": "45 days"},
    "CT": {"name": "Connecticut", "law": "the Connecticut Data Privacy Act (CTDPA)",
           "access_cite": "my right to access under the CTDPA",
           "delete_cite": "my right to delete under the CTDPA", "window": "45 days"},
}

# Fallback for states/places without a specific named law: invoke generally, and
# note many brokers extend CCPA-style rights to all residents.
GENERIC = {
    "name": "my state of residence",
    "law": "applicable state and federal privacy law",
    "access_cite": "my right to access the personal information you hold about me",
    "delete_cite": "my right to request deletion of the personal information you hold about me",
    "window": "45 days",
}


def jur(state):
    return JURISDICTIONS.get(state.upper(), GENERIC)


def find_broker(name):
    data = json.loads(REGISTRY.read_text())
    for b in data["brokers"]:
        if b["name"].lower().startswith(name.lower()):
            return b
    return None


def access_letter(name, email, state, broker):
    j = jur(state)
    return f"""To: {broker['name']} Privacy / Data Protection Team
Re: Data Subject Access Request

Date: {date.today().isoformat()}

To whom it may concern,

I am a data subject exercising {j['access_cite']}, under {j['law']}. I request that you
provide me with the following regarding any personal information you hold about me:

  1. The specific pieces of personal information you have collected about me.
  2. The categories of personal information collected.
  3. The SOURCES from which the personal information was collected.
  4. The business or commercial purpose for collecting, selling, or sharing it.
  5. The categories of THIRD PARTIES to whom you have disclosed, sold, or shared my
     personal information, and the specific third parties where applicable.

Please provide the response in a portable, readable electronic format within {j['window']}
as required by {j['name']}'s law. If you deny any part of this request, state the specific
legal basis for the denial.

My identifying details for locating my records:
  Name:  {name}
  Email: {email}

I am the individual named above and am making this request on my own behalf.

Sincerely,
{name}
{email}
"""


def delete_letter(name, email, state, broker):
    j = jur(state)
    return f"""To: {broker['name']} Privacy / Data Protection Team
Re: Data Deletion / Erasure Request

Date: {date.today().isoformat()}

To whom it may concern,

I am exercising {j['delete_cite']}, under {j['law']}. I request that you delete all personal
information you hold about me, and direct any service providers or third parties to whom you
have disclosed or sold my data to do the same.

Please also process this as an opt-out of any sale or sharing of my personal information.

Confirm completion in writing within {j['window']}. If you deny this request, state the
specific legal basis for the denial.

My identifying details for locating my records:
  Name:  {name}
  Email: {email}

I am the individual named above and am making this request on my own behalf.

Sincerely,
{name}
{email}
"""


def write_out(broker, kind, text):
    OUT_DIR.mkdir(exist_ok=True)
    slug = broker["name"].split()[0].lower().replace("/", "")
    path = OUT_DIR / f"{kind}-{slug}-{date.today().isoformat()}.txt"
    path.write_text(text)
    return path


def run_for(broker, kind, name, email, state):
    text = access_letter(name, email, state, broker) if kind == "access" \
        else delete_letter(name, email, state, broker)
    path = write_out(broker, kind, text)
    send_hint = {
        "form": f"Submit at: {broker.get('opt_out_url','(see broker site)')}",
        "email": f"Email this to the broker's privacy address (find on: {broker.get('opt_out_url','')})",
        "account": "Requires creating an account on their site, then paste this in.",
        "phone": f"Call required ({broker['name']}). Read the key points; have your details ready.",
        "mail": "Print and mail to their privacy/legal address.",
    }.get(broker.get("opt_out_method", "form"), "Submit via the broker's privacy channel.")
    print(f"\n{'='*64}")
    print(f"  {kind.upper()} REQUEST  →  {broker['name']}")
    print(f"{'='*64}")
    print(text)
    print(f"  HOW TO SEND: {send_hint}")
    print(f"  Saved: {path.relative_to(BASE.parent.parent)}")
    print(f"{'='*64}\n")


def main():
    p = argparse.ArgumentParser(description="Generate DSAR access/deletion letters")
    p.add_argument("kind", choices=["access", "delete"])
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--state", default="", help="CA, EU, UK, VA, CO, TX, CT, or blank for generic")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--broker", help="single broker name (prefix match)")
    g.add_argument("--all", action="store_true", help="generate for every broker in the registry")
    args = p.parse_args()

    if args.all:
        data = json.loads(REGISTRY.read_text())
        for b in data["brokers"]:
            run_for(b, args.kind, args.name, args.email, args.state)
    else:
        b = find_broker(args.broker)
        if not b:
            print(f"No broker matching '{args.broker}' in registry.")
            sys.exit(1)
        run_for(b, args.kind, args.name, args.email, args.state)


if __name__ == "__main__":
    main()
