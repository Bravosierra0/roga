# 186. Describe the changes, staged or not

Accepted on 2026-12-15. It renames the button from [decision 41](0041-agents-status-from-their-hooks-and-messages-from-their-clis.md), and lets it run with nothing staged. It also moves the agent's mark in the refs card's worktrees, from [decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md).

## Context

The empty message box says `Describe the changes in 4 files` ([decision 184](0184-call-them-changes-outside-the-file-list.md)), and the button under it said Generate, for doing just that. In a jj workspace the same button already said Describe.

Generate was gray until something was staged, though Commit beside it said Commit All and would have taken every file. So to get a message for all of them, someone had to stage them first, which Commit All would have done for them anyway.

In the refs card, an agent's mark took the place of the worktree's icon, at the start of the row, with the branch's name between the mark and the word it belongs to: the turning mark, `tm/rate-limits`, `Working`. The column of icons then held two kinds of thing.

## Decision

**The button says Describe,** after the agent's icon, which is what says an agent does it. It still says Rewrite once the box has words. The Changes menu has Describe with Agent and Describe With, in git as in jj, and Settings, setup and the notes about a run use the same word.

**It describes what Commit would commit.** With some files staged, that's those. With none staged, where the button beside it says Commit All, it's every change, including files git doesn't track yet, and leaving out the submodules that Stage All leaves out ([decision 75](0075-list-submodules-in-the-refs-panel-and-go-into-one-in-the-window.md)). It's gray only when there's nothing to describe, during a rebase, and where Commit wouldn't stage everything first: partway through a merge, or with conflicts left.

**It doesn't stage anything, and doesn't ask to.** Reading the changes doesn't need them staged, so a question would stop someone to ask about a step that Commit All takes by itself. And staging from a button that writes a message would undo a choice someone may still be making about which files go in.

Git shows the lines of an untracked file only when the index knows of it. So Roga copies the worktree's index to a temporary folder, tells the copy about those files with `git add --intent-to-add`, and compares the worktree with `HEAD` through it. The worktree's own index isn't written, and no file's contents go into the repository.

**An agent's mark goes right before its words in the refs card,** as in a worktree's row in history. The first column always has the worktree's icon, a lock, or the triangle for conflicts.

## Consequences

- The files can change while the agent writes, and with nothing staged git has no IDs to compare. So Roga reads the changes again once the agent is done, and says `Files changed while the message was being written.` when they differ.
- Someone who means to commit only some files and presses Describe first gets a message for all of them. The box says how many files it's about, and Rewrite after staging reads only the staged ones.
- The prompt says "the changes" in place of "the staged changes", since the agent can be given either.
- Settings' stored names, such as `generateMatchesStyle`, stay as they are, so nobody's settings are lost. Searching Settings for Generate still finds the agents' rows.
