# Never edit directly on `main`

Before making **any** file change in this repo (code, Terraform, workflows, docs), check the current branch first. If it is `main`, create and check out a new feature branch before touching a single file — no exceptions, no "just this one quick edit."

```bash
git branch --show-current   # if this prints "main", stop and branch first
git checkout -b <type>/<short-description>
```

This applies regardless of how small the change looks. The standing workflow is:

1. Feature branch, never `main` directly.
2. Open a PR against `main`. `tf-plan.yml` runs on the PR and comments the plan.
3. The user reviews and merges. `tf-apply.yml` runs only after the merge to `main`.

## Exception: `.claude/` governance files

The user may commit changes to `.claude/` (this rules folder, settings, etc.) directly on `main` themselves, outside this workflow — these are project meta-files, not application code or infrastructure, and never trigger `tf-plan.yml`/`tf-apply.yml` (their paths filters don't match `.claude/**`). Claude should still never run `git commit`/`git push` on `main` itself; this exception only covers commits the user makes on their own.
