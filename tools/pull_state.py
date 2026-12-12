"""Pull whoami + catalog + full state into swarm/state/ for the planner.

Run: python tools/pull_state.py   (needs .env credentials)
Note: /v1/company/state is a metered cold-recovery resync (1 free per 32
ticks) — pulled only when --full is passed.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from swarm.client import Client

STATE = Path(__file__).resolve().parent.parent / "swarm" / "state"


def main() -> None:
    load_dotenv(STATE.parent.parent / ".env")
    cli = Client()
    STATE.mkdir(parents=True, exist_ok=True)

    whoami = cli.whoami()
    (STATE / "whoami.json").write_text(json.dumps(whoami, indent=2))
    print(f"whoami: cash={whoami.get('cash_usd')} "
          f"spaceport={whoami.get('home_spaceport_id')}")

    catalog = cli.catalog()
    (STATE / "catalog.json").write_text(json.dumps(catalog))
    print(f"catalog: {len(json.dumps(catalog))} bytes")

    if "--full" in sys.argv:
        st = cli.state()
        (STATE / "company_state.json").write_text(json.dumps(st))
        print("company_state: pulled (metered)")


if __name__ == "__main__":
    main()
