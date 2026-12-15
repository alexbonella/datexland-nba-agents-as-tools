"""Reliability knobs shared by every specialist agent's tools. Ported from
01-nba-bedrock-agent (see DECISIONS.md)."""

# Per-specialist-agent turn cap (Strands `limits={"turns": ...}`).
MAX_ITERATIONS = 5

MAX_RETRIES = 2
TOOL_TIMEOUT_SECONDS = 10

# Hard ceiling on get_games_range's (start_date, end_date) span, in distinct
# calendar dates. Enforced in code regardless of what the system prompt
# asks the model to do.
MAX_RANGE_DAYS = 14

# Pause between successive nba_api calls inside a single tool's internal
# loop (get_games_range over dates, compare_players over players).
# nba_api is unofficial, free, and has no documented rate limit — this is
# deliberate etiquette toward stats.nba.com, not a correctness requirement.
NBA_API_REQUEST_DELAY_SECONDS = 0.4
