"""Run flight software through the local RK4 twin.

  python -m sim.run flight_sw/ascent_v1.py            # single flight, seed 0
  python -m sim.run flight_sw/ascent_v1.py --sweep 50 # dispersion sweep
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sim.rk4 import run_flight, starter_lifter


def load_step(path: str):
    ns = {}
    exec(compile(open(path).read(), path, "exec"), ns)
    return ns["step"]


def main() -> None:
    path = sys.argv[1]
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    if "--sweep" in sys.argv:
        seeds = int(sys.argv[sys.argv.index("--sweep") + 1])
    step_fn = load_step(path)
    bp = starter_lifter()

    results = {}
    for seed in range(seeds):
        r = run_flight(step_fn, bp, seed=seed, lat_deg=51.884,
                       elevation_m=250.0)  # earth_vostochny
        results.setdefault(r["outcome"], []).append(r)
        if seeds == 1:
            print(r)
            return
    total = sum(len(v) for v in results.values())
    for outcome, rs in sorted(results.items()):
        print(f"{outcome}: {len(rs)}/{total} "
              f"(t~{sum(r['t'] for r in rs)/len(rs):.0f}s, "
              f"peakQ~{sum(r['peak_q_pa'] for r in rs)/len(rs)/1000:.1f}kPa)")


if __name__ == "__main__":
    main()
