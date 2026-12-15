# 184. Call them changes outside the file list

Accepted on 2026-12-15. It changes the words of the rows from [decision 181](0181-say-how-much-is-uncommitted-first-in-every-worktrees-row.md) and of the empty message box from [decision 180](0180-lay-the-message-box-out-like-an-agents-prompt.md), and keeps what they count.

## Context

A worktree's row in history said `42 uncommitted files`, or `No uncommitted files` while an agent worked in a clean one. Said of every worktree, "uncommitted" reads as something left undone, and with "No" in front it's two negatives for good news. Claude calls them changes, and so did Roga in a jj workspace, where nothing is uncommitted.

The empty message box said `Message for 34 files`, which names the box rather than saying what to write in it.

## Decision

**Where Roga sums up a worktree, it says `34 changed files`, `1 changed file` or `No changes`.** That's the rows in history, the composer's line over the folded message, what VoiceOver reads in the sidebar, the new worktree's note and a submodule's row in the refs card. It's the same in a jj workspace. The number is of files, so it says files: `34 changes` could be 34 edits in one of them.

**Commands and the sidebar's sort say Changes:** Go to Changes, Show Changes, and Sort by Changes. Git's failure reads `Can't list changed files`.

**The empty message box says what to write, and for how many files:** `Describe the changes in 34 files`, or `Describe the changes in 2 staged files` when only those go in. While amending, and partway through a merge or a rebase, it still says `Message`.

**"Uncommitted" stays where it tells those changes from committed or staged ones.** The file list keeps its title, Uncommitted Changes, with Staged and Unstaged under it. Dialogs that delete, overwrite or set aside work keep it too, as in `3 uncommitted files will be deleted`, because there it says the files can't be had back from git.

## Consequences

- New text about a worktree as a whole says changes or changed files. Text in the file list, the diff and those dialogs can say uncommitted.
- A file git doesn't track yet counts as a changed file, as it did as an uncommitted one.
