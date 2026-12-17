On Claude Code, use a **Routine** (a scheduled cloud session) or, inside an open
session, `/loop <interval> <prompt>`. Once `hopper run --once` ships (slice 001-03), the
prompt asks for one pass, for example:
`/loop 30m run hopper run --once --host claude and report its exit code`.
