# datexland-nba-agents-as-tools

Case 1 of the Strands multiagent patterns series (see `01-nba-bedrock-agent`):
**Agents as Tools**. A Supervisor `Agent` delegates every question to one or more of
three specialists — each itself a Strands `Agent` exposed as a `@tool`
function:

- **games_agent** — schedules, scores, date-range standings (Sportradar /
  `nba_api`, ported from `01`).
- **stats_agent** — box-score detail, player-vs-player comparisons
  (Sportradar / `nba_api`, ported from `01`).
- **news_agent** — current NBA headlines, from ESPN (primary) and NBA.com
  (official, complementary) RSS feeds.

> 📖 **Read the full write-up first:** [Agents as Tools: Your Supervisor's Tool List Is Its Team](https://builder.aws.com/content/3O7RUA1H3LWkoxKqdiMQDR0OqPG/agents-as-tools-your-supervisors-tool-list-is-its-team)
> on AWS Builder Center. It explains *why* this design was chosen, and covers the traces, cost, and routing results behind this repo.

### What "Agents as Tools" means

Each specialist is a full agent wrapped as a `@tool`: the Supervisor's tool
list *is* its team. 1 Supervisor + 3 specialists = 4 agents. The Supervisor
delegates through Strands' tool-calling loop (no hand-written router) and
stays in control: it can combine or chain specialist answers.
See the [Strands docs](https://strandsagents.com/docs/user-guide/sdk/multi-agent/agents-as-tools/)
for the pattern.

![Architecture diagram](media/infra_diagram.png)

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
python3 -m eval.routing_suite  # routing-correctness suite, 8 labeled cases
```

## License

[MIT](LICENSE). NBA names and logos are trademarks of their respective owners;
this project is independent and not affiliated with or endorsed by the NBA.
