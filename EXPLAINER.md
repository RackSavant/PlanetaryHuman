# Modeling the World Economy — RackSavant Explainer

*One page · what we built, what the sim taught us, where to take it*

---

## The idea

Model a civilization's economy as a **body**: settlements are organs, trade routes are arteries, salvage is the lymphatic system. `graph/earth_archetypes.json` already maps this — London = cerebrum (capital coordination), Portsmouth = valve (maritime logistics), etc.

**But a body needs blood.** The current map is static — organs with roles and needs, no flows, no prices.

## What the Space Race sim proved (the economics that actually work)

| Lesson | Evidence |
|---|---|
| **Demand is the only source of value** | Earth spot pays $105K/t for rare metals at 0% supply; orbital orderbook = all sellers, zero buyers |
| **Contracts >> assets** | Banjo (#1, $52.5M) = 5 delivered RFPs. Kevin Swarm (#85) holds $1.64M in orbit, less NEV than our cash |
| **Custody ≠ possession** | Tank fuel can't be sold; goods only sell where they physically sit; Earth pays 4× orbit prices for *returned* cargo |
| **Routes are staged** | Surface → LEO → Moon. Propellant must sit at the *departure* node before transit |
| **Safety beats ambition** | `duty_cycle=1.5` overrode autonomy → two assets cooked at 808K/526K. The immune system (site autonomy) is non-negotiable |

## The model (3 layers)

```
NODE  — a settlement/site
        anatomy (organ role) · roles[] · needs[]
        + demand_curves: { commodity → {price, elasticity, qty} }   ← what it will pay for
EDGE  — a route between nodes (the artery)
        mode · capacity_t · cost_per_t · latency · staging[]        ← LEO is a staging edge
FLOW  — what actually moves per tick
        commodity · qty · provenance                                ← custody chain, not mass
```

## The scoring rule

> **Opportunity value = demand_price × deliverable_qty − transport_cost − risk**

Never produce into a bidless market. Mass in orbit without a buyer is a liability (Kevin); delivered demand is the only multiplier (Banjo).

## Wiring (repo → live economy)

- `tools/pull_state.py` — snapshot demand curves + orderbook each tick → `swarm/state/`
- `ingestor/` — stream receipts to `stream.db`; **receipts are ground truth** (silent drops killed our lunar launch)
- `graph/matcher.py` — match bids first, weight Earth demand 4× orbital marks
- `swarm/planner.py` — staged routing + prop pre-flight checks + RFP watcher (sealed bids, 10% escrow)

## The one-sentence version

**Organs describe the body; flows describe the economy — model the demand curves, the arteries that reach them, and the custody chain that proves delivery.**
