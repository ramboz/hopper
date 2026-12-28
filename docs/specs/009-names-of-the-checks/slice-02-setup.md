---
status: draft
needs: 009-01
---

# 009-02: A new project gets the new names

A draft until servo has a release with its slice 057-01: the workflow names servo by a commit, and an older servo would set `servo-review`, which the new branch rules don't ask for. Its acceptance tests are
written then.

## Acceptance Criteria

1. The workflow that the setup writes has the job `servo-tests-and-rules`, with the commit and version of that release of servo.
2. The branch rules that it sets ask for `servo-tests-and-rules` and `servo-code-review`.
3. The setup page names the same two, and says of the second that it starts with "not reviewed" for a change that claims nothing.
