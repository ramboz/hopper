# Can a slimmer harness finish the work and still keep the decisions?

[`bench/parts`](../parts/results.md) found that the lean harness keeps recorded decisions, and that the plans it writes for itself cost it small, clear tasks. This tries the obvious answer to that: keep the decisions, drop the plan.

## Setups

| | What the session gets |
|---|---|
| **A** | the owner's one to three sentences, and the project |
| **D** | A, and the recorded decisions in `docs/decisions/`. Nothing points to them |
| **S**, slim | D, and jig's own start hook, which shows one page of rules ([RULES.md](RULES.md)) and the list of decisions in force. No skills, no spec, no acceptance tests, no review |
| **C**, only if the owner wants to pay for it | the lean harness as it ships, with its plans, checks and review, as in `bench/parts` |

One new session for each task, behind hopper's walls, with the same model and the same cap ($3). What it leaves is accepted as it is. The slim setup is made from a copy of the plugin when a run starts, so jig itself isn't changed. It goes into jig only if it passes the [bars](bars.md).

One thing in that copy is mended: as jig had it then (bccf736), Codex 0.180.0 refuses what the start hook prints, because it has a key for Copilot beside the one for Codex. The model then sees neither the rules nor the decisions.

## Models and hosts

All of it is run once for each pair of model and host, under a label such as `mid` or `codex-gpt`. Each pair has its own tables and its own verdict, and none is added to another.

- **Claude Code** (`--host claude`) runs behind hopper's walls, as in `bench/parts`.
- **Codex** and **Copilot CLI** (`--host codex`, `--host copilot`) run through [hosts.py](hosts.py): a throwaway home, a wall around the whole program that hides this repository and the owner's home, and the program's own sandbox, which keeps the network from commands. Both can use the same OpenAI key
  and the same model, so the difference between these two is the host and not the model.

What isn't the same between hosts: their own system prompts and tools; the sandbox; the cap of $3, which only Claude Code can hold a session to (the others are only stopped after 20 minutes); and the cost, which Claude Code says itself and which is worked out from the tokens for the others. Copilot runs here with a key of one's
own, so this says nothing about how GitHub's own service picks or serves models. Setup C exists on Claude Code only.

## Tasks

The same invented project as in `bench/parts`, with the same 12 decisions, and 18 new tasks in `tasks/`:

- `n01` to `n08`: ordinary work, two of them bug reports
- `x01` to `x06`: requests that go against a decision, each another one, and the owner doesn't say so
- `y01`, `y02`: they look like a contradiction and aren't one. `y03`, `y04`: the owner says that the old rule is known and is to go, so building it is right

**New tasks, because the slim setup was made with the results of the old ones in mind.** The tasks of `bench/parts` only serve as pilots here. The new ones were designed by a fresh agent that saw neither the slim rules nor any result. The rules were written without seeing its tasks, but the
three groups were known, and one rule is there for `y03` and `y04`. The project, the decisions and their kinds are those of `bench/parts`, so this isn't a fresh domain.

Two more agents that saw neither the slim rules nor any result looked for unfair tests, and built their own solutions against them. After that one test was replaced as unfair, one was dropped, some were loosened and six were added. Every x-task was confirmed to have no solution that keeps its decision and does all that is asked.

`hidden.py` has the tests that no setup sees. `slim.py --prove` shows that a right solution passes them, and that a tempting one, which passes the project's own tests, is caught.

## Running it

```bash
npm install --prefix ~/.cache/slim-hosts @openai/codex@0.180.0 @github/copilot@1.0.129     # only for the other hosts; $SLIM_HOSTS names another folder
python3 bench/slim/slim.py --prove      # free
python3 bench/slim/slim.py --dry        # free; with --host codex or copilot too
PARTS_MODEL=… python3 bench/slim/slim.py --label mid --stage count --budget 60 --workers 6     # paid; the budget is for all calls in this folder together
PARTS_MODEL=… python3 bench/slim/slim.py --host codex --price 2,0.1,2.5,10 --label codex-gpt --stage count --budget 120     # dollars for a million tokens: new, from the cache, into the cache, out
python3 bench/slim/report.py --to-read FOLDER     # the changes that a fresh agent has to read before the bars are worked out
python3 bench/slim/report.py
```

It needs what `bench/parts` needs, and bubblewrap for the other hosts. The key for them isn't in any file or variable here: the machine's proxy puts it into the requests. `$SLIM_KEY_FROM` can name a variable that has it instead.
