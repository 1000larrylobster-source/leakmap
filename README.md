# leakmap

Most privacy tools delete your data from brokers. leakmap finds out **who leaked it**.

Deletion alone is whack-a-mole. You scrub yourself off the people-search sites and you
reappear a few weeks later, because the retail sites re-buy your record from upstream
wholesalers. The removal tools are pulling leaves off a tree with the root still in the
ground. leakmap goes after the root: it traces where your data actually came from, then
maps the pipe it flowed through.

Three small tools, two directions of trace:

1. **Forward trace: canaries.** `canary.py` mints a slightly unique variant of your info
   for each place you hand data to. A distinct middle-initial token, a +tag email alias,
   a unit number off by one. Normal-looking data with a tiny typo only you can decode.
   When one of those variants shows up on a broker site, the variant itself names the
   source that sold you out. Trap streets, but for your identity.
2. **Backward trace: DSAR letters.** `dsar.py` generates Data Subject Access Request
   letters that cite the correct law for your jurisdiction (CCPA/CPRA, GDPR, UK GDPR,
   plus VA/CO/TX/CT and a generic fallback) and specifically demand two things brokers
   would rather not tell you: the **sources** they got your data from and the **third
   parties** they sold it to. That is the legal mirror of the canary. Same graph, mapped
   from the other end.
3. **The map.** `map.py` renders the graph: source -> aggregator -> reseller, with
   opt-out method and difficulty per broker, and a removal order that hits the
   aggregators first so the resellers stop regrowing.

## Quickstart

No dependencies. Python 3 standard library only. Everything runs local; nothing phones home.

```bash
# Plant a canary before you hand your info to a source
python3 canary.py mint --name "Jon Smith" --email jon@example.com --source "Spokeo"

# Later, found your data somewhere? Trace it back to the leaker
python3 canary.py trace "found this: Jon Q-B Smith apt 102"

# See every canary you have planted
python3 canary.py list

# Generate an access letter that legally demands sources + buyers
python3 dsar.py access --name "Jon Smith" --email jon@example.com --state CA --broker Spokeo

# Or carpet the whole registry
python3 dsar.py access --name "Jon Smith" --email jon@example.com --state CA --all

# Deletion / opt-out letter for one broker
python3 dsar.py delete --name "Jon Smith" --email jon@example.com --state CA --broker Radaris

# Render the broker graph and the removal strategy
python3 map.py
```

Letters land in `requests/` as text files, each printed with a "how to send" hint pulled
from the registry (form, email, account, phone, or mail).

## The broker registry

`brokers.json` ships seeded with 16 brokers: 5 aggregators (the wholesalers: Acxiom,
LexisNexis, Oracle/BlueKai, Epsilon, CoreLogic) and 11 resellers (the retail
people-search sites). Each entry carries its layer, opt-out URL, opt-out method, and a
1 to 5 difficulty score.

16 is a start, not a finish. The ecosystem has hundreds. **PRs welcome**: add a broker,
fix a dead opt-out URL, correct a difficulty score. Keep entries factual and sourced.

## Status

Build in public means saying what works and what does not.

**Working, tested:**

- Canary mint / trace / list. Tested end to end: minted canaries for three sources,
  traced a planted string back to the right one on three independent signals.
- DSAR access and deletion letters, jurisdiction-aware, per-broker or `--all`.
- The graph render and prioritized removal strategy.

**Not built yet:**

- Automated scanning. Nothing here queries broker sites for your listings. That is the
  hard part: anti-bot walls, CAPTCHAs, login gates. It is next, and it will be a fight.
- A verification ledger. No state machine tracking FOUND -> SUBMITTED -> CONFIRMED_REMOVED,
  no scheduled re-scan. Letters get generated; you send them and track responses yourself
  for now.

## Why not removal automation?

Because that half is already free. UNBROKER, open sourced as a skill in
[NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent), scans 500+
brokers and files the removals autonomously, MIT licensed. No point rebuilding it.
leakmap deliberately does the other half: **tracing**. Run UNBROKER to delete, run
leakmap to find out who to blame and which upstream node to kill so the deletions stick.

## Rules of the road

- `canaries.json` links your real identity to your tags. `requests/` holds letters with
  your real info. Both are gitignored. Never commit them.
- Never put canary variants inside a sworn identity verification. Some opt-out flows
  attest accuracy under penalty of perjury. Mint canaries at signup surfaces; use real
  data in legal requests.
- Not legal advice. Rights and response windows vary; verify for your jurisdiction.

## The longer story

How this went from "build a deletion agent" to "trace, don't just delete" is in
[docs/why.md](docs/why.md).

## Who builds this

Jon Fin. I build machines that run businesses; the live one runs at
[aios4realtors.com](https://aios4realtors.com). Build logs on YouTube at
[@RealJonFin](https://www.youtube.com/@RealJonFin). X account coming soon under the same
name.

MIT licensed. See [LICENSE](LICENSE).

## Pipeline status

- `scan.py` — check which brokers list you right now (headless). **Working.**
- `remove.py` — generate the full removal packet, root-first (aggregators consumer
  services skip). Stage-only; filing under your name stays a human go. **Working.**
- `dsar.py` / `map.py` / `canary.py` — letters, graph, leak-tracing. **Working.**
- Next: verification ledger (re-scan windows confirm removals stuck).
