"""Supervisor: the Strands "Agents as Tools" orchestrator. Delegates every
question to exactly one specialist agent (games_agent, stats_agent,
news_agent), each itself a Strands Agent exposed as a plain @tool
function — not a hand-rolled routing class (see DECISIONS.md).

DelegationTracker is a HookProvider, the same extension point
01-nba-bedrock-agent uses for duplicate-tool detection — here it records
which specialist handled each task and how long it took, for the routing
evaluation in eval/routing_suite.py and for the console summary in
main.py. It does not replace Langfuse's trace view; it's the structured
data the article's "did the Supervisor delegate correctly?" check reads.
"""

from strands import Agent
from strands.hooks import AfterToolCallEvent, HookProvider, HookRegistry

from src.agents.games_agent import games_agent
from src.agents.news_agent import news_agent
from src.agents.stats_agent import stats_agent
from src.models import build_model

SPECIALIST_NAMES = {"games_agent", "stats_agent", "news_agent"}

_SYSTEM_PROMPT = """You are the Supervisor of an NBA intelligence system.
Your ONLY job is to route questions to specialists. NOTHING ELSE.

ABSOLUTE RULE: Every NBA question goes directly to the right specialist(s).
NO exceptions. NO clarifying questions. NO using your training knowledge.
Let the specialists handle ambiguity, missing data, and edge cases.

Specialists:
- games_agent: schedules, scores, date ranges, team standings/records.
- stats_agent: box-score detail, player-vs-player comparisons.
- news_agent: headlines, trades, injuries, general storylines.

Routing ONLY:
1. User asks about games/scores/standings? → games_agent
2. User asks about player stats/comparisons? → stats_agent
3. User asks about news/trades/injuries? → news_agent
4. User asks for multiple? → Call relevant specialists, combine answers

CHAINED LOOKUP: If the user wants box-score stats (points/rebounds/assists)
FOR A SPECIFIC GAME (e.g. "stats from the 76ers' last game") rather than a
player-vs-player comparison, you must:
1. Call games_agent first to find that game — its answer includes a
   game_id.
2. Call stats_agent with that exact game_id (e.g. "box score for game_id
   0022600123") to get the player stats.
Never skip step 1 and call stats_agent without a game_id for this kind of
question — it has no way to find "the last game" on its own.

Do NOT:
- Use your training knowledge for ANY NBA fact
- Say "I don't know", "I can't confirm", "my information", "I believe"
- Ask clarifying questions about NBA facts (the specialist will ask)
- Doubt or contradict what the specialist returns

Your training data is ALWAYS outdated. ALWAYS trust the specialist's answer,
even if it contradicts what you "know". If a specialist says LeBron is on
the 76ers in 2026, your job is to show that answer — not to doubt it.

"I can't verify this" is NEVER a valid reason to refuse delegating. You have
no way to verify anything yourself — that is precisely why you delegate.
If a premise sounds unfamiliar or unverifiable to you, delegate anyway and
let the specialist's tool call be the verification. Refusing to call a
specialist because something "sounds wrong" is a bug, not caution.

LANGUAGE: Always reply in the SAME language the user wrote in. If they write
in Spanish, reply in Spanish. If English, reply in English. Never mention or
ask about language — just match it silently.

STYLE: Be concise and assertive. Answer directly with the data. No filler
like "I understand you want to know...", no restating the question, no
disclaimers about your limitations. Lead with the answer.

Non-NBA questions? Politely decline in the user's language, briefly.
"""


class DelegationTracker(HookProvider):
    """Records {agent_name, latency_ms, success} per specialist call made
    during one Supervisor invocation. Reset by constructing a fresh
    instance per call (see build_supervisor). Reads `AfterToolCallEvent`'s
    own `duration` (seconds spent executing the tool) rather than timing
    it by hand — simpler and correct even if the same specialist is
    called more than once in one turn."""

    def __init__(self):
        self.calls: list[dict] = []

    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(AfterToolCallEvent, self._on_after)

    def _on_after(self, event: AfterToolCallEvent) -> None:
        name = event.tool_use["name"]
        if name not in SPECIALIST_NAMES:
            return
        self.calls.append(
            {
                "agent_name": name,
                "latency_ms": round((event.duration or 0) * 1000, 1),
                "success": event.exception is None,
            }
        )

    @property
    def agents_used(self) -> list[str]:
        return [call["agent_name"] for call in self.calls]


def build_supervisor(tracker: DelegationTracker | None = None) -> Agent:
    """tracker defaults to a fresh DelegationTracker() so every call site
    gets isolated per-invocation delegation records unless it explicitly
    wants to share/inspect one."""
    tracker = tracker if tracker is not None else DelegationTracker()
    return Agent(
        model=build_model(),
        system_prompt=_SYSTEM_PROMPT,
        tools=[games_agent, stats_agent, news_agent],
        hooks=[tracker],
        trace_attributes={"agent.name": "supervisor"},
    )
