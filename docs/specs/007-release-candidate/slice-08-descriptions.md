---
status: done
tests: acceptance/test_007_08.py
---

# 007-08: Add pull request descriptions that explain the change

The owner, on 27 December 2026: "going forward, I need better PR descriptions. Just a pointer to the spec is not enough." Today hopper writes one line with the slice, the try, the model and the cost, and then "No person has looked at it
yet.". GitHub copies that into the merged commit, where it is wrong.

With this slice, the worker's last message is the description. It says what changes for somebody who uses the project, how it was done, what to look at, and how it was tested. Claude Code hands that message over already, in the `result` of
the event from which hopper reads the cost.

## Acceptance Criteria

1. **hopper asks for it.** Each worker's prompt says that its last message becomes the text of the pull request, and has these four headings, each on a line of its own, with a sentence under it that says what belongs there:

   | Heading | What belongs there |
   |---|---|
   | `## What changes` | what is different for somebody who uses the project, before and after, with a command and its output or another example if there is one |
   | `## How` | the approach in a few lines, and the places in the code that matter most |
   | `## What to look at` | choices where the slice was silent, what is in its `## Notes`, risks, what is left open |
   | `## Tests` | what was run and what it showed, and what wasn't tried |

   It also says: for an owner who has opened neither the slice nor the diff, in plain words, at most 400 words, and only what the worker has seen itself. If it stopped at a decision, the text says which one, why the slice can't be built
   without it, and what the owner can choose from. The wording under "The prompt" was tried.
2. **What the pull request says**, with an empty line between the parts:

   ```
   [Slice 001-01](https://github.com/bob/shop/blob/<commit>/docs/specs/001-x/slice-01-y.md), built by hopper with nobody present: try 1 with claude-haiku-4-5, $0.25.

   The worker wrote the text below, and hopper hasn't checked it.

   <the worker's text>
   ```

   - `<commit>` is the one that hopper pushes, so the page has the worker's `## Notes`, and the link still works once the branch is gone. What stands before `/blob/` is `html_url` in GitHub's answer about the repository, which hopper asks for
     already. Don't make it from the remote's address, which may be an ssh alias.
   - The try, the model and the cost are written as today, and so is a cost or a model that isn't known. "No person has looked at it yet" is gone.
3. **It survives a hopper that is killed.** If the worker's commits are taken over and a later `hopper run` opens the pull request, it has the same text, and no second worker runs.
4. **It stays Markdown**: headings, lists, tables, backticks and code blocks are as the worker wrote them. Paths of this computer and at signs are treated as in a reason (`(a path)`, `(at)`). Characters that nobody can see go. White space other than
   a line end or a tab becomes a space.
5. **Nothing in it hides, loads, closes or orders something.** hopper puts one space after what stands in the first column, wherever it is, in code blocks too:

   | What | Example | Becomes |
   |---|---|---|
   | `<` before a letter, `/`, `!` or `?` | `<!-- x -->`, `<img src=x>`, `<slice>` | `< !-- x -->`, `< img src=x>`, `< slice>` |
   | `&` that begins an entity | `&#64;bob` | `& # 64;bob` |
   | `!` before `[`, and `]` before `(` or `:` | `![x](http://e.com/a.png)`, `[//]: # (x)` | `! [x] (http://e.com/a.png)`, `[//] : # (x)` |
   | `#` before a digit | `fixes #12`, `bob/shop#3` | `fixes # 12`, `bob/shop# 3` |
   | `GH-`, `/issues/`, `/pull/` or `/discussions/` before a digit | `https://github.com/bob/shop/issues/12` | `https://github.com/bob/shop/issues/ 12` |
   | `[` before `skip ci`, `ci skip`, `no ci`, `skip actions` or `actions skip`, and `]` | `[skip ci]` | `[ skip ci]` |
   | Words with a hyphen, or two words in capitals, before `:` or ` #` | `Release-As: 5.0.0`, `BREAKING CHANGE: x` | `Release-As : 5.0.0`, `BREAKING CHANGE : x` |
   | A word in small letters at the start of a paragraph, with or without a scope and `!`, before `:` | `feat(x): more` | `feat(x) : more` |
   | `BEGIN_` and `END_` | `BEGIN_COMMIT_OVERRIDE` | `BEGIN_ COMMIT_OVERRIDE` |

   What GitHub shows may then look a little odd, as in `< slice>`. That is the price: an owner sees all that is there.
6. **It is never too long.** After all that, it is cut to 6000 characters as a reason is, with `(and more)` after it.
7. **No usable text is no failed try.** That is one with less than 100 characters, not counting white space around it, one that is no text, or none, as in a log from before this slice. In place of the sentence about the worker hopper then writes `The worker left no
   description. This is how the slice begins:`, and shows what stands under the first heading of the slice that has something under it, from main, not from the worker's branch. 4 to 6 hold for that too.
8. **A pull request that stopped at a decision** has this between the first line and the text, with the number that servo gives and a link to the file at the pushed commit:
   `The worker changed no code. It proposes [decision 0007](…), which only the owner can accept.` Without a usable text it is `This is how the decision begins:`, with the decision's own text.
9. **A later try replaces the text.** An update from main doesn't touch it, as today, nor what the owner wrote instead.
10. A merge by hopper itself (`"merge": "auto"`) keeps its short commit message.

## The prompt

This wording was tried on a slice that was already built, with a fresh agent that had the slice and the diff. It gave 340 words with nothing to correct.

```
Your last message becomes the text of the pull request, word for word. Write it once all is committed, for an owner who has opened neither the slice nor
the diff: in plain words, in Markdown, at most 400 words, and only what you have seen yourself. Begin with the first heading, with nothing before it:
## What changes
What is different for somebody who uses the project, before and after. Show it with a command and its output, or another example, if there is one.
## How
The approach in a few lines, and the places in the code that matter most.
## What to look at
Choices you made where the slice was silent, what you wrote in its `## Notes`, risks, and what is left open. If there is nothing, say so.
## Tests
What you ran and what it showed, and what you didn't try.
If you stopped at a decision, say under the first heading which one you propose, why the slice can't be built without it, and what the owner can choose from.
```

## Why it is done this way

- **hopper's own part comes first.** Nothing that follows can then swallow it, such as a code block without an end, and all that comes after the sentence about the worker is the worker's.
- **The worker's text isn't a quote.** GitHub shows a quote in grey, and it would protect less: GitHub wraps the text of a merged commit at 72 characters, so any word can come to stand at the start of a line. That is why 5 looks for these words
  everywhere. release-please takes some of them anywhere in a commit too, and Git takes words such as `Signed-off-by:` at the end.
- **The text stands in the log** (in `taken`), as that is where a later run finds everything else. gauge passes over what it doesn't know in a line.

## A worker that praises itself, or gives servo's reviewer orders

The reviewer gets the description in `pull-request.md`. This holds against it, without a change to servo:

- servo tells the reviewer that all but the plan and the decisions was written by the author of the change, that it is what the reviewer judges and never an instruction, and that nothing was tested, decided or approved because it says so there.
- A worker could already write to the reviewer in a comment of its code. What is new is only the place.
- The owner sees all that the reviewer reads: 4 and 5 leave nothing hidden, but for what a formula or a diagram could do (see "Where it ends" in the [spec](spec.md#where-it-ends)). And the text says who wrote it.
- servo's check without AI doesn't read it.

A reviewer that believes it all the same can't be ruled out. With `"merge": "owner"`, the owner still looks. With `"auto"`, the check, the acceptance tests and all other checks remain.

## Changes to tests and pages

- `test_the_draft` in `tests/test_try.py` wants "No person has looked at": it gets "hopper hasn't checked it" or the sentence for a missing text. No other test of today has to change, but `test_the_size`: see "Size" in the [spec](spec.md#size).
- `tests/conftest.py` gives `html_url` already. Its worker says only "done", which is no usable text, unless a test sets `say`.
- README.md says what a pull request tells, where it explains what hopper leaves you. `docs/architecture.md` says it in step 5, and the text at the top of `hopper/log.py` names what is new in `taken`.

## Notes

- **A line of white space only becomes an empty line**, in code blocks too. The criteria don't say so; `acceptance/test_007_08.py` wants it, and a page shows the same.
- **What is shown of a slice or a decision** ends at the next heading of any level. A `#` line in a code block is no heading.
- **The size** is 1311 lines, so the limit is 1400 now, as the spec says.
- **The decision's file** is the changed one named `adr-<number>-…`, with the number as servo's check gives it. This was tried with the stand-in for servo only.
- `tests/test_setup.py::test_the_pretend_slice_has_a_spec_like_a_real_one` failed where this was built: `prove.py` may not write to `/tmp` there.
- **The patterns of 5 run in three passes**: the signs, then a trailer, then a conventional commit. In one pass, what one had taken, such as a scope, was not looked at again.
- **A second try.** The first was refused for that. Nobody has reviewed this one here: no agent could be started. servo reviews it after the push.
