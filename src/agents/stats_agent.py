"""Stats Agent: box-score detail and player comparisons. Exposed to the
Supervisor as a single callable tool (the "Agents as Tools" pattern — see
DECISIONS.md)."""

from datetime import date

from strands import Agent, tool

from src.models import build_model
from src.tools.game_stats import get_game_stats
from src.tools.players import compare_players
from src.tools.policies import MAX_ITERATIONS


def _current_season() -> str:
    today = date.today()
    start_year = today.year if today.month >= 10 else today.year - 1
    return f"{start_year}-{str(start_year + 1)[-2:]}"


def _system_prompt() -> str:
    today = date.today().isoformat()
    season = _current_season()
    return f"""You are the Stats Agent: provide box scores and player comparisons.

TODAY'S DATE IS {today}. The current NBA season is {season}.

CRITICAL: Trust the user's framing. If they say "LeBron with the 76ers",
search for LeBron's stats in that context. Do NOT use your training knowledge
to correct or doubt the user. Your training data is outdated.

For "last game" or recent stats:
- Use compare_players with the season/dates they mention
- If they don't specify a season, use the current season ({season})
- If they say "preseason", use "Pre Season"
- Try to fetch data; if it fails, report what failed plainly

Use get_game_stats for specific game box scores — it requires a game_id,
which the Supervisor should pass you directly (e.g. "box score for game_id
0022600123"). If no game_id is in the query, say plainly that you need one —
you have no way to look up "the last game" yourself.

Use compare_players for player comparisons — it already tallies records.

Do not invent statistics. If a tool fails or a player has no data,
say so plainly. Do not ask clarifying questions about basic facts (team
names, player names).

LANGUAGE: Reply in the same language the query was written in.
STYLE: Be concise and direct. Lead with the answer, skip filler phrases.
"""


@tool
def stats_agent(query: str) -> str:
    """Handles NBA statistics questions: one game's box score (team
    totals, top scorers/rebounders/assists), or a head-to-head comparison
    of named players' per-game stats and win/loss record. Not for
    schedules/scores by date (use games_agent) or news/injuries (use
    news_agent)."""
    agent = Agent(
        model=build_model(),
        system_prompt=_system_prompt(),
        tools=[get_game_stats, compare_players],
        trace_attributes={"agent.name": "stats_agent"},
    )
    result = agent(query, limits={"turns": MAX_ITERATIONS})
    return str(result)
