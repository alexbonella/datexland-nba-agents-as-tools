"""Thin wrapper around the Sportradar NBA v8 REST API (paid tier, trial-key
authenticated). Ported from 01-nba-bedrock-agent (see DECISIONS.md).

Contract (mirrors _nba_api_client.py):
- This module owns all Sportradar-specific details: endpoint paths, raw
  JSON shape, the UUID game_id format.
- Callers (games.py, game_stats.py) never touch Sportradar's raw JSON
  directly.
- Each function makes exactly ONE HTTP call and raises on failure. Retrying
  is owned by retry.py, not this module.
- Reuses NBA_AGENT_FAILURE_MODE rather than inventing a parallel
  failure-injection switch, so both data sources are exercised by the same
  deterministic failure matrix.
"""

import os

import requests

API_KEY = os.environ.get("SPORTRADAR_API_KEY")

BASE_URL = "https://api.sportradar.com/nba/trial/v8/en"

FAILURE_MODE = os.environ.get("NBA_AGENT_FAILURE_MODE", "none")


class SportradarAPIError(Exception):
    """Carries `.retryable` and `.status_code` so retry.py's
    default_is_retryable classifies real Sportradar HTTP failures the same
    way it classifies _nba_api_client.py's SimulatedFailure."""

    def __init__(self, message: str, retryable: bool, status_code: int | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code


def _maybe_inject_failure() -> None:
    if FAILURE_MODE == "timeout":
        raise requests.exceptions.Timeout(
            "Simulated timeout (NBA_AGENT_FAILURE_MODE=timeout)"
        )
    if FAILURE_MODE == "429":
        raise SportradarAPIError(
            "Simulated HTTP 429 Too Many Requests "
            "(NBA_AGENT_FAILURE_MODE=429)",
            retryable=True,
            status_code=429,
        )
    if FAILURE_MODE == "server_error":
        raise SportradarAPIError(
            "Simulated HTTP 500 Internal Server Error "
            "(NBA_AGENT_FAILURE_MODE=server_error)",
            retryable=True,
            status_code=500,
        )


def _get(path: str, timeout: int) -> dict:
    response = requests.get(
        f"{BASE_URL}{path}",
        params={"api_key": API_KEY},
        timeout=timeout,
    )
    if response.status_code >= 400:
        # 401/403: bad/expired key or the plan doesn't cover this endpoint —
        # retrying won't fix an auth problem. 404: no data for this
        # date/game — also not retryable. 429/5xx: rate limit or a
        # transient server issue — retryable.
        retryable = response.status_code == 429 or response.status_code >= 500
        raise SportradarAPIError(
            f"Sportradar returned HTTP {response.status_code} for {path}",
            retryable=retryable,
            status_code=response.status_code,
        )
    return response.json()


def _validate_games_response(data: dict) -> None:
    """Minimum shape games.py's _build_games_sportradar relies on with
    plain dict access. A shape violation is not retryable — retrying won't
    add a field Sportradar isn't sending."""
    if not isinstance(data, dict) or not isinstance(data.get("games"), list):
        raise SportradarAPIError(
            "Sportradar schedule response is missing a 'games' list",
            retryable=False,
        )
    for game in data["games"]:
        if not isinstance(game, dict):
            raise SportradarAPIError(
                "Sportradar schedule response has a non-object game entry",
                retryable=False,
            )
        if not isinstance(game.get("id"), str):
            raise SportradarAPIError(
                "Sportradar schedule game is missing a string 'id'",
                retryable=False,
            )
        if not isinstance(game.get("status"), str):
            raise SportradarAPIError(
                "Sportradar schedule game is missing a string 'status'",
                retryable=False,
            )
        for side in ("home", "away"):
            team = game.get(side)
            if not isinstance(team, dict) or not isinstance(team.get("name"), str):
                raise SportradarAPIError(
                    f"Sportradar schedule game's {side!r} team is missing a "
                    "string 'name'",
                    retryable=False,
                )


def _validate_game_stats_response(data: dict) -> None:
    """Minimum shape game_stats.py's _build_game_stats_sportradar relies on
    with plain dict access, for whichever of home/away IS present —
    game_stats.py already handles either side being entirely absent (no box
    score available yet)."""
    if not isinstance(data, dict):
        raise SportradarAPIError(
            "Sportradar game summary response is not a JSON object",
            retryable=False,
        )
    for side in ("home", "away"):
        team = data.get(side)
        if team is None:
            continue
        if not isinstance(team, dict) or not isinstance(
            team.get("market"), str
        ) or not isinstance(team.get("name"), str):
            raise SportradarAPIError(
                f"Sportradar game summary's {side!r} team is missing a "
                "string 'market'/'name'",
                retryable=False,
            )
        for player in team.get("players", []):
            if not isinstance(player, dict):
                raise SportradarAPIError(
                    f"Sportradar game summary's {side!r} team has a "
                    "non-object player entry",
                    retryable=False,
                )
            if player.get("played") and not isinstance(
                player.get("full_name"), str
            ):
                raise SportradarAPIError(
                    f"Sportradar game summary's {side!r} team has a played "
                    "player missing a string 'full_name'",
                    retryable=False,
                )


def fetch_games_sportradar(date: str, timeout: int) -> dict:
    """
    One call to Sportradar's Daily Schedule endpoint for `date`
    (YYYY-MM-DD). Returns the raw schedule JSON, validated against the
    minimum shape games.py's _build_games_sportradar relies on — games.py
    normalizes it into the get_games contract.
    """
    _maybe_inject_failure()

    year, month, day = date.split("-")
    data = _get(f"/games/{year}/{month}/{day}/schedule.json", timeout)
    _validate_games_response(data)
    return data


def fetch_game_stats_sportradar(game_id: str, timeout: int) -> dict:
    """
    One call to Sportradar's Game Summary endpoint for `game_id` (a
    Sportradar UUID, not nba_api's 10-digit numeric id). Returns the raw
    summary JSON, validated against the minimum shape
    game_stats.py's _build_game_stats_sportradar relies on — game_stats.py
    normalizes it into the get_game_stats contract.
    """
    _maybe_inject_failure()

    data = _get(f"/games/{game_id}/summary.json", timeout)
    _validate_game_stats_response(data)
    return data
