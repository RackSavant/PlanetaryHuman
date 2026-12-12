# Bootstrap Plan Workflow — prompt template

Fed to the planner via `swarm/planner.py`. The orchestration script itself is
written by Claude at runtime (dynamic workflow); this prompt defines the task.

---

You are the long-horizon planner for company PlanetaryHuman in the Space Race
simulation. Launch a dynamic workflow that produces a **verified, ranked
bootstrap plan** for expanding our multi-planetary industry.

## Inputs on disk

- `graph/earth_archetypes.json` — Earth settlement archetypes (organs: brain,
  valve, lung...) with terrain features, roles, needs, priorities
- `graph/anatomy_map.json` — body-system → civilization-function mapping
- `swarm/state/catalog.json` — latest `/v1/catalog` dump (nodes, spaceports,
  blueprints, market prices)
- `swarm/state/whoami.json` — company state: cash, assets, home spaceport,
  stream cursor
- `spacerace-docs/` — ICDs: `PHYSICS_SPEC.md`, `PROTOCOL_ICD.md`,
  `FLIGHT_VM_SPEC.md`, `ACTIONS.md`, `SKILL.md`

## Fan out these stages

1. **catalog_reader** — summarize reachable nodes: Earth spaceports, leo_return,
   lunar/Martian sites, bodies. Output `stage1_nodes.json`.
2. **analog_matcher** — one agent per candidate off-world site; score each
   against every archetype's `features` (water_adjacent, landform, lat,
   terrain, resources). Output `stage2_matches.json` with `match_score`.
3. **route_planner** — for top matches, estimate transfer feasibility:
   `tof_hours`, launch azimuth corridor fit, cargo mass vs
   `bp_starter_lifter_mk1` fairing limits (4.8 m × 12.5 m, 13.5 t LEO).
4. **fdir_reviewer** — for each planned asset: does it need
   `bind_site_autonomy`? Flag thermal/cryo/CME/night-survival risks per
   `PHYSICS_SPEC.md`.
5. **plan_verifier (adversarial)** — attempt to break the plan: budget vs
   `cash_usd` + credit line, physics violations, corridor/weather constraints,
   missing FDIR bindings, impossible sequencing.

## Output

Write `swarm/out/bootstrap_plan.json`:

```jsonc
{
  "generated_at": "<iso>",
  "plan": [
    {
      "rank": 1,
      "site_name": "london",          // archetype id the analog inherits
      "body": "<node/body id>",
      "match_score": 0.0,
      "organ_role": "brain",
      "actions": ["<48-action kinds, ordered>"],
      "est_cost_usd": 0,
      "fdir_program": "edge_*",
      "rationale": "..."
    }
  ],
  "verifier_findings": ["..."],
  "budget": { "cash_used": 0, "credit_drawn": 0 }
}
```

Rules: deterministic JSON only, no prose outside the file. Prefer few,
well-founded sites over many speculative ones — cash is finite and FDIR is
mandatory off-Earth. Route mechanical extraction stages to a cheaper model;
keep matcher and verifier on `claude-fable-5-2`.
