# 181. Say how much is uncommitted first in every worktree's row

Accepted on 2026-12-15. It replaces the dashed badges of [decision 178](0178-dash-a-worktree-rows-branch-and-leave-it-off-this-ones.md), changes what a row says from [decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md), and counts the lines of untracked files, which [decision 30](0030-stage-and-commit-beside-history.md) left out.

## Context

After decision 178 the row of the worktree in the window had no badge, and the others' had a dashed one. So going from one worktree to another took the badge off one row and put it on another, and the text in both moved sideways. An agent changed a row too: its words took the place of `2 uncommitted files`, and the number went to the row's end in orange. The same row could look four ways, depending on where you were and whether an agent was at work.

The message box's count ([decision 180](0180-lay-the-message-box-out-like-an-agents-prompt.md)) had a gap of its own. It had every file but only the tracked ones' lines, so five new files from an agent showed as `5 files`, and the lines came as they were staged.

## Decision

**Every git worktree's row starts with how many files are uncommitted,** as in `2 uncommitted files`, whichever worktree the window shows. None has a badge. The line from the row's dot runs to the commit with the branch's badge, and the tooltip and VoiceOver name the branch. Going to another worktree moves the selection, the filled badge and the ring around `HEAD`, and nothing else in the graph.

**What an agent is doing comes after that,** behind a thin line like the one before the agent in the branch's row: `2 uncommitted files | Run the tests`, with the agent's mark before its words. An agent that starts or stops adds or takes away the end of the row, and what's before it stays where it is. The row still ends with how long the agent has been at it, where there's room. The orange number is gone, since the row starts with it.

**A merge or a rebase stuck partway still comes first, in red,** and now has the agent after it too. An agent that works on a conflict used to be hidden there.

**The row doesn't say how many files are staged.** The panel does, once the row is selected.

**Untracked files' lines count like any others,** in the message box, under the Untracked heading and on each file's row. So staging a new file doesn't change how much is uncommitted. Roga reads the files for this and counts as `git diff --numstat` does. It leaves out files over 8 MB, and stops after 64 MB or 5,000 files. Files that iCloud has taken off the disk are left out as well, since reading one would download it.

**A jj workspace's row keeps its badge,** as `default@` names the workspace, and no commit has that name. With an agent there, the row says how many files changed and then what the agent is doing, in place of the change's description.

## What we left out

- **Something other than a line before the agent.** Where a finished agent has been looked at, its words have no mark, and `2 uncommitted files The digest is done` would read as one sentence.
- **Asking git for untracked files' lines.** It can only compare one file at a time with `--no-index`, which is a process for each, or count them once they're in an index.
- **Counting the lines of conflicted files.** They'd include the conflict markers and both sides.

## Consequences

- Rows don't say which branch they are in words. When several worktrees are on the same commit, as new ones made from `main` are until their first commit, their lines run to the same place, and only the tooltip tells them apart. Selecting one shows its branch under the message box.
- `3 uncommitted files` takes about as much of the row as a branch's badge did, so an agent's question is cut about where it was.
- Listing 5,000 untracked files of 12 KB each takes 138 ms with their lines, and 37 ms without. The roadmap's target is 300 ms. Only the worktree on screen has its lines counted.
- Past the limits the count is too low, and nothing in the window says so. That takes thousands of untracked files, or one over 8 MB, which is usually something to ignore.
