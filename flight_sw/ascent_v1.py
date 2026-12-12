import math


def step(telem, mem):
    if mem.get("init") == None:
        mem["init"] = 1
        mem["seco"] = 0
        mem["sep_done"] = 0
        mem["stage_seen"] = telem.get("stage_idx", 0)

    if mem["seco"] == 1:
        return {"throttle": 0.0}

    mu = telem["body_mu_m3_s2"]
    r = telem["r_m"]
    R = telem["body_radius_m"]
    vr = telem["v_radial_ms"]
    vt = telem["v_tangential_ms"]
    vra = telem.get("v_rel_tangential_ms", vt)
    q = telem.get("dyn_pressure_pa", 0.0)
    qlim = telem.get("max_q_limit_pa", 52000.0)
    alt = telem.get("alt_m", r - R)
    tgt = telem.get("target_alt_m", 400000.0)
    min_peri = 145000.0

    out = {"throttle": 1.0, "pitch_deg": 90.0}

    stage = telem.get("stage_idx", 0)
    fuel = telem.get("stage_fuel_t", 0.0)
    if stage == mem["stage_seen"] and fuel < 0.5 and stage == 0:
        out["stage_sep"] = True
        return out
    if stage != mem["stage_seen"]:
        mem["stage_seen"] = stage
        mem["sep_done"] = 1

    if telem.get("fairing_attached", 0) == 1 and q < 500.0:
        out["fairing_jettison"] = True

    E = 0.5 * (vr * vr + vt * vt) - mu / r
    h = r * vt
    e = 0.0
    apo = -1.0
    peri = -1.0
    if E < 0.0:
        e2 = 1.0 + 2.0 * E * h * h / (mu * mu)
        if e2 > 0.0:
            e = math.sqrt(e2)
        a = -mu / (2.0 * E)
        apo = a * (1.0 + e) - R
        peri = a * (1.0 - e) - R

    if apo > 0.0 and peri >= min_peri and e < 0.22 and apo < 4.0 * tgt:
        mem["seco"] = 1
        return {"throttle": 0.0}

    if q > 0.80 * qlim and qlim > 0.0:
        frac = (q - 0.80 * qlim) / (0.20 * qlim)
        out["throttle"] = 1.0 - 0.68 * frac
        if out["throttle"] < 0.32:
            out["throttle"] = 0.32

    if apo >= 0.98 * tgt:
        out["pitch_deg"] = 0.0
        if vt * vt * r / mu >= 0.999:
            out["pitch_deg"] = 0.0
        return out

    if alt < 1500.0 and telem.get("t", 0.0) < 12.0:
        out["pitch_deg"] = 90.0
        return out

    vat = vra
    if vat < 1.0:
        vat = 1.0
    fpa = math.degrees(math.atan2(vr, vat))
    p = fpa + 3.0
    if stage >= 1:
        p = fpa + 1.5
    if p > 90.0:
        p = 90.0
    if p < -10.0:
        p = -10.0
    out["pitch_deg"] = p
    return out
