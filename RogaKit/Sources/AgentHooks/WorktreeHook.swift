import Foundation

/// `roga worktree create|remove`, which the hooks of the jj workspaces plugin
/// in Roga 0.0.18 to 0.0.20 run (decision 160). Roga no longer has that
/// plugin, and takes it out of Claude Code as it starts (decision 174).
///
/// Until then, after an update or while Use agents is off, Claude Code still
/// runs the hook in place of its own `git worktree add`. It makes no worktree
/// when the hook fails, so the helper says how to get them back.
public enum WorktreeHook {
    /// Whether the helper was run as `roga worktree …`.
    public static func isAsked(arguments: [String] = CommandLine.arguments) -> Bool {
        arguments.count > 1 && arguments[1] == "worktree"
    }

    static let message = """
        Roga no longer creates jj workspaces for Claude Code. To let Claude Code create worktrees again, run this in the repository's main folder: \
        claude plugin uninstall roga-jj-workspaces@roga --scope local
        """

    /// Reads the hook's input, so that Claude Code's pipe doesn't break,
    /// prints `message` on standard error, which Claude Code shows, and exits
    /// with status 1. It never returns.
    public static func main() -> Never {
        _ = FileHandle.standardInput.readDataToEndOfFile()
        FileHandle.standardError.write(Data((message + "\n").utf8))
        exit(1)
    }
}
