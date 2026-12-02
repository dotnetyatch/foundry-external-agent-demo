# See your own agent in Foundry: external-agent traces and evaluations

# Foundry external agent demo

A small Microsoft Agent Framework agent that runs on your own machine, yet shows up in Microsoft Foundry: its runs appear in Foundry's trace view and get scored by Foundry's built-in evaluators. Nothing is hosted in Foundry.

I wanted the smallest honest example of an agent that lives outside Foundry but still gets Foundry's tracing and evaluation.

This is to demonstrate the announcement from #MSIgnite2026 
https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026/#external-agent-registration-is-generally-available-(ga)

## What it does

- A support-triage agent reads five sample emails, looks the customer up with one tool, and answers with a category, an urgency, and whether a person should review.
- Every run is sent as an OpenTelemetry trace to Application Insights.
- You register the agent in your Foundry project, then browse its traces in the portal.
- Foundry scores the recorded runs with a judge model (coherence and intent resolution).

## How it fits together

```
 your machine                    Azure
 +--------------+  OpenTelemetry  +----------------------+      +--------------------------+
 | agent + tool | --------------> | Application Insights | ---> | Foundry project          |
 +--------------+                 +----------------------+      | registration, traces,    |
                                                                | evaluation               |
                                                                +--------------------------+
```

Each span carries an agent ID (`gen_ai.agent.id`). The registration names the same ID, and that is how Foundry matches traces to the agent.

## Setup

**You need**

- Python 3.11 or newer and the Azure CLI
- A Foundry project with Application Insights connected, and a chat model deployed
- Roles: **Foundry User** on the project, **Reader** or **Monitoring Reader** on the Application Insights resource, and **Reader** on that resource for the project's managed identity (evaluation reads the traces through it)

**Install**

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
az login
```

**Configure `.env`**

| Setting | Where to find it |
| --- | --- |
| `FOUNDRY_PROJECT_ENDPOINT` | Your project's overview page in the Foundry portal |
| `FOUNDRY_MODEL` | The name of your chat model deployment |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Foundry portal: Manage > Project details > Connected resources, then open the Application Insights resource. Or its Overview page in the Azure portal. |
| `AGENT_NAME`, `OTEL_AGENT_ID` | Leave the defaults, or choose your own. The traces and the registration must use the same ID. |

## Run

```bash
python run_emails.py     # 1. sends the five emails through the agent and emits traces
python register.py       # 2. registers the agent in your Foundry project
```

Wait two to five minutes for the telemetry to land, then open **Build > Agents > inbox-triage-demo > Traces** in the Foundry portal.

```bash
python evaluate.py       # 3. scores the recorded traces
```

The script prints the run status, the pass and fail counts, and a report link. Open the link for the readable per-trace view: the email, the reply, each score and the judge's reasoning.

## Files

| File | What it does |
| --- | --- |
| `telemetry.py` | Turns on tracing and sets the agent ID |
| `agent.py` | The agent and its one tool |
| `emails.py` | The five sample emails |
| `run_emails.py` | Sends the emails through the agent |
| `register.py` | Registers the external agent in Foundry |
| `evaluate.py` | Runs the trace evaluation |

## Notes

- The emails are synthetic. Prompts and replies are recorded on the spans so the evaluators can read them, so don't point this at real customer data.
- You may see a `DeprecationWarning` about the Evals API from the OpenAI client library while evaluating. The evaluation itself runs against Foundry's endpoint.