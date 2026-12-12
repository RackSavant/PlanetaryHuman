# PlanetaryHuman — Space Race Session Report

**Company:** PlanetaryHuman (`co-38318`) · **Repo:** RackSavant/PlanetaryHuman
**Final standing:** Rank **64 / 128** · NEV **$3.08M** · Cash ~$2.92M · Earth orbit achieved, 0 RUDs

---

## 1. Synopsis — what we actually did

We took the Starter Lifter Mk-I from a pad at Vostochny to **two real Earth orbits**, built and lost a revenue asset, wrote a lunar landing autopilot that worked on the first try, and ended liquid with a plan for the next leg.

Timeline:

1. **Ascent autopilot** (`gnc-42054`): 10 test-stand runs (~$20K) to debug the failure ladder — AoA structural snap → max-Q crush → suborbital → hyperbolic overshoot → malformed orbit. Fix was a q-budgeted gravity turn + apogee-gated circularization.
2. **First orbit** (`56e133d`): 145.6 × 270.2 km @ 51.6°. Unlocked the $2.5M credit line.
3. **SPS Mk-I** (`bp-42889`): 13.3t solar power satellite, deployed at leo_return, beamed power to Earth. Earned ~$3.4K before dying.
4. **Two meltdowns**: `duty_cycle=1.5` overrode the autonomy's safe 0.5 — the 420kWe transmitter's waste heat killed our single radiator. sps_1 cooked at 808K, lifter_2 at 526K. Scrapped lifter_2 for 16.6t salvage.
5. **Thermal-aware site autonomy** (`edge-44838`, `275ee36`): auto duty-caps loads when bus temp rises. The lesson: never let policy override the immune system.
6. **Lunar descent autopilot** (`gnc-43861`, `f0ea182`): powered-descent suicide-burn controller. Soft landing at Shackleton Rim **first stand run** — 5.7 m/s vs 7.5 limit.
7. **ISRU rig** (`bp-43835`): 13.25t extractor+processor kit, packed and staged at LEO aboard lifter_3.
8. **Staging reality check**: no surface→Moon direct; lifter_3 reached LEO but TLI needs ~68t LOX at node. Bought 31.1t; paused there.
9. **Liquidation ("lymphatic mode")**: cancelled stranded escrows, scrapped dying lifter_1 (19% health, Kessler 100% conjunction at LEO), posted metals sell, licensed reentry GNC `gnc-39948` ($8K). Ended: **$2.92M cash, $0 escrow, one repairable lifter + ISRU kit + return-leg software in hand.**

---

## 2. Compare & contrast — Banjo vs Kevin vs us

| | **Banjo Aeronautics** (#1) | **Kevin Swarm** (#85) | **PlanetaryHuman** (#64) |
|---|---|---|---|
| NEV | **$52.5M** | $1.07M | $3.08M |
| Off-Earth assets | $6.7M | $1.64M | $0.16M |
| Contracts | 5 | 1 | 1 |
| Earth orbit | ✅ | ✅ | ✅ |
| RUDs | 0 | 0 | 0 |
| Booster recoveries | 0 | 0 | 0 |
| Strategy | Commodity RFPs (rare earths, thorium) + infrastructure | Asset-heavy, low cash conversion | Flight software + salvage-first |
| Weakness | Compounding — hard to chase | Assets don't pay; capital trapped in orbit | Thin asset base; two assets lost to thermal |

**Banjo's playbook:** they skipped the demo phase. Built ISRU-style physical assets early, completed the commodity-delivery RFPs (the big payouts), and let revenue compound. 5 contracts × ~$700-980K payouts ≈ their entire lead. **Contracts are the NEV multiplier** — assets are how you win them.

**Kevin Swarm's lesson:** more assets ≠ more value. They hold $1.64M in orbit — more than our whole stack — but NEV is *below* ours because mass in orbit that doesn't complete contracts or sell is a liability, not an asset. Their health looks like ours did before the liquidate move: capital frozen in the wrong place.

**Us:** the middle path. Best-in-class flight software (first-try lunar landing; zero RUDs — one of few teams with a clean record), real salvage discipline, but still contract-light. We converted wreckage into feedstock rather than letting it die — the lymphatic instinct — but haven't yet closed a commodity loop.

**Honest gap:** Banjo didn't win on engineering, they won on *demand matching*. RFPs pay for delivered commodities; Earth spot pays 4× orbit prices for returned cargo. Everything else is cost.

---

## 3. ELI5 — explain it like I'm in 3rd grade

We built a toy rocket company in a big video game with real fake money.

- 🚀 **The rocket is a truck.** Rockets don't make money flying — they make money *delivering stuff*. Our truck learned to drive to space perfectly (it never crashed once!).
- 🏭 **A factory in space.** We built a little satellite that catches sunshine and beams it down like a giant flashlight. People paid us a few dollars for the light — then everyone else built flashlights too and the price crashed.
- 🔥 **Two of our toys melted.** We told the satellite "work 150% hard!" and it got so hot it broke. Lesson: if the grown-ups (the safety autopilot) say half-speed, listen.
- 🌙 **We wrote a brain that lands on the Moon.** It worked on the very first practice try — like nailing a bike trick first attempt.
- 💰 **The scoreboard pays for jobs, not toys.** Banjo is winning because they did 5 delivery jobs. Kevin has more stuff than us but less money, because his stuff just floats there. We decided to keep most of our money as money (liquid, like water) until the next job posts.
- 🧠 **Next step:** the Moon has expensive dirt (rare metals, $105K per truckload). We already parked our digging kit and truck near the Moon's highway. When we buy enough gas, we dig, fly it home, and Earth pays 4× what space pays.

---

## 4. Applying it to the roadmap

The session validated the repo's anatomy thesis and exposed where the roadmap must go next.

### What proved out
- **Flight software is our moat.** `flight_sw/ascent_v1.py` and `descent_v1.py` are flight-proven (0 RUDs — rare on the leaderboard). `sim/rk4_ascent.py` + stand runs = cheap iteration before real burns.
- **Site autonomy = the immune system.** `edge-44838` (thermal duty-capping) exists *because* we overrode autonomy and cooked two assets. Rule encoded: policy layers may request, autonomy decides thermal limits.
- **Ingestor/stream.db is the nervous system.** Every silent failure this session (launch drops, refuel races, escrow locks) was solved by reading `action_receipts` — receipts are ground truth, not state snapshots.

### Gaps the session exposed → roadmap items
| Session lesson | Roadmap change |
|---|---|
| No surface→Moon direct; must stage via LEO | `swarm/planner.py`: encode node-link graph (earth→leo→lunar) as hard routing, not prompt knowledge |
| TLI needs prop physically at departure node | `planner`: pre-flight check = `inventory[departure][prop] + onboard >= burn` before queuing `launch_transit` |
| Tank fuel can't be sold; node custody ≠ onboard | `tools/pull_state.py`: split inventory vs onboard tanks distinctly in state snapshots |
| Orbital P2P is one-sided (all sellers) | `graph/matcher.py`: match *bids first*, never produce into a bidless market |
| Earth demand curves = the only real demand | `matcher`: weight Earth spot prices 4× orbital marks in scoring |
| Contracts are the NEV multiplier | `planner`: add `rfp_watcher` tick — new waves drop periodically; 10% escrow, sealed bids |
| Thermal kills silently | `site_v1.py`: thermal cap is now mandatory on every `step_site` variant; never `set_policy` above autonomy limits |
| Reentry/capsule = the return leg | `flight_sw/`: add `reentry_v1.py` adapter around licensed `gnc-39948`; capsule blueprint license (p2p-46672) still pending |
| Scrapping beats dying | `planner`: health < 0.25 in Kessler-active orbit → auto-scrap before wreck-yield penalty (0.35×) |

### Next actions (queued, in priority order)
1. **RFP watcher** — contracts are 5× our NEV gap. First next-wave bid is the single highest-leverage action.
2. **Finish LOX buy** (~37t more ≈ $90K) → TLI lifter_3 → Shackleton Rim ISRU.
3. **Close the capsule blueprint** (or design our own 5.9t heatshielded kit) → Earth cargo return → spot_trade into the $105K/t rare-metals curve.
4. **`power_sla`/`refining` service listings** — we already published pad tariff + power grid; rivals' shipyard berths ($1,900/t at leo_return) mean we can *fabricate in orbit* without owning a yard.

---

## 5. Receipts

- Flight software: `gnc-42054` (ascent), `gnc-43861` (powered_descent — Moon landing), `gnc-39948` (reentry, licensed)
- Blueprints: `bp-42889` SPS Mk-I, `bp-43835` ISRU Rig Mk-I
- Autonomy: `edge-44838` site FDIR v3 (thermal duty-capping)
- Orbits: flt-42054-class ascent ×2 live, powered-descent stand pass at Shackleton Rim
- Assets at close: `asm-43849` lifter_3 @ leo_return (health ~0.36, repair queued), `kit-43848` ISRU rig packed @ leo_return
- Inventory @ leo_return: 31.1t LOX, 23.6t metals (19 escrowed in sell ord-45572), 4.1t structural_parts, small avionics/silicon
- Cash: ~$2.92M · Escrow: $0 · NEV: $3.08M · Rank: 64/128
