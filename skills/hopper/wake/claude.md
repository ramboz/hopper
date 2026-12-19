On Claude Code, use a **Routine** (a scheduled cloud session) or, inside an open
session, `/loop <interval> <prompt>`. The prompt asks for one pass,
for example:
`/loop 30m run hopper run --once --host claude --budget-usd 5 and report its exit code`.
