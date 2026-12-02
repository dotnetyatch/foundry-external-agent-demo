"""telemetry.py

WHAT: Sends this agent's OpenTelemetry traces to Application Insights, labelled with an agent ID.
WHY:  The agent runs on YOUR machine, not in Foundry. Foundry can only show and evaluate what it
      can find in the Application Insights resource connected to the project, and it finds it by
      matching the gen_ai.agent.id attribute on each span.
GOAL: One call (setup_tracing) makes every agent run show up in Foundry's trace view.

IMPORTANT: call setup_tracing() BEFORE importing the agent framework code you want instrumented.
"""
import os

from dotenv import load_dotenv

load_dotenv()

# Record prompts and replies on the spans, in the format Foundry's evaluators read.
# Without message content, quality evaluators have nothing to score. Use synthetic data only.
os.environ.setdefault("AZURE_EXPERIMENTAL_ENABLE_GENAI_TRACING", "true")
os.environ.setdefault("OTEL_SEMCONV_STABILITY_OPT_IN", "gen_ai_latest_experimental")
os.environ.setdefault("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "SPAN_AND_EVENT")

AGENT_NAME = os.environ.get("AGENT_NAME", "inbox-triage-demo")
OTEL_AGENT_ID = os.environ.get("OTEL_AGENT_ID", f"{AGENT_NAME}-v1")


def setup_tracing() -> None:
    from microsoft.opentelemetry import use_microsoft_opentelemetry

    use_microsoft_opentelemetry(
        enable_azure_monitor=True,
        azure_monitor_connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"],
        sampling_ratio=1.0,
        enable_sensitive_data=True,  # demo only: records the (synthetic) emails and replies
        instrumentation_options={
            "agent-framework": {
                "enabled": True,
                "agent_id": OTEL_AGENT_ID,
                "agent_name": AGENT_NAME,
            },
        },
    )


def flush() -> None:
    """Short scripts can exit before the exporter has sent everything, so send it now."""
    from opentelemetry import trace

    provider = trace.get_tracer_provider()
    if hasattr(provider, "force_flush"):
        provider.force_flush()
