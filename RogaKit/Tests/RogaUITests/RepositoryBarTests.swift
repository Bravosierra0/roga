import Foundation
import GitCore
import MenuUI
import SwiftUI
import Testing
@testable import AgentHooks
@testable import RogaUI

/// What the row along the top of the window says about the repository and its
/// agents (decision 176), and the number, the tooltip and the order of its
/// worktrees.
@MainActor
@Suite(.timeLimit(.minutes(1)), .removesTemporaryFolders)
struct RepositoryBarTests {
    private let home = NSHomeDirectory()
    private var main: Worktree { Worktree(path: home + "/code/agents-demo", branch: "refs/heads/main", isMain: true) }
    private var fixLogin: Worktree { Worktree(path: home + "/agents/fix-login", branch: "refs/heads/agent/fix-login") }
    private var search: Worktree { Worktree(path: home + "/agents/search", branch: "refs/heads/agent/search") }
    private let start = Date(timeIntervalSince1970: 1_800_000_000)

    // MARK: The agents

    private func monitor(_ events: [(name: String, session: String, worktree: Worktree, seconds: Double, tool: String?)]) -> (AgentMonitor, RepositoryList) {
        let list = RepositoryList(listing: [ListedRepository(path: main.path + "/.git", worktrees: [main, fixLogin, search])])
        let monitor = AgentMonitor(supportFolder: URL(filePath: "/nonexistent"), checkInterval: nil)
        monitor.now = { [start] in start.addingTimeInterval(600) }
        for event in events {
            monitor.receive(HookEvent(host: .claude, event: event.name, session: event.session, cwd: event.worktree.path, tool: event.tool, time: start.timeIntervalSince1970 + event.seconds))
        }
        return (monitor, list)
    }

    private var paths: [String] { [main.path, fixLogin.path, search.path] }

    /// The ones that work ask nothing of anyone, and their rows in history say
    /// what they're doing (decision 187).
    @Test func countsTheAgentsThatNeedSomeoneTheMostPressingFirst() {
        let (monitor, list) = monitor([
            ("UserPromptSubmit", "a", main, 0, nil),
            ("UserPromptSubmit", "b", main, 10, nil),
            ("UserPromptSubmit", "c", fixLogin, 20, nil),
            ("PermissionRequest", "c", fixLogin, 60, "Bash"),
            ("UserPromptSubmit", "d", search, 30, nil),
            ("Stop", "d", search, 40, nil),
            ("SessionStart", "e", search, 50, nil),
        ])
        let counts = monitor.counts(forWorktrees: paths, in: list)
        #expect(counts.map(\.words) == ["1 needs approval", "1 finished"])
        #expect(counts.map { $0.places.map(\.worktree) } == [[fixLogin.path], [search.path]])
        // What finished counts until someone looks.
        monitor.markSeen(worktree: search.path)
        #expect(monitor.counts(forWorktrees: paths, in: list).map(\.words) == ["1 needs approval"])
    }

    @Test func oneWorktreeCanHaveAgentsInSeveralStates() {
        let (monitor, list) = monitor([
            ("UserPromptSubmit", "a", main, 0, nil),
            ("UserPromptSubmit", "b", main, 10, nil),
            ("PermissionRequest", "b", main, 20, "Bash"),
            ("StopFailure", "c", main, 30, nil),
        ])
        let counts = monitor.counts(forWorktrees: paths, in: list)
        #expect(counts.map(\.state) == [.waiting, .stopped])
        #expect(counts.map(\.words) == ["1 needs approval", "1 stopped"])
        #expect(counts[1].help(now: start.addingTimeInterval(600)) { _ in "main" } == "main: Claude Code stopped with an error")
    }

    @Test func agentsThatWaitForDifferentThingsAreCountedTogether() {
        let (monitor, list) = monitor([
            ("UserPromptSubmit", "a", main, 0, nil),
            ("PreToolUse", "a", main, 5, "AskUserQuestion"),
            ("UserPromptSubmit", "b", search, 10, nil),
            ("PermissionRequest", "b", search, 20, "Bash"),
        ])
        #expect(monitor.counts(forWorktrees: paths, in: list).map(\.words) == ["2 waiting for you"])
        #expect(monitor.counts(forWorktrees: [search.path], in: list).map(\.words) == ["1 needs approval"])
        #expect(monitor.counts(forWorktrees: [main.path], in: list).map(\.words) == ["1 waiting for you"])
    }

    @Test func aClickGoesToTheOneThatHasWaitedLongestAndThenToTheNext() throws {
        let (monitor, list) = monitor([
            ("PermissionRequest", "a", search, 10, "Bash"),
            ("PermissionRequest", "b", main, 20, "Bash"),
            ("PermissionRequest", "c", fixLogin, 30, "Bash"),
        ])
        let count = try #require(monitor.counts(forWorktrees: paths, in: list).first)
        #expect(count.words == "3 need approval")
        #expect(count.destination(from: nil) == search.path)
        #expect(count.destination(from: "/somewhere/else") == search.path)
        #expect(count.destination(from: search.path) == main.path)
        #expect(count.destination(from: main.path) == fixLogin.path)
        #expect(count.destination(from: fixLogin.path) == search.path)
    }

    /// A click there would do nothing, so the count isn't a button.
    @Test func theOnlyOneHasNowhereToGoFromItsOwnRow() throws {
        let (monitor, list) = monitor([("PermissionRequest", "a", search, 10, "Bash")])
        let count = try #require(monitor.counts(forWorktrees: paths, in: list).first)
        #expect(count.destination(from: search.path) == nil)
        #expect(count.destination(from: main.path) == search.path)
        // At another row in the same worktree, it goes to the one with its changes.
        #expect(count.destination(from: nil) == search.path)
    }

    @Test func theCountsFollowTheSwitchForAgents() {
        let (defaults, name) = AgentTestSupport.defaults()
        defer { AgentTestSupport.remove(defaults, named: name) }
        let (monitor, list) = monitor([("PermissionRequest", "a", fixLogin, 0, "Bash")])
        func words() -> [String] {
            let repository = list.repositories[0]
            return RepositoryBar(
                repository: repository,
                shown: main.path,
                model: nil,
                monitor: monitor,
                list: list,
                actions: actions(repository),
                newWorktree: .constant(nil),
                create: { _, _ in nil },
                marks: AgentMarksSetting(store: defaults)
            ).counts.map(\.words)
        }
        #expect(words() == ["1 needs approval"])
        defaults.set(false, forKey: AgentPreferences.usesAgentsKey)
        #expect(words() == [])
    }

    // MARK: The worktrees' own menus

    private func actions(_ repository: ListedRepository, newWorktree: @escaping (String) -> Void = { _ in }, remove: (() -> Void)? = {}) -> WorktreeActions {
        WorktreeActions(
            repository: repository,
            show: { _ in },
            openInNewWindow: { _ in },
            newWorktree: { folder, _ in newWorktree(folder) },
            locate: { _ in },
            delete: { _ in },
            unlock: { _ in },
            removeRepository: remove
        )
    }

    private func titles(_ entries: [RefMenu.Entry]) -> [String] {
        entries.compactMap { if case let .command(title, _, _, _, _) = $0 { title.plain } else { nil } }
    }

    /// Removing the repository from the sidebar is on its name, not on the row
    /// of its own folder, which is one of its worktrees there.
    @Test func aWorktreesRowHasItsSidebarRowsMenu() {
        let repository = ListedRepository(path: main.path + "/.git", worktrees: [main, fixLogin])
        let actions = actions(repository)
        #expect(titles(actions.menu(forWorktree: fixLogin, terminal: .terminal)) == ["Open in new window", "New worktree…", "Show in Finder", "Open in Terminal", "Delete worktree"])
        #expect(titles(actions.menu(forWorktree: main, terminal: .terminal)) == ["Open in new window", "New worktree…", "Show in Finder", "Open in Terminal"])
        #expect(titles(actions.menuForRepository(terminal: .terminal)) == ["Open in new window", "New worktree…", "Show in Finder", "Open in Terminal", "Remove from sidebar"])
        // A standalone window has no sidebar.
        #expect(titles(self.actions(repository, remove: nil).menuForRepository(terminal: .terminal)).contains("Remove from sidebar") == false)
    }

    // MARK: The number

    @Test func onlyTheMostPressingNumberShows() {
        let behind = UpstreamCounts(ahead: 1, behind: 3)
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, uncommittedFiles: 4, hasConflicts: true, upstream: behind)) == .conflicts(4))
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, uncommittedFiles: 4, statusFailure: "fatal: index file corrupt", upstream: behind)) == .cantList)
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, uncommittedFiles: 4, upstream: behind)) == .uncommitted(4))
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, upstream: behind)) == .behind(3))
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, upstream: UpstreamCounts(ahead: 2))) == .ahead(2))
    }

    @Test func aWorktreeWithNothingWaitingOrAGoneUpstreamHasNoNumber() {
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin)) == nil)
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, upstream: UpstreamCounts(ahead: 2, isGone: true))) == nil)
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, upstream: UpstreamCounts(isGone: true), aheadOfMain: MainCounts(main: "main", ahead: 2))) == nil)
    }

    @Test func aBranchThatNeverHadAnUpstreamCountsWhatMainDoesntHave() {
        let aheadOfMain = MainCounts(main: "main", ahead: 3)
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, aheadOfMain: aheadOfMain)) == .ahead(3))
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, uncommittedFiles: 4, aheadOfMain: aheadOfMain)) == .uncommitted(4))
        // An upstream says what's waiting, even when the main branch is stale.
        #expect(WorktreeBadge(for: WorktreeFacts(worktree: fixLogin, upstream: UpstreamCounts(), aheadOfMain: aheadOfMain)) == nil)
    }

    // MARK: The tooltip

    @Test func theTooltipHasTheWholeNameItsKeyAndWhatTheMenuSays() {
        let facts = WorktreeFacts(worktree: fixLogin, upstream: UpstreamCounts(ahead: 1, behind: 4), agent: AgentSummary(state: .working, since: start, hosts: [.claude], sessions: 1))
        // The row says what the agent is doing itself.
        #expect(WorktreeMenu.help(for: facts, index: 1) == "agent/fix-login  ⌘2\n↓4 ↑1 · ~/agents/fix-login")
        var workspace = main
        workspace.jjWorkspace = "default"
        #expect(WorktreeMenu.help(for: WorktreeFacts(worktree: workspace), index: 0) == "Workspace default  ⌘1\n~/code/agents-demo")
    }

    @Test func theTooltipGivesTheLocksReasonOnALineOfItsOwn() {
        var locked = fixLogin
        locked.isLocked = true
        locked.lockReason = "agent running"
        #expect(WorktreeMenu.help(for: WorktreeFacts(worktree: locked), index: 1) == "agent/fix-login  ⌘2\nLocked · ~/agents/fix-login\nReason for the lock: agent running")
        locked.lockReason = nil
        #expect(WorktreeMenu.help(for: WorktreeFacts(worktree: locked), index: 1) == "agent/fix-login  ⌘2\nLocked · ~/agents/fix-login")
    }

    @Test func aWorktreePastTheNinthHasNoKey() {
        #expect(WorktreeMenu.help(for: WorktreeFacts(worktree: fixLogin), index: 9) == "agent/fix-login\n~/agents/fix-login")
    }

    // MARK: Next and previous

    private func commands(_ titles: [String], current: String, disabled: Set<String> = []) -> WorktreeCommands {
        WorktreeCommands(
            worktrees: titles.map { title in
                WorktreeCommands.Worktree(path: "/" + title, title: title, isCurrent: title == current, isEnabled: !disabled.contains(title), show: {})
            },
            newWorktree: nil,
            reveal: nil,
            openInTerminal: nil
        )
    }

    @Test func nextAndPreviousGoAroundAndSkipWhatCantBeShown() {
        let worktrees = commands(["main", "a", "b", "c"], current: "c", disabled: ["a"])
        #expect(worktrees.worktree(after: 1)?.title == "main")
        #expect(worktrees.worktree(after: -1)?.title == "b")
        #expect(commands(["main", "a", "b"], current: "main", disabled: ["a"]).worktree(after: 1)?.title == "b")
    }

    @Test func withOnlyOneWorktreeTheresNowhereToGo() {
        #expect(commands(["main"], current: "main").worktree(after: 1) == nil)
        #expect(commands(["main", "a"], current: "main", disabled: ["a"]).worktree(after: -1) == nil)
    }
}
