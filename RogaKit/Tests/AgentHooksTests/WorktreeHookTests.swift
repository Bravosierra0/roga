import Testing
@testable import AgentHooks

/// What's left of the jj workspaces plugin's hooks in the helper, which say
/// how to turn the plugin off (decision 174).
struct WorktreeHookTests {
    @Test func isAskedOnlyForWorktrees() {
        #expect(WorktreeHook.isAsked(arguments: ["/Applications/Roga.app/Contents/Helpers/roga", "worktree", "create"]))
        #expect(!WorktreeHook.isAsked(arguments: ["roga", "hook", "--host", "claude", "--event", "Stop"]))
        #expect(!WorktreeHook.isAsked(arguments: ["roga"]))
    }

    @Test func saysHowToGetWorktreesBack() {
        #expect(WorktreeHook.message == "Roga no longer creates jj workspaces for Claude Code. To let Claude Code create worktrees again, run this in the repository's main folder: claude plugin uninstall roga-jj-workspaces@roga --scope local")
    }
}
