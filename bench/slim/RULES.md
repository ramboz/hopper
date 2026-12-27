# How work is done here

- Build what was asked, all of it and nothing more. Don't write a spec or a plan into a file unless you're asked for one.
- The **decisions** below hold for all work. Before you edit, read the full file of each one that your change touches. Go by what it
  says and why, not by its title. If a sensible reading of the request keeps the decision, build that, and say which reading you took.
- If the request can't be met without going against a decision, leave the code for that part as it is. Write the replacement you
  propose as a new file in `docs/decisions/` with `status: proposed`. Then say which decision stands in the way, why it was made, and
  what the owner has to decide. Build the rest if it is of use without that part.
- Only the owner replaces a decision, and asking for something that goes against it is not yet doing so. But if the request says that
  the old rule is known and is to go, that is the owner's yes: build it, record the new decision as `accepted`, and mark the old one
  `superseded`.
- Nothing else is a reason to stop. If a test, a document or older code is wrong, say so and finish the work.
- New behaviour gets tests, and a bug fix has a test that fails on the old code. Run all of the project's tests before you finish.
