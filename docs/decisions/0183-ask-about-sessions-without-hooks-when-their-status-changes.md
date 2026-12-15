# 183. Ask about sessions without hooks when their status changes

Accepted on 2026-12-15. It adds to how [decision 41](0041-agents-status-from-their-hooks-and-messages-from-their-clis.md) keeps Claude Code's sessions current. Status still comes from the hooks wherever they speak for a session.

## Context

An agent at work in a worktree with nothing uncommitted showed nowhere: not in the sidebar, the title row or history. The rows weren't why. They show an agent whether or not there are changes. Roga didn't know the agent was working.

Claude Code loads hooks as a session starts. One that was running before Roga's hooks were installed, or while they reached another copy of Roga, never sends this copy an event. Roga finds it with `claude agents --json` at launch, and asked about it again only while it showed as waiting, or after 90 seconds of working. So once its turn ended it was idle for good, and its next turns showed nothing until Roga was opened again. Sessions in the Claude app stay open for days, so one could be like that for days too.

## Decision

**Roga asks Claude Code about such a session again when its status changes.** Each Claude Code process keeps a file, `~/.claude/sessions/<pid>.json`, and writes it as its session starts working, waits or stops. Roga watches that folder, and when the file of a session without hooks is written, it runs `claude agents --json` once. `CLAUDE_CONFIG_DIR` moves the folder, as it does for Claude Code.

**Only the file's name is used.** What's in it is Claude Code's own and can change, while the command is how it offers to say what's running. If the folder moves or the files go, these sessions are back to what they were before this decision.

**Roga watches only while it knows of a session without hooks,** and takes no notice of the other sessions' files. With the hooks in place from the start, that's never.

**An answer changes only the sessions it was asked for,** apart from the one at launch. Claude Code can still call a session busy just after its `Stop`, and Roga asks more often now.

## What we left out

- **Asking every 30 seconds.** Each run takes about 0.17 seconds of processor time, for as long as any of these sessions is open, and nearly all of them are idle nearly all the time.
- **Reading the status from the file.** It would save running the command, and break quietly when the file changes.

## Consequences

- A session without hooks shows that it's working or waiting within about half a second, and stops showing it as soon. It has no words of its own, so its rows say `Working`.
- It shows no blue dot when it finishes, since Claude Code calls that idle, as it does after Esc.
- Codex has no such list, so a Codex session from before its hooks still doesn't show.
