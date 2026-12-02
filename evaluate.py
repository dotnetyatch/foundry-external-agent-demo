"""evaluate.py   (step 3: score the traces)

WHAT: Runs Foundry's built-in evaluators over the traces already in Application Insights.
WHY:  No dataset to build and no requests to replay: Foundry reads the recorded conversations
      (query, response, tool definitions) from the invoke_agent spans.
GOAL: Quality scores for real agent behavior, produced without touching the agent.

Needs: spans that record message content (telemetry.py turns that on), and a judge model
deployment. Trace evaluation is a preview feature. Results from five traces are illustrative only.
"""
import os
import time

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import TestingCriterionAzureAIEvaluator
from azure.identity import AzureCliCredential

import telemetry

JUDGE_MODEL = os.environ["FOUNDRY_MODEL"]
LOOKBACK_HOURS = int(os.environ.get("TRACE_LOOKBACK_HOURS", "2"))

CRITERIA = [
    TestingCriterionAzureAIEvaluator(
        type="azure_ai_evaluator",
        name="coherence",
        evaluator_name="builtin.coherence",
        data_mapping={"query": "{{item.query}}", "response": "{{item.response}}"},
        initialization_parameters={"model": JUDGE_MODEL},
    ),
    TestingCriterionAzureAIEvaluator(
        type="azure_ai_evaluator",
        name="intent_resolution",
        evaluator_name="builtin.intent_resolution",
        data_mapping={
            "query": "{{item.query}}",
            "response": "{{item.response}}",
            "tool_definitions": "{{item.tool_definitions}}",
        },
        initialization_parameters={"model": JUDGE_MODEL},
    ),
]


def main() -> None:
    credential = AzureCliCredential()
    with AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project:
        client = project.get_openai_client()

        evaluation = client.evals.create(
            name="Inbox triage demo: trace evaluation",
            data_source_config={"type": "azure_ai_source", "scenario": "traces"},
            testing_criteria=CRITERIA,
        )
        run = client.evals.runs.create(
            eval_id=evaluation.id,
            name="inbox-triage-trace-run",
            data_source={
                "type": "azure_ai_traces",
                "agent_id": telemetry.OTEL_AGENT_ID,
                "max_traces": 20,
                "lookback_hours": LOOKBACK_HOURS,
            },
        )
        print(f"Evaluation run started: {run.id}")

        deadline = time.time() + 15 * 60
        while run.status not in ("completed", "failed", "canceled") and time.time() < deadline:
            time.sleep(10)
            run = client.evals.runs.retrieve(run_id=run.id, eval_id=evaluation.id)
            print(f"  status: {run.status}")

        print(f"\nFinal status : {run.status}")
        print(f"Result counts: {getattr(run, 'result_counts', None)}")
        print(f"Report       : {getattr(run, 'report_url', None)}")

        try:
            for item in client.evals.runs.output_items.list(run_id=run.id, eval_id=evaluation.id):
                print(f"\n- item {getattr(item, 'id', '')}: {getattr(item, 'status', '')}")
                for result in getattr(item, "results", None) or []:
                    print(f"    {result}")
        except Exception as ex:  # noqa: BLE001  (the report link above always works)
            print(f"(Could not list item details: {type(ex).__name__}. Use the report link.)")


if __name__ == "__main__":
    main()
