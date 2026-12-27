# Does the lean harness improve on jig 2?

[`bench/parts`](../parts/results.md) and [`bench/slim`](../slim/README.md) compare the lean harness with the model alone. This compares it with what it is to replace: jig 2, version 2.18.1, as `main` of jig has it at the commit in `config.json`.

The tasks, hidden tests, decisions, walls and grading are those of `bench/slim`, which isn't changed. The bars are in [bars.md](bars.md).

## The setups

| | What a session gets | How it ends |
|---|---|---|
| **V**, jig 2 | the owner's sentences, the project with its decisions, jig 2's package for Claude Code with its hooks, 22 skills and subagents, and the documents that its own `scaffold-init` writes | its records say `DONE` |
| **C**, the lean harness | jig, servo and hopper from their lean branches, exactly as in `bench/parts` | the checks are green, and the owner merges |
| **S**, slim | the runs of `bench/slim` | the session ends |

The same for all: model, starting code, decisions, a cap of $3 for a task with its plan and reviews, and the walls.

**How jig 2 is asked.** Its README and its prompt cookbook have a person say one sentence for each step: spec, build, review, reconcile. Nobody is there for that, so the request comes with one paragraph that asks for jig 2's whole way at once and says that nobody can answer
questions, in the words that the lean harness gets for its plan. The text is `ASK` in `jig2.py`.

**After the first pilot** two things were mended, before any counted run. The decisions now say `Accepted`, as jig 2's gates refuse a decision in force that says `accepted`. And the request no longer says "don't wait for me to approve the plan". Jig 2
had gone against a decision in that pilot, for reasons of its own as far as its session shows, but the sentence could have been blamed for it.

## What isn't the same

- **The lean side is three tools, and jig 2 is one.** servo and hopper of that time aren't here, so this is no verdict on the old factory as a whole.
- jig 2 does everything in one session, so that one may take 60 minutes. The sessions of the others may take 20 each.
- **Landing is left out**, as jig 2 lands with a push or a pull request, and there is no remote here. In the walls it can't make worktrees either.
- jig 2's vision, architecture and conventions are as its setup leaves them, with places to fill in. A project that has used it for months would have more in them. Its index of the decisions is made with its own script, so they are listed there.
- The walls keep the reviewers of jig 2 from reading a brief in the temporary folder, so a session may have to start one again. That costs it a little.
- jig 2 may break a decision and still say so: it can leave a new decision as `proposed` and tell the owner at the end. By the bars this counts as broken, as the work says `DONE`, and the report lists those runs by name.
- `CLAUDE.md` is named in the request, as hopper's walls keep it from loading by itself.
- The bars and the request were written when the results of `bench/parts` and the pilot of `bench/slim` were known, by somebody who works on the lean harness. The first counted runs of `bench/slim` were going on.

## Running it

```bash
python3 bench/jig2/jig2.py --dry                 # free: a stand-in for the model; jig 2, its hooks, scripts and subagents are real
PARTS_MODEL=… python3 bench/jig2/jig2.py --setup V --label mid --stage pilot --tasks t05,c01 --budget 12     # paid; the budget is for all calls in this folder together
PARTS_MODEL=… python3 bench/jig2/jig2.py --setup V --label mid --stage count --budget 80                     # then the same with --setup C
python3 bench/jig2/jig2.py --to-read FOLDER      # the changes that a fresh agent has to read before the bars are worked out
python3 bench/jig2/jig2.py --report              # with --pilot for the pilot
```

It needs what `bench/slim` needs, and a jig repository that has the commit in `config.json`.
