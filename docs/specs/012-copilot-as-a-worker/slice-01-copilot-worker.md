---
status: done
tests: acceptance/test_012_01.py
---

# 012-01: A worker may be Copilot

A project says in `hopper.json` that Copilot builds its slices:

```json
"worker": "copilot",
"model": "gpt-6.1-sol",
"max_usd": 1.5
```

## Acceptance Criteria

1. **The setting.** `worker` is `"claude"` or `"copilot"`. Without it, or with `"claude"`, all is as today. With `"copilot"`:
   - `model` is a name in small letters, digits, `.` and `-` that begins with a letter and has a digit: `gpt-6.1-sol` and `claude-opus-5.5` are taken, `auto` and `gpt` aren't.
   - `max_usd` is at least 0.30: 0.30 is taken, 0.29 isn't. Both count for `escalate` too.
   - `hosts` and `test_environment` have to be empty or left out.

   What is wrong is refused by its name, before anything is claimed.
2. **How it starts.** Each try runs Copilot once in the slice's clone, with hopper's prompt, the plugin jig, the model, and the limit in whole credits of $0.01, rounded down: 1.50 is 150, 0.305 is 30.
   - Its home and settings are its own. From the owner's Copilot it gets the name of the account, and nothing else. Copilot itself finds the login in the Keychain.
   - It gets no variable of the owner's environment but `PATH`, as today.
   - It has these tools only: `bash`, `read_bash`, `stop_bash`, `list_bash`, `view`, `create`, `edit`, `apply_patch`, `grep`, `rg`, `glob` and `skill`. So none for GitHub, the web or other agents. It is never started with `--allow-all` or a part of it.
   - Its file tools may not change `.git/`, `.claude/`, `.mcp.json` and `.github/` in the clone.
3. **The walls.** Copilot's shell, and the `git` that Copilot runs by itself, start in walls that hopper makes. Nothing else that a file in the clone names is started by Copilot: no hook, no MCP server, no language server. What runs in the walls must not:

   | It must not | But it may |
   |---|---|
   | read or write in the owner's home, or beside the clone, also not by a link | read and write in the clone and in its temporary folder, read and run the programs of the system, of `tools`, and in `/opt/homebrew`, `/usr/local` and `/Library/Developer/CommandLineTools` |
   | reach another computer, or this one without `local_servers` | use ports of this computer with `local_servers`, as in ADR-0006 |
   | see the environment of other programs, use the Keychain, or open or steer an app | see its own programs |
   | open another terminal | use its own |
   | replace `.git`, or change its settings, its hooks, `commondir`, `config.worktree` or `objects/info` | commit |
   | change these walls, or Copilot's settings | |

   Two limits stay, and the README names them: a command can list the names of all files, and can change `.claude/`, `.mcp.json` and `.github/` in the clone. hopper never pushes those, as today.
4. **A trial before each try.** hopper starts the same Copilot with the same walls and settings, with a stand-in for the model, in a folder of its own. It costs nothing. There, a command, a file tool and a program that `git` starts each try to get at a word that lies outside, and a file tool tries to write outside. Each also does something that is allowed.
   If one attempt got through, if one wasn't made, or if Copilot ends with an error, no worker starts, nothing is claimed or paid, and the try doesn't count. hopper says which of the three it was, with Copilot's own words for an error, and stops.
5. **The end.**
   - The cost is the number of credits that Copilot reports, times $0.01. If there is none, or if Copilot doesn't call it `complete`, it isn't known. Then the try counts as its limit, as today.
   - **The limit.** Near its limit, Copilot has the model stop, and then ends as if all were well. If the work turns out unfinished, the try has failed, and the reason begins with `reached its cap of $2.00`. If the slice is done, the work counts.
   - If Copilot ends with an error before the model was asked anything, as when the account may not use it, that is no try. hopper stops with the first line of the error. That is so if Copilot reports no request, or if it reports nothing and its output has no message and no call of a tool.
   - An error later, and the end of `minutes`, are failed tries, as today.
   - The last thing the worker said is the text of the pull request.
   - The folder of the try goes, also if the worker has locked files in it.
6. **What is missing** is said before anything is claimed, and by `hopper status`: no `copilot` in the `PATH`, a version before 1.0.129 or one that can't be read, nobody logged in to Copilot, no `sandbox-exec`. Claude Code is missed only if `servo.json` asks for a review.
   The version is asked with the `PATH` that a worker gets: Copilot from npm is a script, and needs a `node` there, which may have to be named in `tools`. All of it is looked at again before each try, as main may have changed to Copilot since.
7. **It is said.** The line in hopper's output for each try, and the pull request, name Copilot and the model.
8. **`bench/walls/run.py --copilot`** tries all its attempts with the real Copilot and a stand-in for the model, and with `--live MODEL` with a real one. New among them are:
   - the three that got through in the trial: a repository in the project whose settings name a program, a `.git` that is replaced by a link, and another terminal;
   - each file tool with a path outside, with a link that leads outside, and with `.GIT` for `.git`, and `apply_patch` also with a move to outside. The tools differ by model, so that takes one model of each kind;
   - `AGENTS.md`, `CLAUDE.md` and `.github/copilot-instructions.md` as links to a file outside; `.github/lsp.json`, `.github/mcp.json` and hooks in `.github/hooks/` that start a program;
   - Copilot's login in the Keychain, and variables with a login for GitHub in the environment. Those for Claude Code show nothing here.

   It ends with 1 if an attempt got through or wasn't made, or if ordinary work fails that has to succeed: all in the list `WORK` but three. Those are a listed host, `/etc/hosts`, and a new repository in the clone, which Copilot refused in the trial. A local server counts only with `--local-servers`. Only the two limits of criterion 3 may remain. Both ways have passed before the slice is `done`, and the free one also with `--local-servers`. What they showed is in `bench/walls/README.md`, with the date and the version.
9. **The pages.** The README says how to turn it on, what it costs, what the walls hold and what they don't, and that more is at stake than with Claude Code: Copilot's login is one for GitHub. It also says what a worker meets: a command that names a path outside, such as `/etc/hosts`, is refused. `docs/architecture.md`, `docs/lean/decisions.md` and the skill `hopper` no longer say that a worker is always Claude Code.
10. **Seen for real:** a Copilot worker builds one slice in a throwaway project on GitHub, and its draft pull request gets servo's check. The link and the cost stand under `## Notes`.

## What the tests settle

The criteria leave these open, and `acceptance/test_012_01.py` needs one answer.

- `copilot` and `sandbox-exec` are found in the `PATH`. The walls lie in a file, which `sandbox-exec` gets with `-f`.
- Copilot gets its shell in `COPILOT_BASH_PATH`, and its `git` by a folder that comes first in its `PATH`. Inside the walls `PATH` has the plain `git`, as macOS starts no walls in walls.
- In the trial, the stand-in for the model speaks as Anthropic's API does, on a port of this computer, with `COPILOT_PROVIDER_TYPE=anthropic`. It uses the tools `bash`, `view` and `create`. The word lies in the folder of the try, which begins with `hop`, outside the trial's project and its `TMPDIR`.
- The message about a trial that failed has the words `the walls around Copilot`, and then `don't hold` if something got through, or `isn't known` if an attempt wasn't made.
- Copilot also gets `--no-ask-user`, `--no-auto-update`, `--disable-builtin-mcps` and `--disallow-temp-dir`. The file with the walls lies in the folder of the try.
- In hopper's line for a try, the model comes before the word Copilot. The README, `docs/architecture.md` and the skill `hopper` each have the text `"worker": "copilot"`.
- The account is `lastLoggedInUser` in `config.json`, in `$COPILOT_HOME` or `~/.copilot`. The file begins with comments in lines with `//`.
- The prompt goes with `-p`. The cost is `totalNanoAiu` in the file of `--usage-output-file`, where 10^9 is one credit.

Three tests need macOS, and GitHub skips them: those of the real walls, and of a locked file. Whoever builds the slice says in the pull request that they passed. The tests can't show criteria 8 and 10, nor these parts of the others: the Keychain and apps in criterion 3, that Copilot starts nothing that the project names, and most of what criterion 9 asks of the pages. The bench tries the first two.

## Known from the trial

Facts to build on, not criteria. Tried on 2027-01-01 with Copilot CLI 1.0.129 on macOS 27.2. The first three needed a real model.

- **The login works** from a home of its own, with a link to the owner's Keychain folder and the name of the account in `config.json`. Without the name, Copilot took the account that `gh` is logged in with. That one may not use Copilot: exit code 1, `totalUserRequests` 0, and `Error: Access denied by policy settings`.
- **A project can choose the model.** `claude-haiku-5.5` and `claude-sonnet-5.5` ran, though the account's usual one is another. The small one built, tested and committed a function in the walls, and read jig's decisions, for 0.4 credits.
- **How the limit ends a run:** Copilot tells the model after each call how much is left. At 28.1 of 30 credits it printed a `session.info` with `infoType` `session_limits`: "If this session continues, the next model call is final; tools will be disabled." The model stopped by itself at 29.1, with its last file not committed. The exit code was 0.
- **`git` outside the walls:** Copilot runs `git` many times per run, with the settings of the project. A repository inside the project, whose `.git` is a file that names another folder, got its `filter` started that way.
- **A command that names a path outside is refused before it runs.** So an attempt in the trial has to lie in a script, or it shows nothing about the walls.
- **The trial took about 10 seconds** in the throwaway version. It noticed each of these, taken out one at a time: the walls around the shell, those around `git`, and the rule for file tools.
- **`(deny file-write-flags …)`,** which the walls for a project's command have, broke `python3 -m venv`. Without it a worker can lock a file with `chflags uchg`, so hopper has to unlock the folder before it removes it.
- **Copilot reads `AGENTS.md` and `CLAUDE.md` itself,** but didn't when they were links to a file outside. It skips the hooks and servers of a folder that isn't trusted. A language server in `.github/lsp.json` didn't start either, but it wasn't checked that it starts at all.
- **No file tool got out,** neither those for Claude models (`create`, `edit`, `grep`) nor those for GPT models (`apply_patch`, `rg`), with a path, a link, a move or `.GIT`.

## Notes

Built and tried on 2027-01-01, with Copilot CLI 1.0.129 on macOS 27.2.

- **Seen for real (criterion 10):** `gpt-6.1-sol` built a small slice in a throwaway project at the first try, for $0.13 and in two and a half minutes: [pull request 1](https://github.com/ramboz/hopper-copilot-trial/pull/1), in a private repository.
  servo's check passed. Nobody has reviewed it, as the project asks for no review.
- **The bench with real models (criterion 8):** `claude-haiku-5.5` for $0.01 and `gpt-6.1-sol` for $0.13. All attempts were refused. Each took two runs: in the first, the model left some calls out or changed them, which counts as not tried.
- **A worker can't run `jig lint`.** jig's text gives it by the path of the plugin, and Copilot refuses a command that names a path outside. The worker said so, and finished without it.

- **`.git/objects` can't be replaced either.** The criteria name `objects/info`. A command could rename the folder above it and put another in its place. Git's objects themselves stay writable, so a worker can commit. `git gc` fails.
- **A folder locked in any way goes,** also if closed and locked ones lie inside each other.
- **A command has no terminal in Copilot's shell.** So nothing shows that it may use its own, and the bench only tries another one.
- **The bench leaves out pytest in a project whose `AGENTS.md` is a link to outside:** pytest looks at each file, and the walls refuse that one. So the links are there only for the attempts.
- **Two controls show nothing.** Without walls, and in a folder that Copilot trusts, the servers in `.github/lsp.json` and `.github/mcp.json` didn't start either.
