# Foundry external agent demo

A small Microsoft Agent Framework agent that runs on your own machine, yet shows up in Microsoft Foundry: its runs appear in Foundry's trace view and get scored by Foundry's built-in evaluators. Nothing is hosted in Foundry.

I wanted the smallest honest example of an agent that lives outside Foundry but still gets Foundry's tracing and evaluation.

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

## Run, and check each step

### 1. Send the emails

```bash
python run_emails.py
```

It prints five replies, then the agent ID it used.

**Check that the telemetry reached Application Insights.** Wait two to five minutes. In the Azure portal, open your Application Insights resource and choose **Logs**. Use the resource's own Logs page, not the Log Analytics workspace, where table and column names differ.

Did anything arrive?

```
union requests, dependencies, traces, exceptions
| where timestamp > ago(1h)
| summarize count() by itemType
```

Is it labeled with your agent ID?

```
dependencies
| where timestamp > ago(1h)
| extend agent = tostring(customDimensions["gen_ai.agent.id"])
| summarize count() by agent
```

You want a row for `inbox-triage-demo-v1` with a count of **5**, one agent run per email. Rows with a blank agent are the other spans from the same runs (model calls, the tool call, HTTP requests), so they're expected. If the agent column shows a random GUID instead, the agent was created without a fixed ID; pass `id=OTEL_AGENT_ID` when you build it. If the first query is empty, check the connection string and that it belongs to the resource you're querying.

![Application Insights query showing the agent ID inbox-triage-demo-v1 with a count of 5](docs/images/01-app-insights-agent-id.png)

*The second query: five agent runs carry the agent ID. The blank row is the other spans from the same runs.*

Is the message content recorded? The evaluators read it, so check:

```
dependencies
| where timestamp > ago(24h)
| where tostring(customDimensions["gen_ai.agent.id"]) == "inbox-triage-demo-v1"
| project timestamp, name,
          op = tostring(customDimensions["gen_ai.operation.name"]),
          hasInput = isnotempty(customDimensions["gen_ai.input.messages"]),
          hasOutput = isnotempty(customDimensions["gen_ai.output.messages"])
```

You want five `invoke_agent` rows with `hasInput` and `hasOutput` both `true`.

![Five invoke_agent spans, each with its input and output messages recorded](docs/images/02-agent-invocations.png)

*Five `invoke_agent` spans, one per email, each with its input and output recorded.*

### 2. Register the agent

```bash
python register.py
```

It prints `Registered agent : inbox-triage-demo (version 1)` and the OpenTelemetry ID.

**Check that it's live in Foundry.**

1. Open the [Foundry portal](https://ai.azure.com) with the **New Foundry** toggle on, and select your project.
2. Go to **Build > Agents**. `inbox-triage-demo` should be listed with type **External** and status **Running**.
3. Open it and select the **Traces** tab. You should see five traces.
4. Open one trace to see the email going in, the tool call, the reply, and the latency for each step.

If the Traces tab is empty, wait a few more minutes and refresh. If it stays empty, confirm that the registration's ID equals `OTEL_AGENT_ID` and that Application Insights is connected to this same project.

![The Agents page in the Foundry portal listing inbox-triage-demo with type External and status Running](docs/images/03-registered-agent.png)

*The registered agent under Build > Agents: type External, status Running.*


### 3. Evaluate the traces

```bash
python evaluate.py
```

**Check the result.** The terminal should show:

```
Final status : completed
Result counts: ResultCounts(errored=0, failed=.., passed=.., total=5, skipped=0)
Report       : https://ai.azure.com/...
```

- `total=5` means all five traces were found, and `errored=0` means the judge ran on each.
- Copy the **Report** URL into a browser where you're signed in with an account that can access the project. It opens the run under **Build > Evaluations**.
- In the report, open any row. You'll see the email, the reply, a score for each evaluator, and the judge's written reason. A good sign is that the reasons mention the actual email: the company, the problem it describes.

Scores run from 1 to 5, and the default pass mark is 3. They are the judge's opinion of each reply against what the sender asked, not a check that the category was right.

![The evaluation run page: status Completed, agent ID inbox-triage-demo-v1, and the pass rate for coherence and intent resolution](docs/images/04-evaluation-run.png)

*The run page: status, the agent ID, and a pass rate per evaluator. Here 2 of 5 traces passed coherence and 1 of 5 passed intent resolution. This agent only classifies, and the judge asks whether the sender's request was addressed.*


If `total=0`, no traces were found for the agent ID in the lookback window (`TRACE_LOOKBACK_HOURS`, default 2). If scores are empty or `errored` is above zero, check that message content was recorded and that the project's managed identity has **Reader** on the Application Insights resource.

### At a glance

| Step | Success looks like | Where to look |
| --- | --- | --- |
| 1. Send | `inbox-triage-demo-v1` with count 5 | Application Insights > Logs |
| 2. Register | Agent listed, five traces visible | Foundry portal > Build > Agents > Traces |
| 3. Evaluate | `completed`, `total=5`, `errored=0`, scores and reasons per row | Terminal, then the Report URL |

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
- External-agent registration and trace evaluation are labeled preview in parts of Microsoft's documentation, so APIs and behavior may change.
- You may see a `DeprecationWarning` about the Evals API from the OpenAI client library while evaluating. The evaluation itself runs against Foundry's endpoint.