import math


def step(telem, mem):
    if mem.get("init") == None:
        mem["init"] = 1
        mem["seco"] = 0

    if mem["seco"] == 1:
        return {"throttle": 0.0}

    mu = telem["body_mu_m3_s2"]
    r = telem["r_m"]
    R = telem["body_radius_m"]
    vr = telem["v_radial_ms"]
    vt = telem["v_tangential_ms"]
    q = telem.get("dyn_pressure_pa", 0.0)
    qlim = telem.get("max_q_limit_pa", 52000.0)
    tgt = telem.get("target_alt_m", 400000.0)
    min_peri = 145000.0

    out = {"throttle": 1.0, "pitch_deg": 90.0}

    if telem.get("stage_idx", 0) == 0 and telem.get("stage_fuel_t", 0.0) < 0.5:
        out["stage_sep"] = True
        return out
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

    # velocity-scheduled pitch: slight kick at liftoff, horizontal as
    # v_t approaches target orbital speed
    v_des = math.sqrt(mu / (R + tgt)) * 1.02
    p = 90.0 * (1.0 - vt / v_des)

    if apo >= 0.98 * tgt:
        # apogee reached — burn horizontal to raise periapsis
        p = 0.0
        if vr < -50.0:
            p = -5.0
    else:
        # loft bias while flight path still steep
        fpa = math.degrees(math.atan2(vr, vt))
        bias = fpa * 0.15
        if bias > 8.0:
            bias = 8.0
        if bias < 0.0:
            bias = 0.0
        p = p + bias

    if p > 90.0:
        p = 90.0
    if p < -10.0:
        p = -10.0
    out["pitch_deg"] = p
    return out
