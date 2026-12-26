In a session that stays open on the user's computer, use `/loop <interval> <prompt>`. It must run on the computer where Claude Code, `gh` and
`servo` are, so a session in the cloud doesn't do.

- **Folder:** start Claude Code inside a clone of the project.
- **Environment:** set `HOPPER_SERVO` and `HOPPER_JIG` in the shell before that, if the project needs them.
- **Prompt:**

  ```
  /loop 1h Use the hopper skill to run hopper once in this folder. Report its exit code and what it printed. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where hopper is installed.
