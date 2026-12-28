# Langfuse Quickstart — NBA Agents as Tools

## 1. Create an account (1 minute)

1. Go to https://cloud.langfuse.com/auth/sign-up
2. Sign up with email and password (or Google/GitHub)
3. Confirm your email if prompted

## 2. Get your API keys (2 minutes)

1. Open your dashboard: https://cloud.langfuse.com
2. Click **Settings** (bottom-left corner)
3. Open the **API Keys** tab
4. Copy:
   - **Public Key** → `LANGFUSE_PUBLIC_KEY`
   - **Secret Key** → `LANGFUSE_SECRET_KEY`

## 3. Configure your local `.env` (1 minute)

```bash
# From the repo root
cp .env.example .env
```

Then fill in the keys:

```bash
AWS_REGION=us-east-1

LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com

NBA_AGENT_DATA_SOURCE=nba_api
NBA_AGENT_FAILURE_MODE=none
```

Never commit `.env` — it is already in `.gitignore`.

## 4. Run the demo app

```bash
source .venv/bin/activate
python3 -m src.main
```

In the terminal you will see:
- 3 questions routed through the Supervisor
- Each one delegated to a specialist
- Latency for each call

## 5. View traces in Langfuse (live)

1. Open https://cloud.langfuse.com in another window
2. Click **Traces** (left panel)
3. Each Supervisor invocation appears as a tree:

```
Supervisor (top-level span)
  ├─ games_agent (tool call, if applicable)
  │  ├─ get_games / get_games_range (tool call inside the agent)
  │  └─ nba_api call (latency, tokens)
  ├─ stats_agent (tool call, if applicable)
  │  └─ ...
  └─ ...
```

Each span shows:
- **Latency** (ms)
- **Input tokens** / **Output tokens** (if Bedrock was called)
- **Status** (success/error)
- **Attributes** (`agent.name`, `tool.name`, etc.)

## 6. What to expect

### Per question
- **1 trace** = 1 Supervisor invocation
- **N nested spans** = Supervisor → specialist → tools → model

### Example: "What games were played on 2026-10-04?"
```
Trace ID: xxxxx | Duration: 2.345s | Status: success

[Supervisor] → delegates to games_agent
  [games_agent] → runs with query
    [get_games] → calls nba_api
      [Bedrock invoke] → model processes "What games were played..."
        Input: 4,892 tokens | Output: 234 tokens | Latency: 1.2s
      [nba_api call] → Stats.nba.com responds
        Latency: 456ms | Status: 200 OK
    [return] → 8 games for 2026-10-04
  [return] → Supervisor summarizes and returns the final answer
```

Numbers above are illustrative.

## 7. Routing evaluation

Run the routing suite to check whether the Supervisor delegates correctly, including out-of-domain questions:

```bash
python3 -m eval.routing_suite
```

It writes `eval/results/YYYYMMDDTHHMMSSZ.md` with:
- 8 test cases
- 2 out-of-domain questions (e.g. weather, Taylor Swift) that should reach no specialist
- A pass/fail table showing which specialist handled each question

## Checklist

- [ ] Langfuse Cloud account created
- [ ] Keys copied to `.env`
- [ ] `.venv` activated
- [ ] `requirements.txt` installed
- [ ] Langfuse open in another window
- [ ] Ready: `python3 -m src.main`

## Troubleshooting

**Q: I ran `python3 -m src.main` but nothing shows up in Langfuse**
- Check that `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set in `.env` (no spaces, correct values)
- Check the console — connection errors mean `.env` was not loaded or the keys are invalid
- Langfuse receives traces asynchronously; they can take 5-10 seconds to appear

**Q: I see an error "LANGFUSE_PUBLIC_KEY not found"**
- Make sure `.env` is in the repo root (next to README.md)
- Check the line format: `LANGFUSE_PUBLIC_KEY=pk-lf-...` (no extra quotes)

**Q: Can I run without the keys?**
- Yes — `src/main.py` reports "observability disabled" and keeps working
- You just won't see anything in Langfuse

## Next steps

Once you see traces in Langfuse:
1. Click a specialist span
2. Expand **Input** and **Output** to see exactly what Bedrock received
3. Compare **Latency** per level (Supervisor vs. specialist vs. model)
4. Review `eval/routing_suite.py` to check whether delegation was correct
