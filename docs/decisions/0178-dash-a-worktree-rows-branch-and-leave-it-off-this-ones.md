# 178. Dash a worktree row's branch, and leave it off this one's

Accepted on 2026-12-15. It changes the badges on the worktrees' rows from [decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md).

## Context

Decision 176 started every worktree's row with its branch's badge, filled for the worktree in the window and outlined for the others. Those are the looks a branch has on its commit. So the window's own branch showed twice in a row, filled both times: on the row for uncommitted changes, and on the commit just under it that `HEAD` is on. Another worktree's branch showed twice too, outlined both times, on its row and on its commit further down.

## Decision

**The row of the worktree in the window has no badge,** as before decision 176: it says `2 uncommitted files`. The commit its line runs into has the branch's filled badge and the ring around `HEAD`, which say whose changes they are. That also tells this worktree's row from the others at a glance, since it's the one without a name.

**Another worktree's row has its branch's badge with a dashed edge,** in the color the branch has in history, and no fill. A detached `HEAD`'s `detached at 34d60058` is dashed too. The dashes say what the row's hollow dot says, that the row isn't a commit, and the badge on the commit stays solid.

**A jj workspace's row keeps its badge as it was,** since `default@` names the workspace, which no commit has.

## What we left out

- A dashed badge on this worktree's row as well, which would still have named the branch twice.
- A faint fill for the rows' badges. At a glance it's easy to take for the filled badge of the current branch.
- Naming the worktree's folder rather than its branch. An agent's folder name says no more than its branch name does.

## Consequences

- History already draws a gray dashed badge for a branch's merge base and a stash's commit ([decision 56](0056-the-panels-show-a-run-of-commits-two-commits-a-branch-or-a-stash.md)). A row's badge for a branch with no upstream is gray and dashed too, though its name is in ink and the mark's in a lighter gray.
- A row's text starts further left when it has no badge, so this worktree's row doesn't line up with the others'.
