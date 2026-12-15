# Project rules — nba-agents-as-tools

Rules live individually under `.claude/rules/`:

- [never_main_push.md](rules/never_main_push.md) — never edit or commit directly on `main`; always branch first.
- [code_documentation_policy.md](rules/code_documentation_policy.md) — keep docstrings/comments short and proportional; no prose essays in source files.
- [pr_template.md](rules/pr_template.md) — every PR body must follow the What/Why/Testing/Risk template.

## Commits stay user-owned

Claude stages and edits files; the user creates the actual commits. Before assuming any git identity is correct, verify `git config user.name` / `user.email` match the intended GitHub account.
