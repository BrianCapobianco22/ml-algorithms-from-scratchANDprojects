# WHAT DOES run_call.py DO?
# I use this script to launch one test at a time.
#
# 1. Read the scenario I select, such as "ambiguous".
# 2. Load the LiveKit settings from .env.
# 3. Generate a unique room name for this call.
# 4. Send the scenario to the LiveKit worker running caller.py.
#    That worker places the actual phone call.
#
# Terminal 1: python caller.py dev
# Terminal 2: python run_call.py ambiguous

import argparse
import asyncio
import json
from uuid import uuid4

from dotenv import load_dotenv
from livekit import api

from scenarios import SCENARIOS


async def dispatch(scenario):
    # Load the LiveKit settings from .env.
    load_dotenv()
    # Give each test call its own room so its results stay together.
    room = f"{scenario}-{uuid4().hex[:12]}"
    async with api.LiveKitAPI() as client:
        # Send the test name to caller.py through LiveKit.
        await client.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name="patient-caller",
                room=room,
                metadata=json.dumps({"scenario": scenario}),
            )
        )
    # Show where the call results will go.
    print(f"Dispatched {scenario}. Output: artifacts/{room}/")


if __name__ == "__main__":
    # Read the test name from the command line, like "weekend".
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=SCENARIOS)
    args = parser.parse_args()
    asyncio.run(dispatch(args.scenario))
