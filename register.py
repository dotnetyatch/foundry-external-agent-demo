"""register.py   (step 2: tell Foundry this agent exists)

WHAT: Creates a registration record in your Foundry project for an agent that runs elsewhere.
WHY:  Without it, the traces still reach Application Insights, but Foundry's agent trace view and
      trace evaluations don't know which spans belong to which agent. Foundry stores only this
      small record. It does not host, proxy or invoke your agent.
GOAL: Link the spans (matched by gen_ai.agent.id) to a named agent in the Foundry portal.

Run it after run_emails.py. Re-running creates a new version of the same registration.
"""
import os

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import ExternalAgentDefinition
from azure.identity import AzureCliCredential

import telemetry  # loads .env and defines the agent name and ID


def open_project() -> AIProjectClient:
    settings = dict(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=AzureCliCredential())
    try:
        # Microsoft's docs (last updated September 2026) still mark registration as preview and ask for this
        # opt-in. The Ignite 2026 post calls it generally available. If your SDK rejects the argument,
        # the fallback below drops it.
        return AIProjectClient(**settings, allow_preview=True)
    except TypeError:
        return AIProjectClient(**settings)


def main() -> None:
    with open_project() as project:
        registered = project.agents.create_version(
            agent_name=telemetry.AGENT_NAME,
            definition=ExternalAgentDefinition(otel_agent_id=telemetry.OTEL_AGENT_ID),
        )
        saved = project.agents.get_version(agent_name=registered.name, agent_version=registered.version)
        print(f"Registered agent : {saved.name} (version {registered.version})")
        print(f"OpenTelemetry ID : {saved.definition.otel_agent_id}")
    print("\nNow open the Foundry portal: Build > Agents > your agent > Traces.")


if __name__ == "__main__":
    main()
