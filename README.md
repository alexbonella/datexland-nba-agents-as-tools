# datexland-nba-agents-as-tools

Case 1 of the Strands multiagent patterns series (see `01-nba-bedrock-agent`):
**Agents as Tools**. A Supervisor `Agent` delegates every question to one of
three specialists — each itself a Strands `Agent` exposed as a `@tool`
function:

- **games_agent** — schedules, scores, date-range standings (Sportradar /
  `nba_api`, ported from `01`).
- **stats_agent** — box-score detail, player-vs-player comparisons
  (Sportradar / `nba_api`, ported from `01`).
- **news_agent** — current NBA headlines, from ESPN (primary) and NBA.com
  (official, complementary) RSS feeds.

Observability is [Langfuse Cloud](https://cloud.langfuse.com) (free tier),
wired through Strands' built-in OpenTelemetry export — no manual span code,
no local Docker stack. It answers, per article scope:

- Visualize Supervisor ↔ specialist interactions (nested trace view).
- Identify which specialist received each task.
- Measure latency and model-call count per delegation.
- Evaluate whether the Supervisor delegated correctly (`eval/routing_suite.py`).

See `DECISIONS.md` for why each of these choices was made, and what
alternatives were considered.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY
```

## Run

```bash
python3 -m src.main            # demo: 3 questions through the Supervisor
python3 -m eval.routing_suite  # routing-correctness suite, 6 labeled cases
```
