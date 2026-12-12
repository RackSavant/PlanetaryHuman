import math


def step(telem, mem):
    if mem.get("init") == None:
        mem["init"] = 1
        mem["seco"] = 0

    if mem["seco"] == 1:
        return {"throttle": 0.0}

    mu = telem.get("body_mu_m3_s2", 3.986004418e14)
    R = telem.get("body_radius_m", 6371000.0)
    r = telem.get("r_m", 0.0)
    if r <= 0.0:
        r = R + telem.get("alt_m", 0.0)
    vr = telem.get("v_radial_ms", 0.0)
    vt = telem.get("v_tangential_ms", telem.get("v_rel_tangential_ms", 0.0))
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

    # SECO: peri above the safety floor AND apo inside the target band —
    # a parking orbit, not a comet; keep burning until the ellipse
    # settles, never ride a growing apoapsis into escape
    if apo > 0.0 and peri >= min_peri and apo <= 1.4 * tgt and e < 0.45:
        mem["seco"] = 1
        return {"throttle": 0.0}

    # pitch first — throttle floor needs the thrust direction
    fmax_n = telem.get("max_thrust_kn", 1.0) * 1000.0
    mass_kg = telem.get("mass_t", 1.0) * 1000.0
    g_eff = mu / (r * r) - vt * vt / r
    v_des = math.sqrt(mu / (R + tgt)) * 1.02
    alt = r - R

    # air-relative flight-path angle — AoA is measured against this,
    # and the server RUDs on excessive AoA in dense air, so the gravity
    # turn rides this vector with a small q-scaled offset budget
    vt_air = vt - telem.get("rot_vel_ms", 0.0)
    if vt_air < 1.0:
        vt_air = 1.0
    fpa = math.degrees(math.atan2(vr, vt_air))

    # minimum pitch for radial support — thrust's radial component must
    # cover effective gravity or the trajectory falls back into the air;
    # free to use in thin air where AoA is unconstrained
    p_min = 0.0
    if g_eff > 0.0:
        ratio = mass_kg * g_eff / fmax_n
        if ratio > 0.95:
            ratio = 0.95
        p_min = math.degrees(math.asin(ratio))

    v_circ_r = math.sqrt(mu / r)

    if q < 3000.0 and alt > 120000.0:
        # orbital insertion above the atmosphere — circularize at
        # current radius: pitch is a vr-nulling controller (kills
        # overshoot climb, catches sink); throttle closes the tangential
        # gap and shuts off entirely once at circular speed or while
        # descending (a descending prograde burn inflates apoapsis)
        if vr > 80.0:
            p = -12.0
        elif vr < -80.0:
            p = 15.0
        else:
            p = p_min
        gap = v_circ_r - vt
        if vr < -50.0 or gap <= -150.0 or vt > 1.005 * v_circ_r:
            thr = 0.0
        elif gap > 700.0:
            thr = 1.0
        else:
            thr = 0.32 + 0.68 * gap / 700.0
        prev = mem.get("prev_p", p)
        if p < prev - 2.0:
            p = prev - 2.0
        if p > prev + 2.0:
            p = prev + 2.0
        mem["prev_p"] = p
        out["throttle"] = thr
        out["pitch_deg"] = p
        return out
    elif q > 8000.0 and alt < 18000.0:
        # sounding-rocket profile — stay vertical through the whole Q
        # wall; turning early flattens the trajectory while air is still
        # dense and the vehicle cannot hold radial speed below ~37 deg
        p = 90.0
    else:
        off_des = 30.0 * (1.0 - vt / v_des)
        if off_des < 0.0:
            off_des = 0.0
        # AoA budget below the velocity vector — near-zero through max-Q
        qfrac = q / 15000.0
        if qfrac > 1.0:
            qfrac = 1.0
        aoa_max = 3.0 + 8.0 * (1.0 - qfrac)
        off = off_des
        if off > aoa_max:
            off = aoa_max
        p = fpa - off
        # radial support — in thin air pitch may sit well above the
        # velocity vector to keep vr >= 0 while vt builds to orbital
        if p < p_min:
            p = p_min
        # AoA cap applies only while the air is still dense
        if q > 5000.0 or alt < 25000.0:
            aoa_up = 8.0 + 14.0 * (1.0 - qfrac)
            if p > fpa + aoa_up:
                p = fpa + aoa_up
        # the kick: while fpa is still near-vertical, hold 85 deg
        if p > 85.0:
            p = 85.0
        # slew cap — command can't outrun the attitude it implies
        prev = mem.get("prev_p", p)
        if p < prev - 2.0:
            p = prev - 2.0
        if p > prev + 2.0:
            p = prev + 2.0
    mem["prev_p"] = p

    if p < -90.0:
        p = -90.0
    if p > 90.0:
        p = 90.0

    # throttle floor engages only when climb energy runs out — while
    # v_r is healthy the Q limiter may cut deep and coast through the wall
    sp = math.sin(math.radians(p))
    if sp < 0.2:
        sp = 0.2
    floor_t = 0.32
    # hover floor only when it can actually hold effective weight at
    # this pitch — if the required throttle exceeds 1.0, radial support
    # is impossible and coasting at min beats accelerating flat
    if g_eff > 0.0 and vr < 100.0:
        floor_t = mass_kg * g_eff / (fmax_n * sp)
        if floor_t > 1.0:
            floor_t = 0.32
        elif floor_t < 0.32:
            floor_t = 0.32

    if qlim > 0.0:
        cmd = (0.55 * qlim - q) / (0.35 * qlim)
        if cmd > 1.0:
            cmd = 1.0
        if cmd < 0.0:
            cmd = 0.0
        out["throttle"] = cmd
        if out["throttle"] < floor_t:
            out["throttle"] = floor_t

    out["pitch_deg"] = p
    return out
