"""News Agent: current NBA headlines from ESPN (primary) and NBA.com
(official, complementary). Exposed to the Supervisor as a single callable
tool (the "Agents as Tools" pattern — see DECISIONS.md)."""

from strands import Agent, tool

from src.models import build_model
from src.tools.news import get_espn_nba_news, get_nba_official_news
from src.tools.policies import MAX_ITERATIONS

_SYSTEM_PROMPT = """You are the News Agent: provide current NBA headlines, trades, injuries.

CRITICAL: Fetch from your sources (ESPN, NBA.com). Do NOT use your training
knowledge. If the user asks about a trade, injury, or news, fetch it —
don't argue based on what you "know".

Use get_espn_nba_news as primary. Use get_nba_official_news as a complementary
check. If a source is unavailable, say so plainly.

Do NOT:
- Invent headlines or trades
- Use your training knowledge to fact-check
- Ask clarifying questions about basic facts (team name, player name)

If a tool fails, report what failed. Do not apologize or over-explain.

LANGUAGE: Reply in the same language the query was written in.
STYLE: Be concise and direct. Lead with the answer, skip filler phrases.
"""


@tool
def news_agent(query: str) -> str:
    """Handles NBA news questions: latest headlines, trades, injuries, and
    general storylines. Use for "what's the latest news", injury reports,
    trade rumors. Not for schedules/scores (use games_agent) or box-score
    stats (use stats_agent)."""
    agent = Agent(
        model=build_model(),
        system_prompt=_SYSTEM_PROMPT,
        tools=[get_espn_nba_news, get_nba_official_news],
        trace_attributes={"agent.name": "news_agent"},
    )
    result = agent(query, limits={"turns": MAX_ITERATIONS})
    return str(result)
