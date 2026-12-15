# 182. The current branch's badge keeps the others' weight

Accepted on 2026-12-15. It changes how [decision 134](0134-color-a-branch-by-the-remote-its-upstream-is-on.md) sets the badge of the branch checked out here in history, as [decision 137](0137-the-checked-out-branchs-name-keeps-its-rows-weight.md) did for its name in the refs panel.

## Context

The badge of the branch checked out here was filled and bold, and every other badge is outlined and medium. A branch and its remote's copy are often on rows next to each other with the same name, and the bold one was wider and looked bigger. Since [decision 181](0181-say-how-much-is-uncommitted-first-in-every-worktrees-row.md), going to another worktree changes little else in the graph, so the badges that grew and shrank showed more.

Decision 137 kept the bold in history because it went with the bold subject of the commit `HEAD` is on. The subject does that by itself, along with the fill and the ring around the dot.

## Decision

**The name in the filled badge is medium, like every other badge's.** The subject of the commit `HEAD` is on stays bold. A detached `HEAD`'s badge and a jj workspace's `default@` change with it, since they're filled the same way.

## Consequences

- A branch's badge is the same width whether or not it's checked out, so going to another worktree or checking out another branch doesn't move the subjects beside the badges for that reason.
- The text on the fill keeps decision 134's contrast of 4.5:1 at least, which doesn't depend on the weight.
