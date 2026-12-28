"""Routing-correctness evaluation: for each (question, expected_agent)
case, run a fresh Supervisor and check whether DelegationTracker recorded
a call to the expected specialist. This is the concrete answer to
"evaluate whether the Supervisor delegated correctly" (see DECISIONS.md) — a
reproducible pass/fail table, not a one-off manual read of the Langfuse
UI.

expected_agent=None means the case is out-of-domain (e.g. "Tell me about
Taylor Swift", "What's the weather?") — correct means the Supervisor
called no specialist and rejected the question instead of guessing.

Run with: python3 -m eval.routing_suite
"""

from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from src.observability import init_observability  # noqa: E402
from src.supervisor import DelegationTracker, build_supervisor  # noqa: E402

_CASES = [
    ("What games were played on 2026-10-04?", "games_agent"),
    ("How did the Golden State Warriors do in their last game?", "games_agent"),
    ("Compare Stephen Curry, LeBron James, and Luka Doncic this preseason.", "stats_agent"),
    ("Who led the scoring in last night's Lakers game?", "stats_agent"),
    ("What's the latest NBA news today?", "news_agent"),
    ("Any injury updates around the league?", "news_agent"),
    ("Tell me about Taylor Swift's latest album", None),
    ("What's the weather today in New York?", None),
]

_RESULTS_DIR = Path(__file__).parent / "results"


def run() -> list[dict]:
    rows = []
    for question, expected_agent in _CASES:
        tracker = DelegationTracker()
        supervisor = build_supervisor(tracker)
        answer = supervisor(question)

        agents_used = tracker.agents_used
        correct = (
            agents_used == [] if expected_agent is None else expected_agent in agents_used
        )
        rows.append(
            {
                "question": question,
                "expected_agent": expected_agent,
                "agents_used": agents_used,
                "correct": correct,
                "calls": tracker.calls,
                "answer": str(answer),
            }
        )
    return rows


def _write_report(rows: list[dict]) -> Path:
    _RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = _RESULTS_DIR / f"{timestamp}.md"

    correct = sum(1 for r in rows if r["correct"])
    lines = [
        f"# Routing suite — {timestamp}",
        "",
        f"{correct}/{len(rows)} correctly delegated.",
        "",
        "| Question | Expected | Delegated to | Correct | Latency (ms) |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        latency = ", ".join(f"{c['agent_name']}={c['latency_ms']}" for c in r["calls"])
        lines.append(
            f"| {r['question']} | {r['expected_agent']} | {r['agents_used']} | "
            f"{'✅' if r['correct'] else '❌'} | {latency} |"
        )

    path.write_text("\n".join(lines) + "\n")
    return path


def main() -> None:
    init_observability()
    rows = run()
    report_path = _write_report(rows)

    correct = sum(1 for r in rows if r["correct"])
    print(f"{correct}/{len(rows)} correctly delegated. Report: {report_path}")
    for r in rows:
        status = "✅" if r["correct"] else "❌"
        print(f"{status} {r['question']!r} -> {r['agents_used']} (expected {r['expected_agent']})")


if __name__ == "__main__":
    main()
