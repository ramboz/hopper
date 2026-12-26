Use `/every <interval> <prompt>` in a session that stays open.

- **Folder:** start `copilot` inside a clone of the project.
- **Environment:** set `HOPPER_SERVO` and `HOPPER_JIG` in the shell before that, if the project needs them.
- **Prompt:**

  ```
  /every 1h Use the hopper skill to run hopper once in this folder. Report its exit code and what it printed. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where hopper is installed.
