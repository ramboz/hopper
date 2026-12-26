---
status: done
tests: acceptance/test_005_01.py
---

# 005-01: Fix paths of the owner's computer in hopper's comments

When a slice is stuck, hopper writes the reasons of the last try in a comment on its pull request. `(a path)` takes the place of each path of the owner's computer (`public()` in
`hopper/run.py`), but some get through. The examples say what a line of the comment has to be. What stands before and after a path stays.

## Acceptance Criteria

1. **Below a home folder.** `~/`, or `~` with a name that begins with a letter and then `/`, is hidden with what follows, unless a letter, a digit, `_`, `.` or `/` is right before the `~`:
   - `see ~/.config/x.toml now` → `see (a path) now`
   - `in ~bob/work/x.py` → `in (a path)`
   - `PATH=~/bin:x` → `PATH=(a path)`
   - `cc -I~/include a.c` → `cc -I(a path) a.c`
   - `about ~5/6 of HEAD~2/x, and ~ alone` stays
2. **More folders.** What is below `/usr/local` is hidden, as it is already for `/home`, `/root`, `/srv`, `/mnt`, `/tmp`, `/var`, `/opt`, `/private` and `/Volumes`:
   - `/usr/local/lib/x.py:3 fails` → `(a path) fails`
   - `/usr/bin/env and /etc/hosts` stays
3. **Right after something else.** All of these are also hidden right after an option, and right after a line end or tab that is written out as `\n` or `\t`. An option is `-` or `--`, a letter,
   and then letters, digits and `-`, and no letter, digit, `_`, `.`, `/` or `-` is right before it. It stays, also a short one, which is lost today:
   - `cc -isystem/opt/x/include a.c` → `cc -isystem(a path) a.c`
   - `ld --prefix/usr/local/x a.o` → `ld --prefix(a path) a.o`
   - `cc -L/home/bob/lib a.c` → `cc -L(a path) a.c`
   - `first\n/srv/x next` → `first\n(a path) next`
4. **With spaces in it.** The rest of a path after a space is hidden too:
   - Right after `'`, `"` or `` ` ``, a path goes to the next one of the same kind on that line: `'/Users/bob/My Cool Projects/a.py' is missing` → `'(a path)' is missing`.
     If there is none, the next rules count.
   - `\ ` is part of a path: `/Users/bob/My\ Cool\ Projects/a.py fails` → `(a path) fails`
   - Else it goes on after a space if two things are true. The name right before the space, from the last `/`, isn't empty and has no `.`, `:`, `,` or `;`. And the next word begins with a letter or
     digit, and up to its first `/`, which it has to have, there are only letters, digits, `_`, `.` and `-`. This can hold more than once:
     - `/Users/bob/My Projects/a.py:3 fails` → `(a path) fails`, and `~/My Projects/app two/a.py fails` → `(a path) fails`
     - `/Users/bob/x docs/a.md` → `(a path)`: in doubt too much is hidden
     - `/Users/bob/x and docs/a.md:3` → `(a path) and docs/a.md:3`, `/Users/bob/x.py docs/a.md:3` → `(a path) docs/a.md:3`, and `/Users/bob/x: docs/a.md:3` → `(a path) docs/a.md:3`
     - `/opt/x https://example.com/a` → `(a path) https://example.com/a`, and `cc -I/opt/x -L/home/bob/lib a.c` → `cc -I(a path) -L(a path) a.c`
5. **What stays, and what is hidden already.**
   - These stay. A path that begins with a name or a dot, as in the project: `docs/a.md:3`, `src/home/a.py`, `lib/usr/local/x.py`, `my-app/home/a.py`, `./opt/a.py`, `../tmp/a.py`, `I/O`. And `/pulls/3` and `/repos/a/b`.
   - These stay too, also where one is cut today. A URL that begins with `http://` or `https://`, up to white space, a quote, `` ` ``, `)`, `?` or `#`: `https://github.com/a/b/pull/3`, `https://example.com/home/x.html`,
     `https://example.com/-/tmp/x`, `http://example.com/~bob/x`. What comes after that is read like any other text: `http://localhost/open?file=/home/bob/x` → `http://localhost/open?file=(a path)`
   - `/Users/…`, `/private/tmp/…` and `/private/var/…` are hidden wherever they stand, also inside a URL: `http://localhost:3000/fs/Users/bob/x.js fails` → `http://localhost:3000/fs(a path) fails`,
     `x/private/tmp/hopabc/clone/y fails` → `x(a path) fails`, `file:///Users/bob/x fails` → `file://(a path) fails`
   - Without quotes and spaces, a path ends where it ends today: at white space, a quote, `` ` `` or `)`.
   - `@` becomes `(at)`, and `` ` `` becomes `'`.
6. `hopper/` still has at most 1050 lines of Python without empty ones (950 when it was built). Code may be shortened for that, as the spec says under "Room". No test is weakened.

## Notes

- Chosen where the slice is silent: an option right after a written-out line end or tab (`\n-L/srv/x`) counts as an option, so its path is hidden.
- "Right after a quote" is read strictly. In `'-I/opt/my dir/x'` the quote stands before the option, so the rules for a path without quotes count.
- `hopper/` is at 950 lines again, so 005-02 has to make its own room.
