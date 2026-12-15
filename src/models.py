"""Shared Bedrock model for every agent in this project. Haiku, not
Sonnet — same cost-discipline decision as 01-nba-bedrock-agent (see
DECISIONS.md).

Low temperature (0.2) trades response variety for consistency: this is a
routing/data-retrieval system, not a creative one, and low temperature
reduces how often the model deviates from the system prompt's rules
(e.g. refusing to delegate instead of trusting the specialist)."""

from strands.models import BedrockModel

BEDROCK_MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"


def build_model() -> BedrockModel:
    """Fresh BedrockModel instance per agent — avoids sharing mutable
    config across the Supervisor and specialists."""
    return BedrockModel(model_id=BEDROCK_MODEL_ID, temperature=0.2)
