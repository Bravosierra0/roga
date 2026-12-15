# 185. A reset keeps the changes or discards them

Accepted on 2026-12-15. It replaces the four ways to reset from [decision 65](0065-one-menu-for-a-commit-or-a-branch.md).

## Context

**Reset main to here…** offered git's own modes as four rows: keep uncommitted changes (`--keep`), keep the commits' changes staged (`--soft`) or unstaged (`--mixed`), and discard everything (`--hard`). Telling them apart took knowing git, and none said how much it was about. Staged or unstaged is a click to change afterward, so it didn't need asking.

## Decision

**Going back along the branch, there are two rows:**

- **Keep changes** is picked to start with and runs `git reset --soft`, as Keep Changes does after a double-click ([decision 37](0037-double-click-a-commit-to-go-to-it.md)). `Squashes 21 commits into one set of staged changes. Your files don't change.` Uncommitted changes stay as they are, staged or not.
- **Discard changes** runs `git reset --hard`. `Discards 21 commits with changes to 160 files. The commits are still on origin.` With uncommitted changes, it adds that they're lost.

**It says where the commits still are only when every one of them is there.** The upstream's remote goes by its name, then any remote, then another branch or a tag. With some of them nowhere else, the dialog lists those and says only `git reflog` finds them, as before. Roga knows what a remote has from the last fetch or push.

**Going across to another line, the choice is only about uncommitted changes:** Keep uncommitted changes, with `--keep`, or Discard uncommitted changes, with `--hard`. Staging the commits' changes there would also undo what's on the other line. With nothing uncommitted there's nothing to choose, so there are no rows.

**The line that said where the branch goes is gone,** since the title says it.

## What we left out

- Dropping the commits and keeping uncommitted changes, when going back. Double-clicking a commit with no other branch on it still does that, and so does stashing first.
- Unstaged changes, with `--mixed`. Unstage All does it afterward.

## Consequences

- Return now leaves the commits' changes staged, where it used to drop them and keep only what was uncommitted.
- Opening the dialog runs four more git commands, which count the commits and the files and look for a remote that has them. In Roga's own repository, with 747 commits, each takes about 16 ms, back to the first commit too. A much longer history hasn't been timed.
