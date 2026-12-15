# 187. Count only the agents that need someone in the title row

Accepted on 2026-12-15. It takes one of the counts of [decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md) out of the title row, and makes the others buttons only while a click goes somewhere.

## Context

The title row counted the repository's agents in each state after its name, as in `1 needs approval`, `2 working` and `1 finished`. Each count was a button that went to the worktree whose agent had been in that state longest.

With one agent at work, in the worktree on screen, `1 working` went nowhere, but it still lit up under the pointer. It also didn't ask anything of anyone. The agent's worktree has a row at the top of history with the same mark and what the agent is doing, and the sidebar has the mark too.

## Decision

**The title row counts only the agents that need someone:** the ones that wait for approval or an answer, the ones that stopped with an error, and the ones that finished since someone last looked. With none of those, there's nothing after the repository's name, however many agents are at work.

**A count is a button only while there's somewhere to go.** When the only worktree it counts is the one on screen, with its row selected, the count is plain words: it doesn't light up under the pointer, and a click does nothing. Its tooltip still says what the agent waits for.

## Consequences

- With the sidebar hidden and history scrolled down, nothing in the title row says that an agent is at work. The branch's line at the foot of history says so for the worktree on screen.

## Alternatives considered

- **Keep `1 working` as plain words.** It would keep the summary for a hidden sidebar, at the cost of a number that moves all day and asks for nothing.
