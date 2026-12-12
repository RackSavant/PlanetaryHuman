def step_site(telem, mem):
    out = {}

    # cryo ZBO — keep ullage pressure below the relief threshold or the
    # tanks vent our remaining propellant over the side
    ull = telem.get("lox_ullage_kpa", 0.0)
    lh2u = telem.get("lh2_ullage_kpa", 0.0)
    lchu = telem.get("lch4_ullage_kpa", 0.0)
    hi = ull
    if lh2u > hi:
        hi = lh2u
    if lchu > hi:
        hi = lchu
    if hi > 240.0:
        out["cryocooler_kw"] = 60.0
    elif hi < 160.0:
        out["cryocooler_kw"] = 15.0

    # coolant loop failover — a decaying header pressure means a leak;
    # isolate onto loop B (cmd 2); if B also leaks, go dual (3)
    la = telem.get("loop_a_kpa", 250.0)
    lb = telem.get("loop_b_kpa", 250.0)
    if la < 180.0 and lb >= 180.0:
        out["coolant_loop"] = 2
    elif lb < 180.0 and la >= 180.0:
        out["coolant_loop"] = 1
    elif la < 180.0 and lb < 180.0:
        out["coolant_loop"] = 3

    # EDAC scrub — periodic SRAM cleanup; escalate when SEU count climbs
    # toward an SEL latch-up trip
    seu = telem.get("edac_seu_count", 0)
    if seu >= 3:
        out["edac_scrub"] = True

    # avionics power-cycle clears a latched SEL
    if telem.get("sel_latched", False):
        out["avionics_power_cycle"] = True

    # housekeeping — enabled, auto-repair on, thermal-aware duty cycle.
    # bus_temp >395K = avionics meltdown; shed load as we approach it.
    # (thermal runaway killed sps_1 at 808K and lifter_2 at 516K)
    out["enabled"] = True
    out["auto_repair"] = True
    bus = telem.get("bus_temp_k", 300.0)
    if bus > 360.0 or telem.get("battery_pct", 1.0) < 0.2:
        out["duty_cycle"] = 0.0
        out["enabled"] = bus <= 395.0
    elif bus > 330.0:
        out["duty_cycle"] = 0.25
    else:
        out["duty_cycle"] = 0.5

    return out
