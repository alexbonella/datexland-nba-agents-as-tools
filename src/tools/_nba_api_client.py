"""Thin wrapper around the `nba_api` package (unofficial, free, no API key).
Ported from 01-nba-bedrock-agent (see DECISIONS.md).

Contract:
- This module owns all nba_api-specific details, including the ScoreboardV3
  gameCode parsing needed to tell home apart from away.
- Callers (games.py, game_stats.py) never touch nba_api directly and never
  see raw stats.nba.com field names.
- Each function makes exactly ONE HTTP call and raises on failure. Retrying
  is owned by retry.py, not this module.
- NBA_AGENT_FAILURE_MODE lets the retry/timeout layers be exercised
  deterministically without waiting for a real nba_api outage.
"""

import os

import requests
from nba_api.stats.endpoints import BoxScoreTraditionalV3, PlayerGameLog, ScoreboardV3

FAILURE_MODE = os.environ.get("NBA_AGENT_FAILURE_MODE", "none")


class SimulatedFailure(Exception):
    """Raised only when NBA_AGENT_FAILURE_MODE forces a non-timeout failure.

    Carries `.retryable` so retry.py's default_is_retryable classifies it the
    same way it would classify the real HTTP status it stands in for.
    """

    def __init__(self, message: str, retryable: bool):
        super().__init__(message)
        self.retryable = retryable


def _maybe_inject_failure() -> None:
    if FAILURE_MODE == "timeout":
        raise requests.exceptions.Timeout(
            "Simulated timeout (NBA_AGENT_FAILURE_MODE=timeout)"
        )
    if FAILURE_MODE == "429":
        raise SimulatedFailure(
            "Simulated HTTP 429 Too Many Requests "
            "(NBA_AGENT_FAILURE_MODE=429)",
            retryable=True,
        )
    if FAILURE_MODE == "server_error":
        raise SimulatedFailure(
            "Simulated HTTP 500 Internal Server Error "
            "(NBA_AGENT_FAILURE_MODE=server_error)",
            retryable=True,
        )


def fetch_games(date: str, timeout: int) -> dict:
    """
    One call to ScoreboardV3 for `date`.

    Returns game_header rows (gameId, gameCode, gameStatusText) and
    line_score rows (teamTricode, teamCity, teamName, score) — everything
    games.py needs to build the get_games contract. ScoreboardV3's
    GameHeader has no home/away team id field, so games.py derives it by
    parsing gameCode.
    """
    _maybe_inject_failure()

    scoreboard = ScoreboardV3(game_date=date, timeout=timeout)
    return {
        "game_header": scoreboard.game_header.get_data_frame().to_dict(
            "records"
        ),
        "line_score": scoreboard.line_score.get_data_frame().to_dict(
            "records"
        ),
    }


def fetch_game_stats(game_id: str, timeout: int) -> dict:
    """
    One call to BoxScoreTraditionalV3 for `game_id`.

    Returns team_stats (team totals) and player_stats (per-player box score
    lines) rows — game_stats.py ranks player_stats to compute leaders.
    """
    _maybe_inject_failure()

    boxscore = BoxScoreTraditionalV3(game_id=game_id, timeout=timeout)
    return {
        "team_stats": boxscore.team_stats.get_data_frame().to_dict("records"),
        "player_stats": boxscore.player_stats.get_data_frame().to_dict(
            "records"
        ),
    }


def fetch_player_game_log(
    player_id: int, season: str, season_type: str, timeout: int
) -> list[dict]:
    """
    One call to PlayerGameLog for `player_id` in `season` (NBA's two-year
    format, e.g. "2026-27") and `season_type` (e.g. "Pre Season", "Regular
    Season", "Playoffs").

    Returns one row per game the player appeared in, each with GAME_DATE,
    MATCHUP, WL, MIN, PTS, REB, AST, and the rest of the traditional box
    score fields — players.py normalizes these into the agent-facing
    contract.
    """
    _maybe_inject_failure()

    log = PlayerGameLog(
        player_id=player_id,
        season=season,
        season_type_all_star=season_type,
        timeout=timeout,
    )
    return log.get_data_frames()[0].to_dict("records")
