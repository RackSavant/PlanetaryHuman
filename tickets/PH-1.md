# PH-1: RK4 mass integration corrupts derivative stages

| Field | Value |
|---|---|
| **Type** | Bug |
| **Priority** | Blocker — ascent sim can't be trusted until fixed |
| **Component** | `sim/rk4.py` |
| **Reporter** | Devin |
| **Status** | Open |

## Summary

`run_flight()` mutates `veh.mass` *between* RK4 derivative evaluations,
so `k2`, `k3`, `k4` are computed against a different mass than `k1`. The
RK4 weighted average is then mathematically meaningless for the last ~0.5 s
of every step — and the propellant bookkeeping afterward double-counts
mass flow through a second, inconsistent weighting.

## Detail

The state tuple `(r, theta, v_r, v_t)` is integrated with a 5th ad-hoc
element for mass flow (`-F / (Isp_eff * g0)`), but that element lives
inside `veh`, not inside `st`. Mid-step, the code does:

```python
veh_mass_save = veh.mass
veh.mass += 0.5 * dt * k1[4]   # k2 evaluated with partially-burned mass
k2 = deriv(s2[:4], veh, body, env)
```

Problems:

1. **Inconsistent derivative basis** — `deriv()` divides thrust/drag by
   `veh.mass`. `k2`/`k3`/`k4` each see a different mass than `k1`, so the
   four slope estimates aren't for the same trajectory. Error is small per
   step (~100 kg in 0.5 s at max flow) but systematically biases the twin.
2. **Double bookkeeping** — after the RK4 position/velocity update, mass is
   integrated a *second* time via the same weighted average, then
   `veh.prop` is decremented with `/ -1000.0` applied to a value already in
   kg — a sign/scale hazard (prop going negative silently clamps to 0).
3. **`stage_sep` gating** — separation fires only when `prop[0] <= 0.5`,
   so any negative-prop overshoot is masked rather than diagnosed.

## Fix

Hold `veh.mass` constant across all four derivative stages inside a step
(mass changes ≪ vehicle mass over 0.5 s — a frozen-mass approximation is
correct at this dt). Then:

```python
k1..k4 = derivs on fixed veh.mass
st += dt * weighted(k1..k4)          # RK4 on (r, theta, v_r, v_t)
burn_kg = dt * weighted(mdot stages) # same weights, explicit
veh.prop[idx] -= burn_kg / 1000.0
veh.mass  -= burn_kg                  # single source of truth
```

One mass decrement path, one prop decrement path, no mid-step mutation.

## Acceptance

- [ ] `veh.mass` invariant inside `deriv()` calls for a given step
- [ ] `veh.prop` never goes negative before `stage_sep` fires
- [ ] 50-seed dispersion sweep runs clean; outcomes independent of dt choice
