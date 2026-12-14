# 176. A row in history for every busy worktree, in place of the tabs

Accepted on 2026-12-14. This is the rest of D, whose first part is [decision 175](0175-float-the-commit-message-over-a-graph-beside-the-review.md). It replaces the tabs of [decision 95](0095-a-repositorys-worktrees-as-tabs.md) with rows at the top of history and a menu on the repository's name. It also replaces the refs panel, its button ([decision 85](0085-keep-the-refs-panels-button-in-the-windows-corner.md)) and the popover on the branch's name ([decision 120](0120-say-how-far-the-branch-is-from-main-and-make-its-menu-a-popover.md)) with one card that opens from that name.

## Context

Decision 175 put the branch, its agent and the message at the foot of the graph. That still left a worktree in four places. Its tab had a mark and one number, the branch's row had its agent's words, history had its first row, and the refs panel had its branch. History showed only the uncommitted row of the worktree on screen, so finding out what another one was up to meant a click on its tab, which swapped the graph for that worktree's own.

A tab is also a poor place for an agent's question. It has room for a mark and a few letters of the branch's name, and with eight worktrees it has less.

Most of what rows for the other worktrees need was there. Worktrees share one object database and one set of branches, so one history has the commits of all of them, and the sidebar already counts each one's uncommitted files.

## Decision

**Every worktree that's busy has a row above the first commit.** A worktree is busy while it has uncommitted files, or files git can't list, or an agent there has something to say. A row starts with the worktree's branch, as its badge, and goes on with the most pressing thing about it: an agent that waits, in amber, then conflicts in red, then what an agent is doing or its last words, then how many files are uncommitted. An agent's row ends with the number of uncommitted files in orange and how long the agent has been at it. A finished agent's row stays until someone has looked, like its blue dot.

**Each row has a line of its own down to the commit it's on.** The line takes its commit's own column when nothing else is in it on the way up, so that it looks like the branch going on. Otherwise it takes the first free column and curves into the commit's dot. A line to a commit more than 100 rows down is cut into two arrows, as the graph's long lines are. The lines are drawn over the graph rather than laid out with it, so no commit moves as rows come and go.

**The rows are in the order git lists the worktrees,** and clicking one never moves it. History has at most six rows for them, or three in a window where history is above the panels. With more worktrees than that, the last of those rows says `3 more worktrees`, and a click on it shows the rest. The ones that stay are the one on screen, the ones someone has clicked and the ones where an agent waits for an answer, however many that is, and then the ones that need someone most.

**Clicking a row shows its worktree.** The files, the diff and the composer change to it, and the graph stays where it is. Each worktree's history starts from the same commits in the same order now, the refs and the commits that worktrees on no branch are on, so the window hands the history it has to the next worktree instead of reading it again. Only the badges and the ring around `HEAD` change. Right-clicking a row has the worktree's menu from the sidebar.

**A detached `HEAD` in another worktree has a badge,** `detached at 34d60058`, on its commit. Commits there that no branch leads to are in history too.

**In a jj repository, every workspace has a row,** because its working copy is a change whether or not it has files yet. The working copy's own commit isn't listed below, since the row is it.

**The title row has the repository's name and counts its agents.** The name opens a menu of every worktree, busy or not, with two lines each: its branch and what's going on there. It ends with **New worktree from main…**, which the + after the tabs did. Right-clicking the name has the repository's menu, which its tab had. The counts come after the name, one for each state that any agent is in, such as `1 needs approval`, `2 working` and `1 finished`. Clicking a count goes to the worktree whose agent has been in that state longest, and clicking again goes to the next.

**Keys stay as they were.** Command-1 to Command-9 and Control-Tab go through the worktrees in the order git lists them, which is the order of the menu on the repository's name and of the tabs before it. New Worktree…, from the menu bar, opens its card under the repository's name.

**The branch's name opens everything the refs panel had.** It's a card 476 points wide that opens upward from the composer, or downward from the branch's row in a narrow window. From the top it has:

- A field that looks through all of it, with the keyboard in it.
- **Worktrees**, the ones that need someone first, with the same words as their rows in history.
- **Not in a worktree**, the other branches, in folders, and then **Only on remotes**, **Stashes**, **Tags** and **Submodules**, each as the panel had it.
- A row for the checkout, which says how far its branch is from main and its upstream. **Details** turns the card to what the popover said, with Rebase, Merge and Rename Branch….
- **New Branch…**, **New Worktree…** and **Remotes…**, whose menu lists each remote with its address and **Remove…**, and adds one.

Clicking a worktree shows it and closes the card. Clicking a branch or a tag selects its commit in history and leaves the card open, so several can be looked at in a row, and so that a double-click still checks a branch out and Command-click still picks several. Return goes to the first match and closes it. A command from a row's menu closes the card first, and what it opens goes where the card was.

**It slides out of the name as a drawer does,** at its full height and in 0.2 seconds, with what isn't out yet cut off at the edge it comes from. Roga's other cards fade in over 6 points ([decision 139](0139-draw-the-branch-rows-popovers-as-rogas-own-cards.md)), which hardly shows on a card this tall. The shadow on the name's side comes in once the card is out. It still goes at once, and for someone who asked for less motion, it only fades in.

**The same card opens from a button at the end of the title row,** where the panel's button was, and with Option-Command-F, in a window of any width. A bare repository has no branch to open it from, so there it's the only way in.

## What we left out

- **Reading a worktree's status again for its row.** The rows use the sidebar's counts. The worktree on screen uses its own, which are fresher.
- **Lighting up a branch's tab from its row in the panel, and back** ([decision 119](0119-branches-on-one-line-and-what-the-pointer-lights-up.md)). The tabs are gone, and the card lists the worktree and its branch as one row.
- **The button on hover that went to a branch's worktree.** The worktree's row does it with a click.
- **Keeping the panel as a choice.** It would have been a second place for everything in the card, with its own width, button and rules for when it gives way.

## Consequences

- History and the files get the 288 points the refs panel took. At 1440 by 900, history is 484 points wide instead of 360. Dates and authors still wait for more room than that, because badges and lanes take more of a row now, and subjects were cut to a word when they came back too soon.
- What each agent is asking shows in history without a click, for up to six worktrees at once.
- Seeing all the branches takes a click now, where the panel had them in view. Someone who keeps an eye on a list of branches loses that, and history's badges are what's left in view.
- The top of history changes as agents start and finish, so the first commit isn't always on the same line of the window.
- From one jj workspace, history no longer has a row for another one's working copy as a change. So you can't start a change on it or rebase onto it from there, and a click shows that workspace instead.
- A worktree that has nothing going on isn't in history or the title row. It's in the menu on the repository's name, in the card and, if it lists worktrees, in the sidebar.
- Every card's window is now where it belongs from the start, and the card comes in inside it. The window itself used to slide in, toward the size it had when it set out. This card learns how tall it is only once its rows are laid out, so the slide took it up to 261 points out of place, and it jumped back when the slide was over.
- The first time the card opens in a worktree, its lists are read while it slides out, and it goes on from where it is to its new height. In a repository with about a thousand branches and tags, they can arrive after it's out, and then it grows at once.
