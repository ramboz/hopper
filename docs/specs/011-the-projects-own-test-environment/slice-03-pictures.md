---
status: draft
needs: [011-01, 011-02]
---

# 011-03: Pictures for the review

Before it asks servo for the review, hopper takes pictures of the pushed commit with a command of the project, and hands them over.

```json
"pictures": "scripts/pictures.sh"
```

The script starts the app, goes through the steps that a person would take for the slice in `SLICE`, and saves a picture after each one in the folder that `PICTURES` names, with a list of the steps in `steps.md`.

## Acceptance Criteria

1. **The setting.** `pictures` is a text that isn't empty. It needs `"local_servers": true`. Another value is refused by name, before anything is claimed, and so is a servo that has no `--pictures`. Without the setting, all is as today.
2. **When.** It runs after servo's check has passed and before each review, also a repeated one. It costs no money, and nothing starts if the review can't start either, such as for the limit of the day.
3. **What runs.** hopper makes a new clone, never the worker's, and sets main up there as for a worker. Then git checks out the pushed commit, without hooks and without the owner's settings, so that files which the commit deletes are gone. The command's file comes from main again. servo's check has refused any change to `owner_files` already. If the commit has a file where `setup` put one, or needs packages that main doesn't have, that is a failure, see 6. The command can write only in its own folder, so it copies there what has to be built.
4. **The walls** are those of 011-01, criterion 7, and `bench/walls` tries them for this command too. If a `test_environment` is named, it runs beside, in a copy of main without the commit. The command gets what 011-01, criterion 3, says, the names in that `env`, `PICTURES`, and the slice's number in `SLICE`.
5. **What is handed over.** Once all that the command started has ended, hopper copies `steps.md` and the pictures into a folder that the command never had: only regular files, never through a link, and within servo's limits. Anything else is a failure, see 6. So the pull request can't pass on a file of the owner's by a link. hopper writes the line `commit: <sha>` at the top of its copy itself, and calls `servo review 12 --json --pictures FOLDER`. An empty folder means that there is nothing to see: the review goes on without pictures.
6. **If it fails,** or isn't done after ten minutes, `setup` included, the review goes on without pictures. That holds too if `setup` or the test environment fails. hopper's output and a comment on the pull request say so, with the last line of the errors, cleaned as other reasons are. If servo refuses the pictures, or stops as a fault from an earlier picture is still open, hopper stops there and says why, and the slice doesn't lose a try.
7. **The end.** It leaves nothing behind, as 011-01, criterion 6, says: no process, no folder, also after Ctrl-C and SIGKILL.
8. **Setting up.** The skill `setup` offers it to a project with a screen, with an example for Playwright that takes each picture in a wide and in a narrow window, only of what is visible. It puts the script in `owner_files`. The README says that a plan with a screen brings the steps for its slice, as it brings the acceptance tests, and that the script takes only those: servo takes at most 40 pictures.
9. **Seen in a real project:** the review of one pull request names how many pictures it got, and they show the app with the change in it.

## Open

Which steps show enough isn't known. In the trial there were ten, each in two windows, and the page was scrolled on purpose to where the fault was.
