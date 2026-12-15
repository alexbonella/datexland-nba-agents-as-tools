"""get_espn_nba_news and get_nba_official_news: normalized NBA headlines
from public RSS feeds — no API key, no scraping of rendered HTML (see
DECISIONS.md for why RSS was chosen over direct HTML scraping).

ESPN's NBA RSS feed is the primary source; NBA.com's official feed is a
complementary, officially-branded source for the same window of news.
Both go through the same fetch+retry+normalize shape as every other tool
in this project, so News Agent failures look and log the same way as a
Sportradar/nba_api failure.
"""

import os

import feedparser
import requests
from strands import tool

from src.tools.policies import TOOL_TIMEOUT_SECONDS
from src.tools.retry import retry

ESPN_NBA_RSS_URL = os.environ.get(
    "ESPN_NBA_RSS_URL", "https://www.espn.com/espn/rss/nba/news"
)
# NBA.com does not document a stable public RSS endpoint the way ESPN
# does — this default is a best-effort guess, not yet live-verified (see
# DECISIONS.md). Override via env var once a working feed URL is confirmed.
NBA_OFFICIAL_RSS_URL = os.environ.get(
    "NBA_OFFICIAL_RSS_URL", "https://official.nba.com/feed/"
)

_TOP_N = 5


@tool
def get_espn_nba_news(limit: int = _TOP_N) -> dict:
    """Get the latest NBA headlines from ESPN (primary news source).

    Args:
        limit: Max number of articles to return (default 5).

    Returns:
        A dict with "source", "articles" (title, link, published, summary),
        and "error" (present only if the feed could not be fetched/parsed).
    """
    return _fetch_feed("espn", ESPN_NBA_RSS_URL, limit)


@tool
def get_nba_official_news(limit: int = _TOP_N) -> dict:
    """Get the latest NBA headlines from NBA.com (official, complementary
    source — use alongside get_espn_nba_news, not instead of it).

    Args:
        limit: Max number of articles to return (default 5).

    Returns:
        A dict with "source", "articles" (title, link, published, summary),
        and "error" (present only if the feed could not be fetched/parsed).
    """
    return _fetch_feed("nba_official", NBA_OFFICIAL_RSS_URL, limit)


def _fetch_feed(source: str, url: str, limit: int) -> dict:
    """Fetch + parse one RSS feed into the shared articles contract.

    Never raises: a feed that is down, blocked, or dropped by the
    publisher degrades to {"articles": [], "error": "..."} so the News
    Agent can report the gap in plain language instead of the whole
    supervisor call failing (same reliability philosophy as the
    Sportradar/nba_api tools)."""
    try:
        raw = retry(
            lambda: _get_feed_bytes(url),
            tool_name=f"get_{source}_news",
            arguments={"url": url},
        )
    except Exception as exc:
        return {"source": source, "articles": [], "error": str(exc)}

    parsed = feedparser.parse(raw)
    if parsed.bozo and not parsed.entries:
        return {
            "source": source,
            "articles": [],
            "error": f"feed at {url} could not be parsed as RSS/Atom",
        }

    articles = [
        {
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "published": entry.get("published", ""),
            "summary": entry.get("summary", ""),
        }
        for entry in parsed.entries[:limit]
    ]
    return {"source": source, "articles": articles}


def _get_feed_bytes(url: str) -> bytes:
    response = requests.get(
        url,
        timeout=TOOL_TIMEOUT_SECONDS,
        headers={"User-Agent": "Mozilla/5.0 (compatible; nba-agents-as-tools/1.0)"},
    )
    response.raise_for_status()
    return response.content
