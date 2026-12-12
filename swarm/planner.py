"""PlanetaryHuman long-horizon planner.

Launches a Claude Code dynamic workflow (via claude-agent-sdk) that reads the
civilization graph + live catalog and emits a verified, ranked bootstrap plan
to swarm/out/bootstrap_plan.json.

Requires ANTHROPIC_API_KEY in .env (Console credits). Run:
    python -m swarm.planner
"""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "swarm" / "state"
OUT = ROOT / "swarm" / "out"

MODEL = "claude-fable-5-2"


async def main() -> None:
    load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY missing — fill .env from Console")

    STATE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for f in ("catalog.json", "whoami.json"):
        if not (STATE / f).exists():
            raise SystemExit(f"missing swarm/state/{f} — run tools/pull_state.py first")

    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

    prompt = (ROOT / "swarm" / "prompts" / "bootstrap_plan.md").read_text()
    async for msg in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            model=MODEL,
            cwd=str(ROOT),
            allowed_tools=["Workflow", "Read", "Write", "Bash", "Glob", "Grep"],
            permission_mode="bypassPermissions",
        ),
    ):
        if isinstance(msg, ResultMessage):
            print(msg.result)


if __name__ == "__main__":
    asyncio.run(main())
