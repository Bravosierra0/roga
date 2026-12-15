# 180. Lay the message box out like an agent's prompt

Accepted on 2026-12-15. It changes the row of buttons from [decision 98](0098-buttons-in-a-row-under-the-message.md): what's in it, how it looks, and the chip at the top of the box, which goes. It replaces the line that says who the commit goes out as, from [decision 105](0105-show-who-commits-go-out-as-at-the-end-of-the-title-row.md), with a shield in the row. Generate gets [decision 68](0068-mark-an-agents-commands-with-an-orange-line-rather-than-sparkles.md)'s orange line only under the pointer.

## Context

[Decision 175](0175-float-the-commit-message-over-a-graph-beside-the-review.md) put the message box at the foot of the graph, where an agent app has its prompt, but moved the box there as it was. The [Workspace page of the design canvas](../design/workspace/README.md) draws it differently: the message at the top, and one quiet row under it with a plus for staging, stashing and discarding, New commit, Generate, a shield, and Commit.

The box as it was had three styles of button, a line of text above the message that said the same name and email on nearly every commit, and Amend two clicks away behind Commit's chevron.

## Decision

**The row is the canvas's, with a count in place of the plus.** A plus doesn't say what it adds. `3 files +31 −6` says how big the commit could get, and a press on it opens what the plus would have: Stage all, Unstage all, Stash changes and Discard all changes…. It counts everything uncommitted, staged or not, since that's what its menu acts on. Commit still says how many files are staged.

**Stage all takes untracked files too.** Stage All in a list's heading and in the Changes menu stage one list and leave the others. This one stands beside a count of every file, and Stage All and Commit already means all of them. It has no shortcut in the menu, because Option-Command-S is the other one's.

**New commit or Amend is a choice in the row,** and leaves Commit's chevron. The menu says New commit and Amend the last commit. It said `Amend 80027bbe` at first, but a hash doesn't tell anyone which commit that is before they've chosen it. While amending, the button names the commit by its hash and has a gray fill. That replaces the chip for Amend. The chip's other words go, because something else in the window already says each of them: Commit Merge and Continue Rebase on the button, the branch's row for a merge or a rebase and its branch, the sentence in the box for a detached `HEAD`, and `First commit` in the row.

**A shield says whether the commit will be signed,** and opens the identity popover, where signing is changed. The line above the message goes. The name and the email are in the shield's tooltip and on the title row's person. A commit that goes out as someone other than the global identity is the one to notice, so there a person in the email's tint comes before the shield. The tint isn't on the shield itself, because a red or pink shield looks like something is wrong. Amber means that, along with the warning at the top of the box.

**Everything but Commit is flat until the pointer arrives.** Generate keeps its two halves, but the line that cuts it, its gray and its orange line come with the pointer. The agent's icon says at rest that an agent does the work ([decision 161](0161-show-an-agents-icon-in-place-of-its-name.md)), and a custom agent, which has no icon, is named. Other agent buttons keep the line all the time, since they stand alone beside ordinary buttons.

**An empty box says which files its message is for,** as in `Message for 2 staged files`. A narrow row leaves the count out of Commit's words, and this still has it.

**The words get shorter one step at a time,** and no button ever goes. The order is Undo, Commit's count, the chevron after the changes, New commit to New, Generate to its icon, the number of files, and New to an icon. Only then does Commit take a line of its own, where both lines say as much as they have room for.

**The box under the files is the same.** A window that's too narrow for the composer has the same row at the foot of the files' panel, 320 points wide, mostly as icons and numbers.

## Consequences

- An empty box is 106 points tall, 21 fewer than before, with the same three lines of text, since the identity's line took more than the taller row and the space around the text do.
- With history at its default widest, 500 points, every button but Commit has its words. In a window of 1440 points New commit says New, and in a new window of 1280 Generate is an icon as well.
- Amend is one press and a choice, and is in the same place whether or not Commit can run. Commit's chevron is gray until there's something to commit, since it has only Commit and Commit and push.
- The count has untracked files' lines too, since [decision 181](0181-say-how-much-is-uncommitted-first-in-every-worktrees-row.md).
- The name a commit goes out as isn't in words in the box any more. Someone who uses the global identity everywhere loses a line they never needed, and someone who doesn't has to know that the tinted person means someone else, as in the title row and the sidebar.
- `CommitComposer.chip` is gone, and `kind` says New, First or Amend. `BoxRowFit` picks the words by measuring them, and a test checks each button against its measured width.

## Alternatives considered

- **The plus, as drawn.** It's narrower by about 90 points, which would leave room for every word at 1440. But it hides the numbers that say whether a commit has grown too big, which is when they matter.
- **The shield in the email's tint,** as decision 105 tints the person. Drawn that way, it was pink in our test repository and read as a failed signature.
- **The person in the row for everyone,** as in the title row. It would say the same thing twice in one window, and the shield alone is what changes about the commit.
