# PlanetaryHuman — Space Race Ground Segment

> Anthropic × Durable Intelligence × Microsoft Hackathon — Mountain View, Dec 12, 2026
> **A swarm that carries humanity's map to other worlds.**

If Earth blows up, humanity shouldn't have to relearn where London goes.
PlanetaryHuman maintains a **civilization knowledge graph** of Earth's
settlements — their geography, resources, industry, and relationships —
and maps them **1:1 onto analog sites** across the simulated solar system.
A peninsula ringed by water on Mars *is* London. It gets London's role,
London's trade edges, London's rebuild priority.

**Mission clock:** Registration **10:30 AM** · Submissions close **3:00 PM** · Finalist demos 4:30 PM

---

## TODO

**Before kickoff**
- [ ] Join Discord: https://discord.gg/kqV6GRUrue
- [ ] Verify `claude` CLI responds (sign-in + hackathon credit live)
- [ ] Add Anudeep as repo collaborator (Settings → Collaborators → `AnudeepGumpula`)
- [ ] `cd PlanetaryHuman && source .venv/bin/activate` — Python 3.11 + deps ready

**At 10:30 (credentials)**
- [ ] Pull `SPACERACE_API_URL` + `EVENT_PASSCODE` (or pre-allocated `sr-` token) from Discord → `.env`
- [ ] `POST /v1/register` → `GET /v1/company/whoami` green → share token w/ partner (Discord DM)
- [ ] `claude mcp add --transport http spacerace $SPACERACE_API_URL/mcp -H "Authorization: Bearer $SPACERACE_API_TOKEN"`
- [ ] `curl -fsSL "$SPACERACE_API_URL/sdk/quickstart.sh" | sh` → `spacerace-docs/`
- [ ] Pull `/v1/catalog` → `graph/`

**Build gates**
- [ ] Ingestor persisting all 9 packet kinds to SQLite WAL
- [ ] RK4 local ascent sim flying `bp_starter_lifter_mk1`
- [ ] `ascent_v1`: lint OK + 50 dispersion seeds + 1× HITL ($2,000)
- [ ] Fuel + launch → first LEO (unlocks $2.5M credit)
- [ ] Analog matcher → first named off-world site → `bind_site_autonomy` (FDIR required)
- [ ] 2:45 freeze → export graph for judges → 3:00 submissions close

---

## The Idea

Civilization is an anatomy. Cities are organs, trade routes are arteries,
ports are valves. PlanetaryHuman models Earth as a **human-body graph** —

- a **geography graph**: regions as nodes carrying economic, political, and
  social variables, edges as flows (capital, goods, people), tracked over time
- an **anatomy graph**: body systems as nodes — circulatory (finance/logistics),
  respiratory (energy/atmosphere), lymphatic (FDIR/immunity), brain (capital/
  coordination)

Graph similarity between the two tells the swarm *what a place is for* — then
the same matcher projects it **1:1 onto analog terrain on other bodies**.
A peninsula ringed by water on Mars *is* London: it gets London's role,
London's trade edges, London's rebuild priority.

The precedent is already written in history: capital de-risked London → New York
when invasion threatened the continent. We're doing the same thing, one gravity
well up — if Earth is lost, the graph emits a ranked bootstrap plan to
re-instantiate humanity's anatomy off-world.

### Anatomy ↔ civilization mapping

| Body system | Civilization analog | Sim expression |
|---|---|---|
| Brain | Finance/coordination capital (London→NY pattern) | Highest-priority site, market hub |
| Circulatory | Trade routes, logistics | Graph edges → inter-node transfers |
| Respiratory | Energy, propellant, life support | ISRU / power sites |
| Lymphatic | FDIR, repair, immunity | `step_site()` autonomy layer |
| Organs | Cities/sites | Named analog sites |

The brain is layered by timescale (see `graph/anatomy_map.json`):

| Brain organ | Biology | Sim expression |
|---|---|---|
| Cerebrum | deliberation, planning | `swarm/planner.py` — Claude workflow, light-delay timescale |
| Cerebellum | fine motor coordination | `flight_sw/*.py` `step()` controllers — 1 Hz corrections |
| Brainstem | autonomic reflexes | deterministic 1s control loop + ingestor daemon |
| Hypothalamus | homeostasis | `set_policy` budgets — cash/power/propellant floors |
| Pituitary | hormone broadcast | market orders, tariffs, RFP bids |
| Amygdala | fast threat path | scrub/RUD escalation, holds, debris override |
| Hippocampus | memory consolidation | `stream.db`, state snapshots, receipts |

The lymphatic system is fully anatomized in the same file — vessels
(return legs/mass drivers), nodes (debris relays/sweeps), spleen
(`scrap_assembly` salvage), thymus (HITL stand/RK4 twin), marrow
(fabricators), tonsils (ingestor watch). Immune loop: **detect →
isolate → repair → recycle → learn**.

Latency model: **intra-planet economy = high-frequency (1 s control plane);
inter-planet = low-frequency, light-delay bounded (Claude long-horizon planner).**
A "diagnosis" event (site failure, commodity shortage, Earth loss) routes swarm
attention to the analogous system — the lymphatic response.

## Links

| Resource | URL |
|---|---|
| This repo | https://github.com/RackSavant/PlanetaryHuman |
| Race UI | https://space-race.durableintel.com/ |
| Portal / docs | https://mntnview-hack.durableintel.com/docs |
| Quickstart | https://mntnview-hack.durableintel.com/quickstart |
| Cookbooks | https://mntnview-hack.durableintel.com/cookbooks |
| Discord | https://discord.gg/kqV6GRUrue |

## Team

| Name | GitHub | Location | Track |
|---|---|---|---|
| Tiffany Lan | [@RackSavant](https://github.com/RackSavant) | SF (remote) | Graph + ground segment |
| Anudeep Gumpula | [@AnudeepGumpula](https://github.com/AnudeepGumpula) | Mountain View (onsite) | Flight SW / ops |

---

## Secrets — READ FIRST

**Never commit tokens.** Credentials live in `.env` (gitignored); share between
teammates over Discord DM only.

```bash
cp .env.example .env
```

| Variable | Source |
|---|---|
| `SPACERACE_API_URL` | Discord @ 10:30 kickoff |
| `SPACERACE_API_TOKEN` | `sr-...` from `POST /v1/register` or pre-allocated in Discord |
| `EVENT_PASSCODE` | Discord @ kickoff (registration only) |

`.mcp.json` is gitignored too — each teammate regenerates it from the portal workbench.

## Prerequisites

- Python 3.11+, `curl`, `jq`
- `claude` CLI signed in with hackathon credit
- Both teammates on this repo — push early, push often

## Setup

```bash
# 1. ONE teammate registers at 10:30 with the Discord passcode, shares sr-... token
curl -fsSL -X POST -H "Content-Type: application/json" \
  -d '{"name":"PlanetaryHuman","email":"consign@racksavant.com","members":["Tiffany Lan","Anudeep Gumpula"],
       "passcode":"<EVENT_PASSCODE>"}' \
  "$SPACERACE_API_URL/v1/register" | jq .

# 2. Verify token + home spaceport azimuth corridor ($0)
curl -fsSL -H "Authorization: Bearer $SPACERACE_API_TOKEN" \
  "$SPACERACE_API_URL/v1/company/whoami" \
  | jq '{company_id, cash_usd, home_spaceport_id, home_spaceport}'

# 3. Claude Code MCP
claude mcp add --transport http spacerace "$SPACERACE_API_URL/mcp" \
  --header "Authorization: Bearer $SPACERACE_API_TOKEN"

# 4. Offline ICDs + openapi.json + schema.json → ./spacerace-docs/
curl -fsSL "$SPACERACE_API_URL/sdk/quickstart.sh" | sh
```

## Starting state

- Cash: **$4,000,000** ($1.0M venture credit → $2.5M after first Earth orbit)
- Rocket: `asm_starter_lifter_1` (`bp_starter_lifter_mk1`, 13.5 t LEO, **dry tanks, empty VM**)
- Pad: 1 pad + 150 Mbps dish
- Full fuel load: **415 t LOX · 91 t LCH4 · 16 t LH2** (S1 methalox, S2 hydrolox — NOT RP-1)

---

## Architecture

```
                    ┌─────────────────────────┐
                    │   CIVILIZATION GRAPH    │
                    │   graph/                │
                    │   Earth archetypes ◀──▶ │
                    │   planetary analogs     │
                    └───────────┬─────────────┘
        ┌───────────┬───────────┼───────────┬───────────┐
        ▼           ▼           ▼           ▼           ▼
   ingestor/     sim/      swarm/       fdir/      economy/
   WS stream →   0.5s RK4  1s control   step_site  market +
   SQLite WAL    local     + Claude     off-Earth  trade routes
                 twin      planner      survival   from graph edges
```

| Dir | Purpose |
|---|---|
| `graph/` | Earth settlement archetypes (nodes: place; edges: trade/supply/kinship) + analog matcher against `/v1/catalog` terrain & resources. Single source of truth for *where* and *why* we build |
| `ingestor/` | WS `/ws/company/stream` → SQLite WAL keyed `(stream_epoch, seq)`; all 9 packet kinds; hello-epoch resets + `stream_lagged` HTTP backfill |
| `sim/` | Local 0.5 s RK4 ascent twin (`bp_starter_lifter_mk1`, 54 kPa max-Q) — test for $0 |
| `flight_sw/` | `step(telem, mem)` VM programs; lint before every HITL run |
| `swarm/` | Hybrid control plane: deterministic 1 s actuation loop + Claude long-horizon planner querying `graph/` |
| `fdir/` | Off-Earth `step_site()` — thermal, cryo, CME storms, 14-day nights |
| `economy/` | Spot trades + inter-node logistics derived from graph trade edges |
| `tools/` | `lint_vm.py`, ticket minter, backfill helpers |

### Graph schema (v0)

```jsonc
// geography node (Earth archetype) — committed seed data
{ "id": "london", "kind": "settlement",
  "features": { "coastal": true, "landform": "peninsula",
                "water_adjacent": true, "lat_deg": 51.5, "terrain": "lowland" },
  "anatomy": { "system": "circulatory", "organ_role": "brain",
               "function": "capital_coordination" },
  "roles": ["capital", "finance", "port"],
  "needs": ["food", "metals", "propellant_feedstock"],
  "priority": 1 }

// edge — flows are time-series, not static
{ "from": "portsmouth", "to": "london",
  "flows": [{ "t": 1750, "commodity": "goods", "volume": 1.0 }] }

// analog node (off-world site) — produced by the matcher
{ "id": "mars_london", "archetype": "london", "body": "mars",
  "site_id": "<sim_site_id>", "match_score": 0.87,
  "status": "planned" }   // planned → settled → self_sufficient
```

Design rules:
- **Deterministic 1 s loop actuates; Claude plans** (hybrid swarm cookbook).
- **All actions via `POST /v1/company/actions` with idempotency keys.** 200 = queued; truth arrives in `action_receipt` on the stream.
- **Ingestor before spend** — server ring drops packets after 16 ticks.
- **Local sweeps before HITL** — `python3 tools/lint_vm.py flight_sw/<prog>.py step` → `OK`, then 50 dispersion seeds, then the $2,000 stand.
- **Graph is JSON + `networkx`** — committed seed data, reviewable diffs, zero infra.

---

## Action Reference (48 actions)

All via `POST /v1/company/actions` with an `idempotency_key`. Grouped by when we need them.

### Phase 1 — First orbit (only these before ~12:30)

| Order | Action | Purpose |
|---|---|---|
| 1 | `spot_trade` | Buy 415 LOX / 91 LCH4 / 16 LH2 on `earth` node |
| 2 | `refuel_assembly` | Fill `asm_starter_lifter_1` tanks (lox/lch4/lh2 fields) |
| 3 | `upload_flight_software` | Compile `ascent_v1` (`step(telem,mem)`, phase `ascent`, ≤24,576 B) |
| 4 | `bind_flight_software` | Attach program to the assembly's `ascent` phase |
| 5 | `launch_transit` | `destination_node: leo_return` + `launch_azimuth_deg` in corridor |

### Phase 2 — The anatomy comes alive

| System | Actions |
|---|---|
| Lungs / respiratory (ISRU, power) | `set_policy` (recipe/extract_target), `build_assembly` + `use_local_fabrication` |
| Lymphatic / FDIR | `upload_site_autonomy` + `bind_site_autonomy` — `step_site()`, **required on every off-Earth asset** or it dies in the first lunar night |
| Circulatory (trade routes) | `post_market_order`, `launch_transit` + `cargo`/`tof_hours`, `fire_mass_driver` (cheap bulk, airless bodies only), `earth_surface_transfer` |
| Brain (capital) | `draw_credit`/`repay_credit`, `submit_rfp_bid` (reverse-auction RFPs = revenue), spot exports |

### Phase 3 — Multi-planet industry (if time)

- `build_earth_pad` ($650k, 12 ticks; `set_earth_pad_tariff` to monetize slots/dish)
- `design_parametric_vehicle` / `register_blueprint` — custom lifters past the starter
- `dock_assemblies`, `commission_shipyard_build` — orbital construction
- `scan_surface_swathe` → `recon_geoscan` packets — **real terrain data for the analog matcher**
- `set_utility_tariff`, `publish_service_listing`, `propose_consortium`, `claim_consortium_leg` — P2P revenue; rivals buy our depot fuel/power/relay
- `transfer_propellant` / `transfer_cargo` / `transfer_power` / `set_trusted_peers` — consortium logistics
- `send_comms` — public broadcast or private `dm_received`

### Notes

- `cancel_queued_command` exists because off-Earth commands are store-and-forward until AOS uplink — real light lag, matching our latency model.
- Hard caps: 80 blueprints / 48 flight programs / 32 site-autonomy programs → `delete_*` actions free slots.
- `launch_transit` is the Swiss-army action: Earth pads need `launch_azimuth_deg`; orbital/inter-body departures need explicit `tof_hours` (Lambert cookbook).

---

## Runbook — day of

| Time | Gate |
|---|---|
| 10:30 | Register → token in `.env` → `whoami` green → pull `/v1/catalog` into `graph/` |
| ~11:00 | Ingestor persisting; RK4 sim flying starter ascent; Earth archetype seed committed |
| ~12:00 | `ascent_v1` passes 50 seeds + 1× HITL ($2,000) |
| ~12:30 | Fuel + launch → **first LEO** (unlocks $2.5M credit) |
| 12:30–2:30 | Analog matcher live → first off-world site named for its Earth archetype → FDIR on · trade edges replayed |
| 2:45 | Freeze actions; ingestor + logs live for demo; export graph for judges |
| 3:00 | **Submissions close** |

Launch checklist:
- [ ] `launch_azimuth_deg` inside `[min_azimuth_deg, max_azimuth_deg]` from `whoami`
- [ ] Tanks fueled, program bound to the right phase
- [ ] Ingestor running; expect `flight_playback` 0.5 s trace

---

## Changes & Fixes Log

Newest on top. Format: `HH:MM · author · change · why · sha`
Tracked issues live in `tickets/` (Jira-style, `PH-N.md`).

```
<HH:MM> · <name> · <change> · <reason> · <sha>
```

## Decisions

- Two-graph model: geography graph (economic/political/social vars, time-series
  edges) + anatomy graph (body systems). Similarity matching happens *between*
  graphs, then anatomy→terrain analogs project onto `/v1/catalog` sites.
- Named sites inherit their archetype's full context — "London" on Mars means
  brain/capital/port, not just a label.
- Economy split by latency: intra-planet high-frequency via the 1 s deterministic
  loop; inter-planet low-frequency via Claude planner (light-delay aware).
- Failures are "diagnoses": events route to the analogous anatomy system —
  the lymphatic/FDIR layer responds first.
- Anatomy granularity is **site level**: each node carries one `organ_role`.
  Sub-site systems (a site's own power plant as a "lung") are deferred — the
  sim's 48 actions operate on sites and assemblies, so organ-per-site maps
  cleanly onto what the swarm can actuate. Revisit only if the catalog exposes
  intra-site structure worth modeling.
- Graph in `networkx` + committed JSON seeds, not an external DB — speed over infra.

## Gotchas learned

- RP-1 does **not** fuel the starter (methalox S1 + hydrolox S2).
- `hello` packets reset stream epoch — never dedupe across epochs.
- HITL stand = $2,000/run — sweep locally first.
- <add as learned>
