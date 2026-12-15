"""get_games and get_games_range: normalized NBA game/score data by date
or date range, with precomputed standings. Raw nba_api/Sportradar shapes
never reach the agent. Ported from 01-nba-bedrock-agent, dropping its
Lambda-execution-deadline bookkeeping (not applicable outside Lambda —
see DECISIONS.md)."""

import re
import time
from datetime import date as date_cls
from datetime import timedelta

from strands import tool

from src.tools import InvalidToolArgument
from src.tools._data_source import get_data_source
from src.tools._nba_api_client import fetch_games
from src.tools._sportradar_client import fetch_games_sportradar
from src.tools.policies import (
    MAX_RANGE_DAYS,
    NBA_API_REQUEST_DELAY_SECONDS,
    TOOL_TIMEOUT_SECONDS,
)
from src.tools.retry import retry

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_SPORTRADAR_STATUS_MAP = {
    "closed": "Final",
    "complete": "Final",
    "inprogress": "In Progress",
    "scheduled": "Scheduled",
    "created": "Scheduled",
    "cancelled": "Cancelled",
    "postponed": "Postponed",
}

_SPORTRADAR_SEASON_TYPE_MAP = {
    "Pre-season": "Preseason",
    "Regular Season": "Regular Season",
    "Postseason": "Playoffs",
    "All-Star": "All-Star",
}

# NBA game id prefix -> season type. gameLabel is not a reliable season-type
# flag (empty for most non-special games).
_GAME_TYPE_BY_PREFIX = {
    "001": "Preseason",
    "002": "Regular Season",
    "003": "All-Star",
    "004": "Playoffs",
}


@tool
def get_games(date: str) -> dict:
    """Get NBA scores for one date.

    Args:
        date: ISO YYYY-MM-DD. Convert "yesterday" etc. first.

    Returns:
        games: list of {game_id, date, teams, scores, status, game_type}.
    """
    _validate_date(date)
    games = _fetch_and_build(date)
    return {"games": games}


def get_games_range(
    start_date: str, end_date: str, teams: list[str] | None = None
) -> dict:
    """Get NBA games over a date range (max {max_days} days). Ask user
    for the range first, never guess.

    Args:
        start_date, end_date: ISO YYYY-MM-DD.
        teams: Optional name filter.

    Returns:
        games, failed_dates (could not be fetched after retries),
        standings (use directly, no re-tally).
    """
    _validate_date(start_date)
    _validate_date(end_date)

    start = date_cls.fromisoformat(start_date)
    end = date_cls.fromisoformat(end_date)
    if end < start:
        raise InvalidToolArgument(
            f"end_date {end_date!r} is before start_date {start_date!r}"
        )

    span_days = (end - start).days + 1
    if span_days > MAX_RANGE_DAYS:
        raise InvalidToolArgument(
            f"date range spans {span_days} days, but at most "
            f"{MAX_RANGE_DAYS} days are allowed per call "
            f"(start_date={start_date!r}, end_date={end_date!r})"
        )

    all_games = []
    failed_dates = []
    for offset in range(span_days):
        if offset > 0:
            time.sleep(NBA_API_REQUEST_DELAY_SECONDS)

        day = (start + timedelta(days=offset)).isoformat()
        try:
            games = _fetch_and_build(day, tool_name="get_games_range")
        except Exception:
            failed_dates.append(day)
            continue
        all_games.extend(games)

    if teams:
        needles = [t.lower() for t in teams]
        all_games = [
            g
            for g in all_games
            if any(
                n in g["home_team"].lower() or n in g["away_team"].lower()
                for n in needles
            )
        ]

    return {
        "games": all_games,
        "failed_dates": failed_dates,
        "standings": _compute_standings(all_games),
    }


# Resolve {max_days} before @tool reads the docstring to build the schema.
get_games_range.__doc__ = get_games_range.__doc__.format(max_days=MAX_RANGE_DAYS)
get_games_range = tool(get_games_range)


def _validate_date(date: str) -> None:
    if not _DATE_RE.match(date):
        raise InvalidToolArgument(
            f"date must be in YYYY-MM-DD format, got {date!r}"
        )


def _fetch_and_build(date: str, tool_name: str = "get_games") -> list[dict]:
    """Shared by get_games and get_games_range: one day's worth of fetch +
    normalize, so the home/away join logic exists in exactly one place.

    Which source is hit (nba_api vs Sportradar) is decided entirely by
    get_data_source() — an execution-context env var, never a model
    choice — but either path returns the exact same game dict shape."""
    if get_data_source() == "sportradar":
        raw = retry(
            lambda: fetch_games_sportradar(date, TOOL_TIMEOUT_SECONDS),
            tool_name=tool_name,
            arguments={"date": date, "source": "sportradar"},
        )
        return _build_games_sportradar(raw, date)

    raw = retry(
        lambda: fetch_games(date, TOOL_TIMEOUT_SECONDS),
        tool_name=tool_name,
        arguments={"date": date},
    )
    return _build_games_nba_api(raw, date)


def _build_games_nba_api(raw: dict, date: str) -> list[dict]:
    scores_by_tricode = {row["teamTricode"]: row for row in raw["line_score"]}

    games = []
    for header in raw["game_header"]:
        away_tricode, home_tricode = _parse_game_code(header["gameCode"])
        away = scores_by_tricode.get(away_tricode)
        home = scores_by_tricode.get(home_tricode)
        if away is None or home is None:
            continue

        games.append(
            {
                "game_id": header["gameId"],
                "date": date,
                "home_team": f"{home['teamCity']} {home['teamName']}",
                "away_team": f"{away['teamCity']} {away['teamName']}",
                "home_score": home["score"],
                "away_score": away["score"],
                "status": header["gameStatusText"],
                "game_type": _game_type(header["gameId"]),
            }
        )

    return games


def _build_games_sportradar(raw: dict, date: str) -> list[dict]:
    """Field names from 01's live-tested Sportradar NBA v8 Daily Schedule
    responses — see DECISIONS.md. The schedule endpoint's home/away already
    combine market+name into one "name" field, unlike the Game Summary
    endpoint used by game_stats.py."""
    games = []
    for g in raw.get("games", []):
        games.append(
            {
                "game_id": g["id"],
                "date": date,
                "home_team": g["home"]["name"],
                "away_team": g["away"]["name"],
                "home_score": g.get("home_points"),
                "away_score": g.get("away_points"),
                "status": _SPORTRADAR_STATUS_MAP.get(
                    g.get("status"), g.get("status", "Unknown")
                ),
                "game_type": _SPORTRADAR_SEASON_TYPE_MAP.get(
                    g.get("season", {}).get("name"), "Unknown"
                ),
            }
        )
    return games


def _compute_standings(games: list[dict]) -> list[dict]:
    """Tally wins/losses from "Final" games only. Deterministic, not left
    to the model — see DECISIONS.md."""
    records: dict[str, dict] = {}
    for game in games:
        if game["status"] != "Final":
            continue

        home_won = game["home_score"] > game["away_score"]
        for team, won in (
            (game["home_team"], home_won),
            (game["away_team"], not home_won),
        ):
            record = records.setdefault(team, {"team": team, "wins": 0, "losses": 0})
            record["wins" if won else "losses"] += 1

    standings = list(records.values())
    standings.sort(key=lambda r: (-r["wins"], r["losses"]))
    for record in standings:
        record["record"] = f"{record['wins']}-{record['losses']}"
    return standings


def _game_type(game_id: str) -> str:
    return _GAME_TYPE_BY_PREFIX.get(game_id[:3], "Unknown")


def _parse_game_code(game_code: str) -> tuple[str, str]:
    """Split "YYYYMMDD/<AWAY><HOME>" into (away, home) — ScoreboardV3 has no
    home/away field."""
    _, teams = game_code.split("/")
    return teams[:3], teams[3:]
