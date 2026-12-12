def step(telem, mem):
    """Powered-descent autopilot: retrograde steering + suicide-burn throttle."""
    import math

    alt = telem.get("alt_m", 0.0)
    vr = telem.get("v_radial_ms", 0.0)          # negative = descending
    vt = telem.get("v_tangential_ms", 0.0)
    mass = max(telem.get("mass_t", 10.0), 0.1) * 1000.0
    fmax = max(telem.get("max_thrust_kn", 0.0) * 1000.0, 1.0)
    g = telem.get("local_g_ms2") or telem.get("body_g_ms2") or 1.62

    speed = math.sqrt(vr * vr + vt * vt)
    a_net_max = fmax / mass - g               # net upward accel at full throttle
    a_net_max = max(a_net_max, 0.05)

    d_stop = speed * speed / (2.0 * a_net_max)

    # Retro steering: thrust opposed to velocity vector; nose-up when slow.
    if speed > 3.0:
        pitch = math.degrees(math.atan2(-vr, -vt))
    else:
        pitch = 90.0
    pitch = max(-180.0, min(180.0, pitch))

    out = {"throttle": 0.0, "pitch_deg": pitch}

    if alt < 150.0:
        # terminal schedule: -1.2 m/s at deck, ~-9.8 m/s at 145 m
        v_des = -(1.2 + 0.06 * alt)
        a_cmd = g + (v_des - vr) * 0.6
        thr = mass * a_cmd / fmax
        if thr < 0.32:
            thr = 0.0 if vr > v_des else 0.32
        out["throttle"] = max(0.0, min(1.0, thr))
        if alt <= 2.5:
            out["throttle"] = 0.0
    elif alt <= d_stop * 1.06:
        # hover-slam: decel required to reach v=0 at the deck
        a_req = speed * speed / (2.0 * max(alt * 0.90, 1.0))
        out["throttle"] = max(0.32, min(1.0, a_req / a_net_max))
    else:
        out["throttle"] = 0.0                 # coast while high

    if g < 0.05 and alt < 40.0:
        out["anchor_grapple"] = True

    return out
