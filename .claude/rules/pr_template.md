# PR description template

Every PR created with `gh pr create` in this repo must use this exact structure for `--body`. Keep each section short — bullets, not paragraphs.

```markdown
## What
<1-3 bullets: what changed, in plain language>

## Why
<1-2 bullets: the problem/motivation — not a restatement of "What">

## Testing
<how this was verified: commands run, eval results, manual checks>

## Risk
<what could break, or "Low — no behavior change outside X">
```

Rules:
- No section may be empty. If there's no risk, write "Low — \<reason\>", not nothing.
- "Testing" must name concrete evidence (e.g. `python3 -m eval.routing_suite` → 8/8), not "tested locally" with no detail.
- Skip marketing language ("massive improvement", "much cleaner"). State facts.
