"""Terminal demo: runs a few representative questions through the
Supervisor, showing which specialist handled each one, its latency, and
whether that routing looks correct — the four things the article's
observability section promises (see DECISIONS.md)."""

from dotenv import load_dotenv

load_dotenv()

from src.observability import init_observability  # noqa: E402
from src.supervisor import DelegationTracker, build_supervisor  # noqa: E402

_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_RED = "\033[31m"
_RESET = "\033[0m"

# The Supervisor decides which specialist to call — no hints.
_DEMO_QUESTIONS = [
    "What games were played in the NBA on 2026-12-13?",
    "Compare Stephen Curry and LeBron James this preseason.",
    "What's the latest NBA news today?",
]


def main() -> None:
    observed = init_observability()
    print(
        f"{_CYAN}{_BOLD}🏀 NBA Agents-as-Tools — Supervisor demo{_RESET}\n"
        f"{_DIM}Langfuse tracing: "
        f"{'enabled' if observed else 'disabled (set LANGFUSE_PUBLIC_KEY/SECRET_KEY)'}{_RESET}\n"
    )

    for question in _DEMO_QUESTIONS:
        tracker = DelegationTracker()
        supervisor = build_supervisor(tracker)

        print(f"{_BOLD}Q:{_RESET} {question}")
        result = supervisor(question)

        agents_used = tracker.agents_used
        print(f"{_DIM}A:{_RESET} {result}")
        print(
            f"{_GREEN}Delegated to: {agents_used or ['(none)']}{_RESET}"
        )
        for call in tracker.calls:
            print(
                f"  {_DIM}- {call['agent_name']}: "
                f"{call['latency_ms']}ms, success={call['success']}{_RESET}"
            )
        print()

    if observed:
        print(f"{_CYAN}View traces: https://cloud.langfuse.com{_RESET}")


if __name__ == "__main__":
    main()
