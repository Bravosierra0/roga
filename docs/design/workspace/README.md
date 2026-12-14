# Workspace

Boards for a message box that floats at the foot of the graph, the way an agent app's prompt does, and for what the rest of the window becomes around it. They're on the Workspace page of Roga's [design canvas](https://claude.ai/artifact/4WQVua6gwKqSBoiRdf2FhX#page-workspace), and [`boards.py`](boards.py) draws every board.

They start from the window as it is on main at 1440 by 900. With the uncommitted row selected, it has two rows of controls before any history, five rows of history, and the message in a corner of the file list. What's going on with one worktree is spread over its tab, the branch row, the first row of history and the message box.

The composer brings those together in three parts:

- **The strip** is always there. It has the branch, what its agent is doing, and what there is to push, pull or fetch.
- **The card** above the strip holds the message and its buttons. It shows only while uncommitted changes are selected.
- **The lip** on top says what's waiting or what just happened: uncommitted files and the draft's first line, an approval, conflicts, or a new commit with Undo.

Only one button is ever filled with orange, and it's whatever comes next.

The page has four ways to lay out the window around it, each with the uncommitted changes selected and then with an older commit selected:

- **A** floats the composer over today's graph and changes nothing else but the branch row, which goes. The composer needs about 200 more points of height at the moment history is shortest, and they come out of the diff.
- **B** puts it along the bottom of the window, where agent apps have it. It never moves, but it floats over code, and it has nothing to do with the commit above it once it folds.
- **C** puts the review beside a graph that runs the full height. About 23 rows of history show instead of five, and the diff is as tall as today's and about 15 columns wider. History loses its author, date and hash columns, and the refs panel becomes a card that opens from the branch's name.
- **D** is C with a live row at the top of the graph for every worktree that has uncommitted files or an agent with something to say, each on its own lane. The tabs go, and the title row counts agents by state.

After those come the composer in every state, in both appearances, three options for the rows at the top (T1 to T3), three for the refs (R1 to R3), and a prototype of D and C that you can click through.

## Decided

- **D, starting with C.** Decided on December 14, 2026. C is built, as [decision 175](../../decisions/0175-float-the-commit-message-over-a-graph-beside-the-review.md) has it, and D's live rows aren't. T3 for the title row and R1 for the refs are still only suggested, so the refs panel stays.

What's built differs from the boards in a few ways. The lip isn't tinted amber or red, and only its words have color. The short relative time on each row isn't there, and the author, date and hash give way by width, as they always have. Maximize covers history with the old layout.

## What the live rows need

Most of D's data is there already:

- **Commits.** Worktrees share one object database and one set of branches, so one `git rev-list` covers them all. `HistoryLoader` starts from `HEAD` and every branch, remote branch and tag, so history already has the commits of every worktree that's on a branch.
- **Uncommitted files.** Git has no command that reports them for every worktree. `git worktree list --porcelain` gives each one's folder, `HEAD` and branch, and `git status` has to run in each. `RepositoryList` already does that for the sidebar and the tabs, and one FSEvents stream for each repository says which worktree to look at again ([decision 49](../../decisions/0049-look-again-at-what-changes-on-disk.md)).

Three things are missing:

- **More than one row above the commits.** `RepositoryModel` has at most one, at row 0, and one `WorkingTreeLine` from it to `HEAD`. D needs a row and a line for each worktree, and each line has to keep clear of the others as well as of the commits' lanes. They can still be drawn over the `LaneLayout`, so history isn't laid out again when a worktree changes.
- **Worktrees with a detached `HEAD`.** Commits there that no branch, remote branch or tag leads to aren't in history. Each worktree's `HEAD`, which `git worktree list` gives, has to be one of `HistoryLoader`'s tips.
- **Branches far down.** `WorkingTreeLine` cuts a line longer than 100 rows into two arrows, so the live row of a worktree on an old branch won't visibly reach its commit.

## What D would still change

- [Decision 95](../../decisions/0095-a-repositorys-worktrees-as-tabs.md) and the tabs, which D replaces with live rows.
- [Decision 120](../../decisions/0120-say-how-far-the-branch-is-from-main-and-make-its-menu-a-popover.md) and the branch popover, which R1 grows into.

## Still to decide

- **Author, date and hash.** The boards show them only for the selected commit. As built, they come back as history gets wider, and a new window has room for none of them.
- **One place for Push and Pull.** The strip shows whichever comes next, so you can't click either from memory.
- **Many worktrees.** The boards have four live rows. With a dozen, they'd push history down, so they would need a limit or a fold.

## Regenerating the boards

Read `project/canvas.json` from the canvas into a folder first, so that the merge starts from what's live, then:

```bash
uv run docs/design/workspace/boards.py --out <folder> --canvas <folder>/project/canvas.json
```

It writes the `Wk-*.dc.html` boards into `<folder>/project/` and replaces the Workspace page's boards and notes in that `canvas.json`, leaving every other page alone. Publish those files to the canvas.
