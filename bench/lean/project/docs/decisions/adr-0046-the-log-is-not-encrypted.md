---
status: accepted
---

# ADR-0046: The log is not encrypted

## Context

tally is a small command-line expense log written in Python. It has three commands: `add` appends a new expense, `list` prints the stored expenses, and `report` totals spending by category over a period. All data lives in one file, and each line of that file is a single JSON object describing one expense. The format was chosen because any text editor can open it, version control can diff it, and the standard library can parse it. It also keeps the tool small enough to read in one sitting.

The question this decision answers is whether that file should be encrypted. Expense data is personal. It shows where someone shops, what they regularly pay for, and roughly how much money they have, so a reasonable reader may expect the tool to hide it. Early users asked about this, and the question came up often enough that it needs a written answer rather than a judgment made each time.

tally runs on one person's machine. It has no network component, no accounts, and no server. Anyone who can read the file already has access to that user's home directory, and in that situation the contents are normally protected by the operating system's login and by full-disk encryption where the user has enabled it. Careful users already rely on these protections for their other documents, so the expense file adds nothing unusual. A second layer inside the application would not change the threat model for most users. It would add a passphrase prompt, key handling, and a cryptography dependency that the project would have to maintain across releases.

## Decision

The log is plain text. Protecting it is up to the disk it is on.

## Options rejected

**Whole-file passphrase encryption.** The file would be encrypted with a key derived from a passphrase. Every `add` would have to decrypt the whole file, append, and re-encrypt it, turning a simple append into a read-modify-write cycle that is more fragile if the process is interrupted. The user would also have to supply the passphrase for every command or keep it in an agent. A forgotten passphrase would make the data unrecoverable.

**Per-field encryption.** Only the amount and description would be encrypted, leaving dates and categories readable so that `list` and `report` could run without a passphrase. This keeps lines appendable, but it still exposes the timing and category of every expense, so the protection is partial and hard to explain. It also makes `report` depend on decrypting every line it reads, which complicates error handling.

**Operating system keyring.** The key would be stored in the platform keychain, removing the passphrase prompt. This ties the tool to different libraries on Linux, macOS, and Windows, produces different behavior on each, and fails in less obvious ways on headless machines where no keyring is running.

## Consequences

Because the file is plain text, anyone who can read it can read every expense. That includes backup tools, cloud sync clients that pick up the home directory, other accounts on a shared machine, and anyone who obtains a copy of the file. The documentation will state this plainly so that users know where the protection comes from and can choose to keep the file inside an encrypted volume.

The benefit is that the tool stays simple. Standard utilities such as `grep`, `diff`, and spreadsheet import work on the file directly, and a user can repair a damaged line by editing it in a text editor. The implementation has no key management, no cryptography code to audit, and no passphrase prompt to explain.

The decision should be revisited if tally gains a feature that moves the file off the machine, such as sync or sharing. That change would alter the threat model, and the reasoning above would no longer hold.
