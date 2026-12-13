# 174. Stop making Claude Code's worktrees jj workspaces

Accepted on 2026-12-13. It supersedes [decision 160](0160-make-claude-codes-worktrees-jj-workspaces-in-repositories-jj-shares.md) and [decision 166](0166-a-switch-for-jj-workspaces-apart-from-claude-codes-status-hooks.md), and removes the `roga-jj-workspaces` plugin and its switch. New workspace… still makes jj workspaces in Roga, as [decision 146](0146-make-and-delete-jj-workspaces-in-a-jj-repository.md) has it.

## Context

Decision 160 had Claude Code's WorktreeCreate and WorktreeRemove hooks make and remove jj workspaces, through a plugin that Roga turned on in each repository jj shares. It was meant to cover the desktop app, `claude --worktree` and subagents.

The desktop app doesn't run it. Its log shows six worktrees made in repositories with the plugin on, on 2026-12-10 and 2026-12-11, and all six were plain git worktrees. The app does run a WorktreeCreate hook from a settings file, as it did on 2026-12-07 with a script we had written by hand, but it ignored the same hook in a plugin. It also keeps the worktrees of archived sessions and gives them to new ones, as it did twice since, and no hook runs for those.

In a terminal the plugin works: `claude --worktree` in Claude Code 2.1.322 runs the hook. But a switch called "Create Claude Code's worktrees as jj workspaces" that does nothing in the desktop app is worse than no switch, because someone who turned it on finds plain git worktrees and can't tell why.

We considered having Roga write the hooks into each repository's `.claude/settings.local.json`, which the desktop app might run. Roga never edits an agent's settings itself (decision 41), and the app would still hand out worktrees it had kept, so some sessions would get a jj workspace and others wouldn't.

## Decision

**The plugin, the switch and the helper's code that made workspaces are gone.** The `roga` marketplace lists only `roga-hooks`, whose files keep the same bytes, so the trust Codex keeps for them still holds. The launcher no longer passes on `ROGA_GIT` and `ROGA_JJ`.

**Writing the marketplace without the plugin turns it off everywhere.** Claude Code reads a plugin from its marketplace's folder. Once the marketplace doesn't list this one, Claude Code 2.1.322 doesn't run its hooks and makes its own worktrees again, even where `.claude/settings.local.json` still turns the plugin on. Roga writes those files at launch, and deletes the plugin's folder.

**Roga then takes the plugin out of the repositories where it turned it on.** Once it has found Claude Code, it runs `claude plugin uninstall roga-jj-workspaces@roga --scope local` in each repository in `jjWorkspacesTurnedOn` whose `.claude/settings.local.json` still names the plugin. When Claude Code doesn't have Roga's status hooks, it also runs `claude plugin marketplace remove roga`, as turning the switch off did. Then it forgets the list. If a command fails, the list stays and Roga tries again at the next launch. It doesn't say so, because the hooks are already off.

**The helper still answers `roga worktree`, with an error.** Between an update and Roga's next launch, or while Use agents is off, the old marketplace and launcher are still there, so Claude Code still runs the hook and makes no worktree unless the hook does. The helper exits with status 1 and prints the uninstall command, which Claude Code shows.

## Consequences

- In a repository jj shares, Claude Code's worktrees are git worktrees that jj doesn't know about, as they were before 0.0.18. An agent or a person can still run `jj workspace add`, and New workspace… still starts from a git worktree's branch ([decision 147](0147-start-a-workspace-from-a-git-worktree-on-its-branch.md)).
- Someone who used `claude --worktree` in a terminal with the plugin on loses jj workspaces there. A WorktreeCreate hook of their own in `.claude/settings.local.json` can do the same.
- Workspaces the plugin made stay where they are, and Delete Worktree… removes them.
- A repository where someone turned the plugin on by hand keeps the entry in its settings, which does nothing.
- The cleanup and the helper's error can go once nobody is likely to update from 0.0.18 or 0.0.20.
