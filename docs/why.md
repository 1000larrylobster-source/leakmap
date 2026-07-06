# Why leakmap exists

A build journal, condensed. The honest version: how the idea showed up, where the first
version was wrong, and the insight that turned it into this repo.

## 1. The moment

It started late one night with a search on my own name. There I was on a people-search
site: name, age, past addresses, relatives, an income estimate. I never gave any of
those sites a thing. Somebody sold me to them.

First question: how do the removal companies actually work, the ones that go find where
your data is stored and sold and delete it? Could I just build an agent that does that
for me? The mechanics turned out simpler than they look. A few hundred data brokers
scrape and resell your personal info. The removal services charge a yearly fee to file
opt-outs on your behalf, over and over, because the data keeps coming back.

That "keeps coming back" part is the tell. I parked the idea, but it stuck with me.

## 2. The dead end that mattered

The first version of the idea was "just delete my data." That was the dead end, and
killing it was the whole point.

Removal tools play whack-a-mole. They delete you from the people-search sites you can
see, and you reappear weeks later. Why? Because the ecosystem is a graph with three
layers:

- **Sources**: where data is born. Public records, app SDKs, breaches, forms you filled.
- **Aggregators**: the wholesalers. Acxiom, LexisNexis, CoreLogic. They compile and feed
  everyone downstream.
- **Resellers**: the retail sites you actually see. Spokeo, Whitepages, BeenVerified.

The removal services only hit the resellers. The leaves. But the resellers re-buy from
the aggregators, so the tree regrows from the root. Deleting leaves while leaving the
root is not a bug in those products. It is the business model.

## 3. Trace, don't just delete

So the real product is not "find and delete." It is **trace and map**. If you can find
out which node actually leaked you, you can hit the node that matters instead of mowing
the leaves forever.

Two ways to trace, and they point in opposite directions:

**Forward: canary data.** Give each place you hand your info a slightly unique variant.
A distinct middle-initial token. A +tag email alias. A unit number off by one. Normal
data with a tiny typo only you can decode. Then watch which broker site surfaces which
variant. The variant that shows up names the source that sold it. Mapmakers used to
plant fake streets to catch copiers; this is trap streets for your identity. Researchers
use the technique to trace data sales. Almost nobody does it in the consumer space.

Honest limitation, said out loud: canaries only work going forward, at sources where you
control the input. You cannot retroactively tag data that already leaked.

**Backward: the access letter.** Which is exactly what covers the already-leaked case.
Privacy law (CCPA in California, GDPR in the EU and UK, a growing list of US states)
gives you the right to demand what a broker holds on you, and specifically the
**sources** they collected it from and the **third parties** they disclosed or sold it
to. A DSAR access request is the legal mirror of the canary: the canary traces a leak
forward from a source you tagged, the letter forces a broker to disclose backward the
pipe your data flowed through. Two instruments, one graph.

## 4. What got built

Three build steps, in order, each one small and finished:

1. **The registry and the map.** `brokers.json` encodes the graph: 16 brokers tagged
   with layer, opt-out URL and method, and difficulty. `map.py` renders it and derives
   the removal order from the data: aggregators first because that stops the re-feed,
   then the easy resellers, then batch the nasty ones. The hard part was not code. It
   was getting the layer model right so the strategy falls out of the data instead of
   being hardcoded.
2. **The canary engine.** `canary.py`: mint, trace, list. Tested end to end with
   throwaway demo data: minted canaries for three sources, then traced a planted string
   back to the right source on three independent signals (token, tagged email, unit
   number). Clean first run.
3. **The DSAR generator.** `dsar.py`: access and delete letters with accurate citations
   per jurisdiction, per-broker or the whole registry at once, with a how-to-send hint
   pulled from the registry. Not legal advice, and the tool says so.

## 5. Why this repo does only half the job

While this sat parked, UNBROKER shipped: an open source, MIT licensed removal agent in
NousResearch/Hermes-Agent that scans hundreds of brokers and files removals
autonomously. The deletion half of this problem became a free commodity overnight.

Good. That settles the scope question. leakmap does not rebuild removal. It does the
half nobody claimed: finding out who leaked you and mapping the graph so removals
actually stick. Use both.

## 6. What is still ahead

The thinking layer is built. The doing layer is not: no scanner yet (anti-bot walls and
CAPTCHAs are where the real fights will be), no verification ledger, no scheduled
re-scan. That is the next stretch of the journal, and it will be written the same way:
what worked, what did not, in order.

Jon Fin. The live machine I build in public runs at [aios4realtors.com](https://aios4realtors.com).
Build logs on YouTube at [@RealJonFin](https://www.youtube.com/@RealJonFin). X coming
soon under the same name.
