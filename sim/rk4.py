"""0.5 s polar 2D RK4 ascent engine — Earth, per PHYSICS_SPEC §4.

State (r, theta, v_r, v_t). The runner execs a step(telem, mem) source file
in the VM grammar and applies its commands each 0.5 s.

Starter Lifter Mk-I (bp_starter_lifter_mk1) — dry-mass figures are
engineering approximations (tank_mass_frac + engine mass); tune when the
catalog exposes exact blueprint dry masses.
"""

import math
import random

G0 = 9.80665
EARTH = {
    "mu": 3.986004418e14,
    "R": 6_371_000.0,
    "g0": 9.80665,
    "rho0": 1.225,
    "p0": 101_325.0,
    "temp0_k": 288.0,
    "H_scale": 8_400.0,
    "atm_top_m": 110_000.0,
    "gamma_R": 401.8,
    "k_SG": 1.7415e-4,
    "rot_equator": 465.1,
    "jet_peak_m": 11_500.0,
    "jet_width_m": 4_200.0,
    "jet_amp_ms": 26.0,
    "min_safe_peri_m": 145_000.0,
}

# bp_starter_lifter_mk1 — quickstart stage table + approximate dry masses
def starter_lifter(payload_t=13.5):
    return {
        "stages": [
            {  # Booster-S1 methalox, 9x890 kN, eps 16
                "prop_t": 410.0, "lox_frac": 0.78, "isp_base": 378.0,
                "engines": 9, "f_vac_kn": 890.0, "eps": 16.0,
                "dry_t": 35.0, "chem": "methalox",
            },
            {  # Upper-S2 hydrolox, 2x580 kN, eps 78
                "prop_t": 110.0, "lox_frac": 0.857, "isp_base": 455.0,
                "engines": 2, "f_vac_kn": 580.0, "eps": 78.0,
                "dry_t": 14.0, "chem": "hydrolox",
            },
        ],
        "fairing": {"d_m": 4.8, "l_m": 12.5, "mass_t": 3.0,
                    "max_q_pa": 54_000.0},
        "payload_t": payload_t,
    }


def atmosphere(h_asl, body, atm_disp, wind_disp, live_shear):
    if h_asl >= body["atm_top_m"]:
        return 0.0, 0.0, 180.0, 0.0
    H_eff = (1.04 if h_asl < 12_000 else 0.90) * body["H_scale"]
    tau = max(0.0, min(1.0, (body["atm_top_m"] - h_asl) / 6000.0))
    rho = body["rho0"] * math.exp(-h_asl / H_eff) * tau * atm_disp
    p = body["p0"] * math.exp(-h_asl / H_eff) * tau * atm_disp
    T = max(190.0, body["temp0_k"] - 0.0055 * min(h_asl, 12_000.0))
    a = max(180.0, math.sqrt(body["gamma_R"] * T))
    z = (h_asl - body["jet_peak_m"]) / body["jet_width_m"]
    if live_shear != 0.0:
        sign = -1.0 if wind_disp < -0.15 else 1.0
        fade = max(0.0, min(1.0, (body["atm_top_m"] - h_asl) / 35_000.0))
        vwind = sign * live_shear * (0.32 + 0.68 * math.exp(-0.5 * z * z)) \
            * fade * (1.0 + 0.10 * wind_disp)
    else:
        vwind = wind_disp * body["jet_amp_ms"] * math.exp(-0.5 * z * z)
    return rho, p, a, vwind


class Vehicle:
    def __init__(self, bp, lat_deg):
        self.bp = bp
        self.stage_idx = 0
        self.fairing_attached = True
        s = bp["stages"]
        self.prop = [st["prop_t"] for st in s]
        self.mass = (sum(st["prop_t"] + st["dry_t"] for st in s)
                     + bp["fairing"]["mass_t"] + bp["payload_t"]) * 1000.0
        self.throttle = 0.0
        self.pitch_deg = 90.0
        self.active_engines = s[0]["engines"]

    def stage_sep(self):
        s = self.bp["stages"][self.stage_idx]
        self.mass -= (s["dry_t"] + self.prop[self.stage_idx]) * 1000.0
        self.stage_idx += 1
        self.active_engines = self.bp["stages"][self.stage_idx]["engines"]

    def jettison_fairing(self):
        if self.fairing_attached:
            self.mass -= self.bp["fairing"]["mass_t"] * 1000.0
            self.fairing_attached = False

    def cur(self):
        return self.bp["stages"][self.stage_idx]


def deriv(st, veh, body, env):
    r, th, vr, vt = st
    rho, p_amb, a_snd, vwind = env
    stage = veh.cur()
    m_kg = veh.mass

    eps_n = max(0.0, min(1.0, math.log(stage["eps"] / 8.0) / math.log(15.0)))
    isp_vac = stage["isp_base"] * (0.91 + 0.13 * eps_n)
    loss = max(0.0, min(0.72, (p_amb / 101325.0)
                        * (0.045 + 0.0072 * stage["eps"])))
    eta = max(0.20, 1.0 - loss)
    fmax = stage["engines"] * stage["f_vac_kn"] * 1000.0 * eta * veh.thrust_disp
    isp_eff = isp_vac * eta

    F = 0.0
    if veh.throttle > 0 and veh.prop[veh.stage_idx] > 0:
        F = fmax * max(0.32, min(1.0, veh.throttle)) \
            * (veh.active_engines / stage["engines"])

    v_air_t = vt - veh.v_rot * (r / body["R"]) - vwind
    v_air = math.hypot(vr, v_air_t)
    D = 0.0
    if rho > 0:
        f = max(1.5, min(12.0, veh.bp["fairing"]["l_m"]
                         / veh.bp["fairing"]["d_m"]))
        M = v_air / a_snd
        cd = max(0.14, min(0.34, 0.34 / math.sqrt(f)))
        cd += 0.28 * math.exp(-((M - 1.05) / 0.32) ** 2)
        if M > 1.25:
            cd += 0.13 / math.sqrt(max(0.3, M * M - 0.85))
        cd *= 1.0 if veh.fairing_attached else 2.75
        A = math.pi * (max(1.0, veh.bp["fairing"]["d_m"]) / 2) ** 2
        D = 0.5 * rho * v_air * v_air * cd * A

    pr = math.radians(veh.pitch_deg)
    Fr = F * math.sin(pr) - D * (vr / v_air if v_air > 1 else 0.0)
    Ft = F * math.cos(pr) - D * (v_air_t / v_air if v_air > 1 else 0.0)
    mu = body["mu"]
    return (
        vr,
        vt / r - veh.v_rot / body["R"],
        Fr / m_kg - mu / (r * r) + vt * vt / r,
        Ft / m_kg - vr * vt / r,
        -F / (isp_eff * G0) if F > 0 else 0.0,
    )


def run_flight(step_fn, bp, body=EARTH, lat_deg=28.57, target_alt_m=400_000.0,
               elevation_m=0.0, live_shear=0.0, seed=0, t_max=900.0,
               collect=False):
    rng = random.Random(seed)
    atm_disp = rng.uniform(0.985, 1.015)
    thrust_disp = rng.uniform(0.990, 1.010)
    wind_disp = rng.uniform(-1.0, 1.0)

    veh = Vehicle(bp, lat_deg)
    veh.thrust_disp = thrust_disp
    veh.v_rot = body["rot_equator"] * math.cos(math.radians(lat_deg))
    st = (body["R"] + elevation_m, 0.0, 0.0, veh.v_rot)
    mem = {}
    telem_out = []
    peak_q = 0.0
    peak_g = 0.0
    dt = 0.5
    t = 0.0
    result = {"outcome": "timeout", "t": t_max}

    while t < t_max:
        r, th, vr, vt = st
        alt = r - body["R"]
        h_asl = max(0.0, alt) + max(0.0, elevation_m)
        rho, p_amb, a_snd, vwind = atmosphere(h_asl, body, atm_disp,
                                              wind_disp, live_shear)
        env = (rho, p_amb, a_snd, vwind)
        v_air_t = vt - veh.v_rot * (r / body["R"]) - vwind
        v_air = math.hypot(vr, v_air_t)
        q = 0.5 * rho * v_air * v_air
        peak_q = max(peak_q, q)
        stage = veh.cur()

        eps_n = max(0.0, min(1.0, math.log(stage["eps"] / 8.0)
                             / math.log(15.0)))
        isp_vac = stage["isp_base"] * (0.91 + 0.13 * eps_n)
        loss = max(0.0, min(0.72, (p_amb / 101325.0)
                            * (0.045 + 0.0072 * stage["eps"])))
        fmax_kn = stage["engines"] * stage["f_vac_kn"] * (1.0 - loss) \
            * thrust_disp
        telem = {
            "phase": "ascent", "body_id": "earth", "t": t,
            "alt_m": alt, "r_m": r, "body_radius_m": body["R"],
            "body_mu_m3_s2": body["mu"], "body_g_ms2": body["g0"],
            "local_g_ms2": body["mu"] / (r * r), "rot_vel_ms": veh.v_rot,
            "target_alt_m": target_alt_m, "downrange_m": th * body["R"],
            "v_radial_ms": vr, "v_tangential_ms": vt,
            "v_rel_tangential_ms": v_air_t, "v_surface_ms": v_air,
            "v_air_ms": v_air, "wind_shear_ms": vwind,
            "orbital_speed_ms": math.sqrt(body["mu"] / r),
            "speed_ms": math.hypot(vr, vt),
            "mach": v_air / a_snd, "dyn_pressure_pa": q,
            "max_q_limit_pa": bp["fairing"]["max_q_pa"],
            "atm_pressure_pa": p_amb,
            "mass_t": veh.mass / 1000.0, "stage_idx": veh.stage_idx,
            "stage_fuel_t": veh.prop[veh.stage_idx],
            "engine_count": stage["engines"],
            "single_engine_thrust_kn": stage["f_vac_kn"],
            "min_throttle": 0.32, "max_thrust_kn": fmax_kn,
            "isp_eff_s": isp_vac * (1.0 - loss),
            "nozzle_eps": stage["eps"],
            "fairing_attached": 1 if veh.fairing_attached else 0,
        }
        g = fmax_kn * 1000.0 * max(0.32, veh.throttle) / veh.mass / 9.81 \
            if veh.throttle > 0 else 0.0
        peak_g = max(peak_g, g)
        if q > bp["fairing"]["max_q_pa"]:
            result = {"outcome": "rud_max_q", "t": t}
            break
        if g > 13.0:
            result = {"outcome": "rud_axial_load", "t": t}
            break
        if veh.stage_idx >= len(bp["stages"]):
            result = {"outcome": "no_stage", "t": t}
            break

        cmd = step_fn(telem, mem) or {}
        veh.throttle = cmd.get("throttle", veh.throttle)
        if "pitch_deg" in cmd:
            veh.pitch_deg = max(-90.0, min(90.0, cmd["pitch_deg"]))
        if "active_engines" in cmd:
            veh.active_engines = max(
                1, min(stage["engines"], int(cmd["active_engines"])))
        if cmd.get("stage_sep") and veh.stage_idx == 0 \
                and veh.prop[0] <= 0.5:
            veh.stage_sep()
        if cmd.get("fairing_jettison"):
            veh.jettison_fairing()

        # orbital elements for SECO check
        E = 0.5 * (vr * vr + vt * vt) - body["mu"] / r
        h = r * vt
        if veh.throttle < 0.01 and E < 0.0:
            e2 = 1.0 + 2.0 * E * h * h / (body["mu"] ** 2)
            e = math.sqrt(max(0.0, e2))
            a = -body["mu"] / (2.0 * E)
            apo = a * (1.0 + e) - body["R"]
            peri = a * (1.0 - e) - body["R"]
            tgt = max(target_alt_m, body["atm_top_m"] + 35_000.0)
            if (peri >= body["min_safe_peri_m"] and e < 0.22
                    and apo < 4.0 * tgt):
                result = {"outcome": "success", "t": t, "apo_m": apo,
                          "peri_m": peri, "e": e}
                break

        k1 = deriv(st, veh, body, env)
        s2 = tuple(st[i] + 0.5 * dt * k1[i] for i in range(4)) + \
            (veh.mass,)
        veh_mass_save = veh.mass
        veh.mass += 0.5 * dt * k1[4]
        k2 = deriv(s2[:4], veh, body, env)
        s3 = tuple(st[i] + 0.5 * dt * k2[i] for i in range(4)) + \
            (veh.mass,)
        veh.mass = veh_mass_save + 0.5 * dt * k2[4]
        k3 = deriv(s3[:4], veh, body, env)
        s4 = tuple(st[i] + dt * k3[i] for i in range(4)) + (veh.mass,)
        veh.mass = veh_mass_save + dt * k3[4]
        k4 = deriv(s4[:4], veh, body, env)
        st = tuple(st[i] + dt * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) / 6.0
                   for i in range(4))
        veh.mass = veh_mass_save + dt * (k1[4] + 2 * k2[4] + 2 * k3[4]
                                         + k4[4]) / 6.0
        veh.prop[veh.stage_idx] = max(
            0.0, veh.prop[veh.stage_idx]
            - dt * (k1[4] + 2 * k2[4] + 2 * k3[4] + k4[4]) / 6.0 / -1000.0)
        if collect:
            telem_out.append(telem)
        t += dt

        if r < body["R"] - 100.0:
            result = {"outcome": "impact", "t": t}
            break

    result.update({"peak_q_pa": peak_q, "peak_g": peak_g,
                   "mass_final_t": veh.mass / 1000.0,
                   "prop_remaining_t": sum(veh.prop)})
    if collect:
        result["telemetry"] = telem_out
    return result
