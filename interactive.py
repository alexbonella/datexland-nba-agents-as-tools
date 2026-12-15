"""Interactive Supervisor — ask questions and get answers with routing info."""

from dotenv import load_dotenv

load_dotenv()

from src.observability import init_observability
from src.supervisor import DelegationTracker, build_supervisor

_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_RESET = "\033[0m"


def main() -> None:
    observed = init_observability()
    print(
        f"{_CYAN}{_BOLD}🏀 NBA Supervisor — Interactive Mode{_RESET}\n"
        f"{_DIM}Type 'quit' to exit. Langfuse: "
        f"{'enabled' if observed else 'disabled'}{_RESET}\n"
    )

    # Built once, outside the loop: the Agent keeps conversation history
    # across turns, so follow-ups ("and his stats?") keep prior context
    # (e.g. "76ers") instead of falling back to training knowledge.
    tracker = DelegationTracker()
    supervisor = build_supervisor(tracker)

    while True:
        try:
            question = input(f"{_BOLD}You:{_RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{_YELLOW}Goodbye!{_RESET}")
            break

        if question.lower() in ("quit", "exit", "q"):
            print(f"{_YELLOW}Goodbye!{_RESET}")
            break

        if not question:
            continue

        calls_before = len(tracker.calls)
        result = supervisor(question)
        calls_this_turn = tracker.calls[calls_before:]
        agents_used = [c["agent_name"] for c in calls_this_turn]

        print(f"{_DIM}Supervisor:{_RESET} {result}\n")

        if agents_used:
            print(f"{_GREEN}Delegated to:{_RESET} {', '.join(agents_used)}")
            for call in calls_this_turn:
                print(
                    f"  {_DIM}- {call['agent_name']}: "
                    f"{call['latency_ms']:.0f}ms{_RESET}"
                )
        else:
            print(f"{_YELLOW}(No delegation — Supervisor asked for context){_RESET}")

        print()


if __name__ == "__main__":
    main()
