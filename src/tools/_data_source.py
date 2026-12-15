"""Which NBA data source games.py and game_stats.py should use. Decided
entirely by execution context (an env var), never by the model — the LLM
only ever sees get_games/get_game_stats, never a "which source" choice.
Ported from 01-nba-bedrock-agent (see DECISIONS.md)."""

import os


def get_data_source() -> str:
    """"nba_api" (default, free, no key needed) or "sportradar" (set via
    NBA_AGENT_DATA_SOURCE). Read at call time, not import time, so tests
    can monkeypatch this per-test without reload tricks."""
    return os.environ.get("NBA_AGENT_DATA_SOURCE", "nba_api")
