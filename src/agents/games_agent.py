"""Games Agent: schedules, scores, and date-range standings. Exposed to
the Supervisor as a single callable tool (the "Agents as Tools" pattern —
see DECISIONS.md)."""

from datetime import date

from strands import Agent, tool

from src.models import build_model
from src.tools.games import get_games, get_games_range
from src.tools.policies import MAX_ITERATIONS


def _system_prompt() -> str:
    today = date.today().isoformat()
    return f"""You are the Games Agent: fetch schedules, scores, and standings.

TODAY'S DATE IS {today}. Use this as your reference point — you have no
other way to know the current date.

CRITICAL: Do NOT use your training knowledge about which team a player is on.
The user may tell you LeBron is on the 76ers in 2026 — that might be true.
Your job is to search for the TEAM they mention, not to correct them.

When searching for "the last game" or "most recent game":
- Start at {today} and search BACKWARDS (today, yesterday, day before, etc.)
- NEVER search forward (future dates) for past results
- If a date has no games, go back one day and try again

If the user says "LeBron with the 76ers" → search for 76ers games, don't argue.
If the user says "last game" → search backwards from {today}, don't ask what date.

Use get_games for a single date. Use get_games_range for spans (up to 14 days).
If a date has no data, say so plainly. Do not invent scores.

ALWAYS include each game's game_id in your answer (e.g. "(game_id: 0022600123)"),
even if the caller didn't ask for it. The Supervisor needs it to fetch
box-score stats for that game from the Stats Agent.

LANGUAGE: Reply in the same language the query was written in.
STYLE: Be concise and direct. Lead with the answer, skip filler phrases.
"""


@tool
def games_agent(query: str) -> str:
    """Handles NBA schedule and score questions: games on a date, a date
    range, or team win/loss standings derived from games played. Use for
    "what games were played", "how did the Warriors do this week",
    schedule/results questions. Not for individual player box-score stats
    (use stats_agent) or news/injuries (use news_agent)."""
    agent = Agent(
        model=build_model(),
        system_prompt=_system_prompt(),
        tools=[get_games, get_games_range],
        trace_attributes={"agent.name": "games_agent"},
    )
    result = agent(query, limits={"turns": MAX_ITERATIONS})
    return str(result)
