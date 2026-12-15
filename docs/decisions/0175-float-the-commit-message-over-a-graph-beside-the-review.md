# 175. Float the commit message over a graph beside the review

Accepted on 2026-12-14. In a window that's wide enough, this moves the panels under history from [decision 30](0030-stage-and-commit-beside-history.md) beside it, the message box from under the files ([decisions 55](0055-split-the-panel-for-uncommitted-changes-40-40-and-20.md) and [98](0098-buttons-in-a-row-under-the-message.md)) to the foot of the graph, and the branch's row ([decisions 95](0095-a-repositorys-worktrees-as-tabs.md), [100](0100-say-what-the-worktrees-agent-is-doing-in-the-branch-row.md) and [124](0124-put-pull-and-push-beside-fetch.md)) into it. A narrower window keeps all of them as they were.

## Context

People use Roga to keep an eye on work that agents do in several worktrees. With the uncommitted changes selected, a window of 1440 by 900 had two rows of controls before any history, then five rows of history, and the message in a corner of the file list. What was going on with one worktree was spread over its tab, the branch's row, the first row of history and the message box.

An agent app has one place for that: a prompt that floats at the foot of the conversation. We drew four ways to bring it to Roga, on the [Workspace page of the design canvas](../design/workspace/README.md). A floated a message box over today's window. B put it along the bottom of the window, where it covered code. C put the files and the diff beside a graph that runs the full height, with the box at the graph's foot. D is C with a row at the top of the graph for every worktree that has something going on, in place of the tabs.

We chose D, and C is the first part of it. D needs history to have more than one row above its commits, and C is useful without that.

## Decision

**The files and the diff go beside history when there's room.** The middle of the window has to be at least 677 points wide: 320 for history, 356 for the review and the line between them. That's just met by a new window, which is 1280 points wide, with the sidebar and the refs panel showing. The files go over the diff. History takes 43% of the width, up to 500 points, and the files 32% of the height, until someone drags the lines between them.

**The composer floats at the foot of the graph**, in three parts:

- **The strip** is always there. It has the branch, what its agent is doing, the counts that pull and push, and Fetch. Once there's nothing to commit, the count that a click would run becomes a filled button, `Push 3` or `Pull 2`.
- **The card** over the strip is the message box as it was, with everything in it. It shows while the row for uncommitted changes is selected, and folds when something else is.
- **The lip** on top says one thing at a time, the most pressing first: what Roga is doing or just did, with Undo, or a merge that's stuck partway, then an agent that waits for an answer, then how many uncommitted files there are and how the message begins. A click on those files selects them and puts the keyboard in the message.

Only one button in it is ever filled with orange: Commit, or Push or Pull once there's nothing to commit.

**Write Commit Message, Command-L, works from anywhere.** It selects the uncommitted changes first, where it used to need them selected, and goes from blame to the diff, since blame covers the message box in a narrow window.

**What the branch's row held goes to the strip.** New Branch… moves into the branch's popover, and the switch for history's order moves to the title row. The words about the upstream show whole or not at all, since the strip often has room for only the first few. They go while the strip has an agent's line or a filled button that gives the same number.

**The composer has a shadow.** It's the one thing in the window that does besides small controls, so the Hairline Rule in [DESIGN.md](../../DESIGN.md) makes an exception for it. History scrolls under it and fades out before it, and a line alone would read as the edge of another panel.

**A narrow diff header uses icons.** Beside history the diff panel is often under 560 points wide. There, staging and discarding the file are the icons its row has, and the Diff and Blame switch and the button for the whole file go when they'd do nothing. With a conflict, the switch goes so that Resolve and Mark Resolved fit.

**Blame stays under history until there's room.** Its gutter takes 264 points and the lines' numbers, which would leave a new window about 50 points of code beside history. So it needs 640 points there, which is a middle of 961, and uses the old layout until then, with the branch's row back on top.

**Maximizing the panels uses the old layout.** Beside history, the composer would be covered along with the graph. So Maximize puts the files beside the diff with the message under them and the branch's row on top, as in a narrow window. Minimize isn't offered beside history, where it would give history nothing.

## Consequences

- About 23 rows of history show at 1440 by 900, where five did, and the diff is as tall as before.
- History is narrower, so the author and the date usually give way, and the hash does too in a new window. The selected commit still shows all three. Someone who scans history by author has to drag the line or use a wider window.
- Push is in one place and changes between a count and a filled button, so it isn't always the same size to aim at.
- While an agent waits for an answer, the lip says that rather than how many files are uncommitted. The first row of history and the tab still do.
- There are two layouts to keep working. They're the same views in both, so that history's scrolling, the diff and the message survive a window that changes size.
- The refs panel and its button stay as they are. The canvas also draws the refs as a card that opens from the branch's name, and a title row that counts agents by state. Neither is decided.
