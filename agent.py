"""agent.py

WHAT: A deliberately tiny agent: reads a support email, looks the customer up with one tool,
      and answers in a few sentences.
WHY:  The point of this demo is the traces and evaluations around the agent, not the agent. One
      agent with one tool is enough to produce interesting spans: a model call, a tool call, a reply.
GOAL: Something to observe. (A single agent is also on purpose: tracing for multi-step workflow
      agents is still in preview.)
"""
import json
import os

from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

from telemetry import AGENT_NAME, OTEL_AGENT_ID

_ACCOUNTS = {
    "fabrikam": {"plan": "Enterprise", "status": "active"},
    "contoso": {"plan": "Standard", "status": "active"},
    "northwind": {"plan": "Standard", "status": "suspended"},
}


@tool(approval_mode="never_require")
def lookup_account(company: str) -> str:
    """Look up a customer's plan and account status by company name."""
    record = _ACCOUNTS.get(company.strip().lower())
    return json.dumps(record or {"error": f"No customer named '{company}'"})


INSTRUCTIONS = (
    "You are a support triage assistant for Tailspin Software. "
    "For each email: identify the customer's company from the signature or the sender's domain "
    "(a free email domain such as gmail.com names no company). "
    "If you know the company, call lookup_account. Never guess account details. "
    "Then reply in at most three sentences: the category (billing, access, integration or other), "
    "the urgency (low, medium, high or critical), and whether a person must review before any reply is sent."
)


def build_agent() -> Agent:
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["FOUNDRY_MODEL"],
        credential=AzureCliCredential(process_timeout=60),
    )
    # A FIXED id matters. Left alone, Agent Framework invents a new random id on every run and stamps
    # that on the spans as gen_ai.agent.id, so Foundry could never match the traces to a registration.
    return Agent(
        client=client,
        id=OTEL_AGENT_ID,
        name=AGENT_NAME,
        instructions=INSTRUCTIONS,
        tools=[lookup_account],
    )