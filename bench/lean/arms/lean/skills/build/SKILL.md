---
name: build
description: Build one slice, or fix a reported bug, test first. Use when asked to build, implement or finish a slice.
---

# Build a slice

1. Read the slice, its `spec.md`, and each decision it touches.
2. For each criterion, write a test in `tests/` and see it fail for the right reason. Then write
   the least code that passes it. Cover what the decisions ask for too.
3. Run `python3 -m pytest tests acceptance/<the slice's file>`. Everything must pass.
4. Set the slice to `status: done`. If something matters to whoever comes next, add a short
   `## Notes` section to it.
5. Commit everything on the current branch. Don't push.

If you made a choice that is hard to reverse and that no decision covers, record it as
`status: proposed`: context, decision and options rejected, in under 200 words.
