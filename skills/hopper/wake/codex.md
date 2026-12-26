Use an **automation** in the ChatGPT desktop app. The Codex CLI can't schedule.

- **Interval:** an automation of its own runs every hour or more hours, or weekly. A shorter one has to be attached to a chat: open a chat in the
  folder, and ask Codex to run the prompt below there every 30 minutes, for example.
- **Folder:** a clone of the project.
- **Environment:** the app's runs don't get your shell's variables. If the project needs `HOPPER_SERVO` or `HOPPER_JIG`, set them in the clone's
  `.codex/config.toml`, which Codex reads only in a folder that is trusted:

  ```toml
  [shell_environment_policy]
  set = { HOPPER_SERVO = "/path/to/servo", HOPPER_JIG = "/path/to/jig-lean" }
  ```

  The paths are those of one computer, so keep the file out of commits.
- **Prompt:**

  ```
  Use the hopper skill to run hopper once in this folder. Report its exit code and what it printed. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where hopper is installed.
