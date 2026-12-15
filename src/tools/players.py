"""compare_players: per-game performance comparison for named NBA players,
resolved to active players, with win/loss record precomputed. Ported from
01-nba-bedrock-agent, dropping its Lambda-execution-deadline bookkeeping
(not applicable outside Lambda — see DECISIONS.md).

Soft limit, not a hard one: comparing more than 5 players still works, just
with a "notice" field (see DECISIONS.md for why this differs from
get_games_range's hard 14-day cap).

The agent never sees raw nba_api JSON shapes — only this normalized
contract.
"""

import time
from datetime import date as date_cls

from nba_api.stats.static import players as static_players
from strands import tool

from src.tools import InvalidToolArgument
from src.tools._nba_api_client import fetch_player_game_log
from src.tools.policies import NBA_API_REQUEST_DELAY_SECONDS, TOOL_TIMEOUT_SECONDS
from src.tools.retry import ToolExecutionError, retry

_SEASON_TYPES = {"Pre Season", "Regular Season", "Playoffs"}

_SUGGESTED_MAX_PLAYERS = 5


@tool
def compare_players(
    players: list[str], season_type: str = "Pre Season"
) -> dict:
    """Compare NBA players' per-game performance this season, by name.

    Works best with 2-5 players (3 is often the sweet spot for a clear
    comparison). More than 5 is still processed in full — not rejected —
    but the result carries a "notice" you should mention to the user in a
    friendly, non-blocking way.

    Args:
        players: Player names, e.g. ["Stephen Curry", "LeBron James"].
            Each name is resolved to exactly one active NBA player; an
            unmatched or ambiguous name raises an error naming the problem.
        season_type: One of "Pre Season", "Regular Season", "Playoffs".
            Defaults to "Pre Season".

    Returns:
        A dict with "players" (per-player summary: name, games_played,
        ppg, rpg, apg, "wins"/"losses"/"record" — already tallied, use
        directly, do not re-count the "games" list yourself — and a
        "games" list of individual game lines), "failed_players" (names
        whose data could not be fetched after retries), and "notice"
        (present only when more than 5 players were requested).
    """
    if season_type not in _SEASON_TYPES:
        raise InvalidToolArgument(
            f"season_type must be one of {sorted(_SEASON_TYPES)}, "
            f"got {season_type!r}"
        )

    season = _current_nba_season()

    summaries = []
    failed_players = []
    for index, name in enumerate(players):
        if index > 0:
            time.sleep(NBA_API_REQUEST_DELAY_SECONDS)

        player = _resolve_player(name)
        try:
            summaries.append(_player_summary(player, season, season_type))
        except ToolExecutionError:
            failed_players.append(player["full_name"])

    result = {"players": summaries}
    if failed_players:
        result["failed_players"] = failed_players
    if len(players) > _SUGGESTED_MAX_PLAYERS:
        result["notice"] = (
            f"{len(players)} players were requested. Comparisons stay "
            f"clearest with up to {_SUGGESTED_MAX_PLAYERS} (3 is often "
            "ideal) — all requested players are included below, but "
            "consider narrowing the list for a clearer comparison."
        )
    return result


def _resolve_player(name: str) -> dict:
    found = static_players.find_players_by_full_name(name)
    matches = [p for p in found if p["is_active"]]
    if not matches:
        raise InvalidToolArgument(
            f"no active NBA player found matching {name!r}"
        )
    if len(matches) > 1:
        options = ", ".join(m["full_name"] for m in matches)
        raise InvalidToolArgument(
            f"{name!r} matches multiple active players ({options}); "
            "use a more specific name"
        )
    return matches[0]


def _player_summary(player: dict, season: str, season_type: str) -> dict:
    rows = retry(
        lambda: fetch_player_game_log(
            player["id"], season, season_type, TOOL_TIMEOUT_SECONDS
        ),
        tool_name="compare_players",
        arguments={
            "player": player["full_name"],
            "season": season,
            "season_type": season_type,
        },
    )

    games = [
        {
            "game_id": row["Game_ID"],
            "date": row["GAME_DATE"],
            "matchup": row["MATCHUP"],
            "result": row["WL"],
            "minutes": row["MIN"],
            "points": row["PTS"],
            "rebounds": row["REB"],
            "assists": row["AST"],
        }
        for row in rows
    ]

    games_played = len(games)

    def _avg(key: str) -> float:
        if not games_played:
            return 0.0
        return round(sum(g[key] for g in games) / games_played, 1)

    wins = sum(1 for g in games if g["result"] == "W")
    losses = games_played - wins

    return {
        "name": player["full_name"],
        "games_played": games_played,
        "ppg": _avg("points"),
        "rpg": _avg("rebounds"),
        "apg": _avg("assists"),
        "wins": wins,
        "losses": losses,
        "record": f"{wins}-{losses}",
        "games": games,
    }


def _current_nba_season(today: date_cls | None = None) -> str:
    """NBA seasons are labeled by their starting year, e.g. games from
    October 2026 through mid-2027 are the "2026-27" season. Computed from
    the real wall-clock date, not asked of the model."""
    today = today or date_cls.today()
    start_year = today.year if today.month >= 7 else today.year - 1
    return f"{start_year}-{str(start_year + 1)[-2:]}"
