"""get_game_stats: normalized team totals and player statistical leaders
for one NBA game. Ported from 01-nba-bedrock-agent (see DECISIONS.md).

The agent never sees raw nba_api/Sportradar JSON shapes — only this
normalized contract.
"""

import re

from strands import tool

from src.tools import InvalidToolArgument
from src.tools._data_source import get_data_source
from src.tools._nba_api_client import fetch_game_stats
from src.tools._sportradar_client import fetch_game_stats_sportradar
from src.tools.policies import TOOL_TIMEOUT_SECONDS
from src.tools.retry import retry

_GAME_ID_RE = re.compile(r"^\d{10}$")

# Sportradar game ids are UUIDs, not nba_api's 10-digit numeric ids.
_SPORTRADAR_GAME_ID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)

_TOP_N = 3

_STAT_FIELD = {"points": "points", "rebounds": "reboundsTotal", "assists": "assists"}


@tool
def get_game_stats(game_id: str) -> dict:
    """Get team totals and player statistical leaders for one NBA game.

    Args:
        game_id: The game id exactly as returned by get_games. Its format
            depends on the active data source — always pass it through
            unmodified, never construct or guess one.

    Returns:
        A dict with game_id, teams (team totals), top_scorers,
        top_rebounders, and top_assists (each a ranked list of players).
    """
    source = get_data_source()
    pattern = _SPORTRADAR_GAME_ID_RE if source == "sportradar" else _GAME_ID_RE
    if not pattern.match(game_id):
        raise InvalidToolArgument(
            f"game_id {game_id!r} is not a valid id for the active data "
            f"source ({source!r})"
        )

    if source == "sportradar":
        raw = retry(
            lambda: fetch_game_stats_sportradar(game_id, TOOL_TIMEOUT_SECONDS),
            tool_name="get_game_stats",
            arguments={"game_id": game_id, "source": "sportradar"},
        )
        return _build_game_stats_sportradar(raw, game_id)

    raw = retry(
        lambda: fetch_game_stats(game_id, TOOL_TIMEOUT_SECONDS),
        tool_name="get_game_stats",
        arguments={"game_id": game_id},
    )
    return _build_game_stats_nba_api(raw, game_id)


def _build_game_stats_nba_api(raw: dict, game_id: str) -> dict:
    team_stats = raw["team_stats"]
    player_stats = raw["player_stats"]

    if len(team_stats) != 2 or not player_stats:
        raise InvalidToolArgument(f"no box score available for game_id {game_id!r}")

    return {
        "game_id": game_id,
        "teams": [
            {
                "team": f"{t['teamCity']} {t['teamName']}",
                "points": t["points"],
                "rebounds": t["reboundsTotal"],
                "assists": t["assists"],
            }
            for t in team_stats
        ],
        "top_scorers": _leaders(player_stats, "points"),
        "top_rebounders": _leaders(player_stats, "rebounds"),
        "top_assists": _leaders(player_stats, "assists"),
    }


def _build_game_stats_sportradar(raw: dict, game_id: str) -> dict:
    """Field names from 01's live-tested Sportradar NBA v8 Game Summary
    responses — see DECISIONS.md. Team name is split into market+name here
    (unlike the Daily Schedule endpoint), and team-level rebounds live
    under total_rebounds, not rebounds (the player-level field name)."""
    home, away = raw.get("home"), raw.get("away")
    if home is None or away is None:
        raise InvalidToolArgument(f"no box score available for game_id {game_id!r}")

    team_rows = [
        {
            "team": f"{t['market']} {t['name']}",
            "points": t.get("points"),
            "rebounds": t.get("statistics", {}).get("total_rebounds"),
            "assists": t.get("statistics", {}).get("assists"),
        }
        for t in (home, away)
    ]

    players = [
        {
            "player": p["full_name"],
            "team": f"{team['market']} {team['name']}",
            "points": p.get("statistics", {}).get("points"),
            "rebounds": p.get("statistics", {}).get("rebounds"),
            "assists": p.get("statistics", {}).get("assists"),
        }
        for team in (home, away)
        # Bench players who didn't play carry an all-zero statistics block.
        for p in team.get("players", [])
        if p.get("played")
    ]

    if not players:
        raise InvalidToolArgument(f"no box score available for game_id {game_id!r}")

    return {
        "game_id": game_id,
        "teams": team_rows,
        "top_scorers": _leaders_sportradar(players, "points"),
        "top_rebounders": _leaders_sportradar(players, "rebounds"),
        "top_assists": _leaders_sportradar(players, "assists"),
    }


def _leaders(player_stats: list[dict], stat: str, top_n: int = _TOP_N) -> list[dict]:
    field = _STAT_FIELD[stat]
    ranked = sorted(player_stats, key=lambda row: row[field], reverse=True)[:top_n]
    return [
        {
            "player": f"{row['firstName']} {row['familyName']}",
            "team": row["teamTricode"],
            stat: row[field],
        }
        for row in ranked
    ]


def _leaders_sportradar(players: list[dict], stat: str, top_n: int = _TOP_N) -> list[dict]:
    ranked = sorted(players, key=lambda row: row[stat] or 0, reverse=True)[:top_n]
    return [{"player": row["player"], "team": row["team"], stat: row[stat]} for row in ranked]
