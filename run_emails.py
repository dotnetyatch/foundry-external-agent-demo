"""run_emails.py   (step 1: generate traces)

WHAT: Sends the five emails to the agent, one at a time.
WHY:  Each call produces one trace in Application Insights: the model call, the tool call, the reply.
GOAL: Real telemetry to look at in Foundry. Run it, then wait 2 to 5 minutes for ingestion.
"""
import asyncio

import telemetry

telemetry.setup_tracing()  # must run BEFORE the agent code is imported

from agent import build_agent  # noqa: E402
from emails import EMAILS, as_text  # noqa: E402


async def main() -> None:
    agent = build_agent()
    for number, email in enumerate(EMAILS, start=1):
        print(f"[{number}/{len(EMAILS)}] {email['subject']}")
        print(f"    {await agent.run(as_text(email))}\n")

    telemetry.flush()
    print(f"Done. Agent ID on the spans: {telemetry.OTEL_AGENT_ID}")
    print("Traces usually appear in Foundry within 2 to 5 minutes.")


if __name__ == "__main__":
    asyncio.run(main())
