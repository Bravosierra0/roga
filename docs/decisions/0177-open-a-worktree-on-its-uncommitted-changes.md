# 177. Open a worktree on its uncommitted changes

Accepted on 2026-12-15.

## Context

Going from one worktree to another of the same repository selects the new one's row for uncommitted changes, or with none, the commit `HEAD` is on ([decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md)). Picking another repository in the sidebar selected nothing, so the panels stayed empty until a click, though the changes are usually what someone opens a worktree for.

Selecting that row lists the files with `git status` and reads the first one's diff. In a repository the size of Linux, history takes about a second to order after its first screen ([decision 49](0049-look-again-at-what-changes-on-disk.md)), and selecting a row there can take seconds. Doing both at once would slow the graph down.

## Decision

**The first time a window shows a worktree, its row for uncommitted changes is selected once history has loaded** and `git status` has found changes. That covers a repository picked in the sidebar, one opened or added, and the worktree a window opens on at launch. Until then the graph has git and the main thread to itself. In a jj workspace, whose working copy always has a row, that row is selected.

**Anything selected before then stays.** A commit someone clicks while history loads keeps its row.

**A worktree the window has shown before keeps what was selected,** and a worktree with no uncommitted files opens with nothing selected, as it did.

## What we left out

- Selecting the commit `HEAD` is on when there are no changes, as going between worktrees does. Its diff is seldom what someone opens a repository for, and in Linux reading a commit is what can take seconds.
- Selecting the row at once and reading the files once history has loaded. The row would look selected over empty panels for that second.

## Consequences

- In Linux, the files and the first diff show about a second after the graph's first screen. In a small repository they show with it.
- A window keeps the history and the selection of the last eight worktrees it showed. One it showed before those opens on its changes again.
- Loading history again, after a reload or in another order, doesn't select the row again.
