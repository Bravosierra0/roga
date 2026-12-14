import AppKit
import GitCore
import HistoryUI
import IconUI
import MenuUI
import RepositoryEngine
import SwiftUI

/// What a worktree's row in history, and its row in a menu of worktrees, say
/// about it.
struct WorktreeFacts: Equatable {
    var worktree: Worktree
    var uncommittedFiles = 0
    var hasConflicts = false
    /// What git said when it couldn't list the uncommitted files.
    var statusFailure: String?
    var unfinished: UnfinishedWork?
    var upstream: UpstreamCounts?
    /// How far its branch is ahead of the main branch, when the branch has
    /// never had an upstream.
    var aheadOfMain: MainCounts?
    var isDeleting = false
    /// What agents are doing in it, as its mark in the sidebar shows.
    var agent: AgentSummary?
    /// Whether it's a jj workspace that another workspace left stale, where
    /// jj won't run until its files are updated (decision 142).
    var isStale = false
}

/// What the menu bar does with the worktree a window shows, and the other
/// worktrees in its repository it can switch to, in the order git lists them.
struct WorktreeCommands {
    struct Worktree {
        var path: String
        var title: String
        var isCurrent: Bool
        var isEnabled: Bool
        /// Shows it in the window, which does nothing for the one on screen.
        var show: () -> Void
    }

    var worktrees: [Worktree]
    /// Starts a new branch in a new worktree, or nil when that can't start yet.
    var newWorktree: (() -> Void)?
    /// Each nil while the worktree's folder is missing.
    var reveal: (() -> Void)?
    var openInTerminal: (() -> Void)?

    /// The worktree that many places after the one on screen, going around from
    /// the last to the first, and skipping any that can't be shown, or nil when
    /// there's no other to go to.
    func worktree(after step: Int) -> Worktree? {
        let shown = worktrees.filter { $0.isEnabled || $0.isCurrent }
        guard shown.count > 1, let current = shown.firstIndex(where: \.isCurrent) else { return nil }
        let index = ((current + step) % shown.count + shown.count) % shown.count
        return index == current ? nil : shown[index]
    }
}

extension FocusedValues {
    /// The commands for the worktree in the focused window.
    @Entry var worktreeCommands: WorktreeCommands?
}

extension RefMenu.Shortcut {
    /// The key of a command in the menu bar, for a row that does what it does.
    init(_ shortcut: KeyboardShortcut) {
        let modifiers: [(EventModifiers, NSEvent.ModifierFlags)] = [(.control, .control), (.option, .option), (.shift, .shift), (.command, .command)]
        self.init(
            String(shortcut.key.character),
            modifiers: NSEvent.ModifierFlags(modifiers.filter { shortcut.modifiers.contains($0.0) }.map(\.1))
        )
    }
}

/// The menu that the repository's name in the title row opens, which lists its
/// worktrees, each on two lines and the main worktree first, and then makes
/// another (decision 176), and what the menu bar's worktree commands do.
enum WorktreeMenu {
    /// What the menu bar does.
    struct Actions {
        /// Shows the worktree in this folder in the window.
        var show: (String) -> Void
        /// Starts a new branch in a new worktree, or nil when that can't
        /// start yet.
        var newWorktree: (() -> Void)?
        var reveal: (String) -> Void
        var openInTerminal: (String) -> Void
    }

    /// Each row has the shortcut of its command in the menu bar, which does the
    /// same with the menu closed: Command-1 to Command-9 for the first nine
    /// worktrees, in the order they're listed. One whose folder is missing
    /// can't be shown, so its row opens what can be done about that.
    ///
    /// - Parameters:
    ///   - isJJ: Whether jj shares the repository, where a new folder is a jj
    ///     workspace (decision 146).
    ///   - now: The time to say how long agents have been at it from.
    ///   - show: Shows the worktree in a folder in the window.
    ///   - menu: A worktree's own menu.
    ///   - newWorktree: Starts a new branch in a new worktree, from the
    ///     repository's own folder.
    static func entries(
        for facts: [WorktreeFacts],
        shown: String,
        isJJ: Bool = false,
        now: Date = .now,
        show: @escaping (String) -> Void,
        menu: (Worktree) -> [RefMenu.Entry] = { _ in [] },
        newWorktree: ((String) -> Void)? = nil
    ) -> [RefMenu.Entry] {
        var entries = facts.filter { !$0.worktree.isBare }.enumerated().map { index, facts -> RefMenu.Entry in
            if facts.worktree.isPrunable {
                return .submenu(RefMenu.Title(facts.worktree.title), value: "Folder missing", entries: menu(facts.worktree))
            }
            var choice = choice(for: facts, isCurrent: facts.worktree.path == shown, now: now) { show(facts.worktree.path) }
            choice.shortcut = RepositoryCommands.worktreeShortcut(index).map(RefMenu.Shortcut.init)
            return .choice(choice)
        }
        // A bare repository has no files to start a branch in.
        if let newWorktree, let main = facts.first?.worktree, main.isMain, !main.isBare {
            let start = NewWorktreePopover.start(of: main)
            // jj picks where a new workspace starts (decision 146).
            let title: RefMenu.Title = isJJ ? "New workspace…" : start.map { "New worktree from \(branch: $0)…" } ?? "New worktree…"
            entries += [.divider, .command(title) { newWorktree(main.path) }]
        }
        return entries
    }

    /// What the menu bar does with the worktree on screen and the others in
    /// its repository, in the order the menu lists them.
    static func commands(of repository: ListedRepository, shown: Worktree, actions: Actions) -> WorktreeCommands {
        let worktrees = repository.worktrees.filter { !$0.isBare }.map { worktree in
            let isCurrent = worktree.path == shown.path
            return WorktreeCommands.Worktree(
                path: worktree.path,
                title: worktree.title,
                isCurrent: isCurrent,
                isEnabled: !worktree.isPrunable && !repository.deletingWorktrees.contains(worktree.path),
                show: isCurrent ? {} : { actions.show(worktree.path) }
            )
        }
        let canOpen = !shown.isPrunable
        return WorktreeCommands(
            worktrees: worktrees,
            newWorktree: actions.newWorktree,
            reveal: canOpen ? { actions.reveal(shown.path) } : nil,
            openInTerminal: canOpen ? { actions.openInTerminal(shown.path) } : nil
        )
    }

    /// A worktree's row, named for its branch as the sidebar names it.
    static func choice(for facts: WorktreeFacts, isCurrent: Bool, now: Date = .now, action: @escaping () -> Void) -> RefMenu.Choice {
        let worktree = facts.worktree
        return RefMenu.Choice(
            title: worktree.title,
            icon: Icon.worktree(isJJ: worktree.jjWorkspace != nil, isMain: worktree.isMain).nsImage,
            details: details(for: facts, now: now),
            count: count(for: facts),
            isCurrent: isCurrent,
            isEnabled: !worktree.isPrunable && !facts.isDeleting,
            // The lock's reason and what git said, under the folder, since
            // the second line has no room for a reason and the triangle has
            // no tooltip of its own in a menu.
            help: [worktree.path, worktree.lockReasonLine, StatusFailureNote.worktree(facts.statusFailure)?.help].compactMap(\.self).joined(separator: "\n"),
            action: isCurrent ? {} : action
        )
    }

    /// The second line: what agents are doing there, as in "Claude Code: Run
    /// the test suite · 6 min" or "2 agents working · 6 min", in amber while
    /// one waits for you (decisions 41 and 47), whether the worktree is going
    /// away or its folder is missing, what it's stuck partway through, how far
    /// its branch is from its upstream, or ahead of the main branch when it has
    /// never had one, whether it's locked, and last, its folder, which is the
    /// part to cut short.
    ///
    /// The agent's words and how long are two parts, and only the words may
    /// be cut short, at their end, when an agent's long line leaves the folder
    /// too little room. Everything else stays whole, so a long line can't hide
    /// how long or a worktree's conflicts.
    static func details(for facts: WorktreeFacts, now: Date = .now) -> [RefMenu.Detail] {
        let worktree = facts.worktree
        var details: [RefMenu.Detail] = []
        if let agent = facts.agent {
            let isWaiting = if case .waiting = agent.state { true } else { false }
            let color = isWaiting ? agentWaitingColor : nil
            let parts = agent.menuParts(now: now)
            details.append(RefMenu.Detail(
                parts.words.words,
                color: color,
                canBeCutShort: true,
                icons: parts.words.icons.compactMap(\.nsImage),
                spoken: parts.words.spoken
            ))
            if let time = parts.time { details.append(RefMenu.Detail(time, color: color)) }
        }
        if facts.isDeleting {
            details.append(RefMenu.Detail("Deleting…"))
        } else if worktree.isPrunable {
            details.append(RefMenu.Detail("Folder missing"))
        }
        if let unfinished = facts.unfinished {
            details.append(RefMenu.Detail(unfinished.title, color: unfinished.hasConflicts ? GitColors.red : nil))
        }
        if facts.isStale {
            details.append(RefMenu.Detail("Working copy stale", color: agentWaitingColor))
        }
        if let upstream = facts.upstream {
            if upstream.isGone {
                details.append(RefMenu.Detail("Upstream missing"))
            } else if let counts = counts(upstream) {
                details.append(RefMenu.Detail(counts))
            }
        } else if let main = facts.aheadOfMain {
            details.append(RefMenu.Detail("↑\(main.ahead.formatted()) ahead of \(main.main)"))
        }
        if worktree.isLocked { details.append(RefMenu.Detail("Locked")) }
        details.append(RefMenu.Detail((worktree.path as NSString).abbreviatingWithTildeInPath))
        return details
    }

    /// As in `↓3 ↑2`, in the order the title row shows them, or nil when the
    /// branch is up to date.
    static func counts(_ upstream: UpstreamCounts) -> String? {
        let parts = [
            upstream.behind > 0 ? "↓" + upstream.behind.formatted() : nil,
            upstream.ahead > 0 ? "↑" + upstream.ahead.formatted() : nil,
        ].compactMap(\.self)
        return parts.isEmpty ? nil : parts.joined(separator: " ")
    }

    /// Its uncommitted files, in orange as in the sidebar, or in red with a
    /// triangle when some have conflicts. A worktree whose files git can't
    /// list has an orange triangle without a number, as in the sidebar.
    static func count(for facts: WorktreeFacts) -> RefMenu.Count? {
        if facts.statusFailure != nil {
            return RefMenu.Count("", color: .systemOrange, icon: Icon.warning.nsImage)
        }
        guard facts.uncommittedFiles > 0 else { return nil }
        return facts.hasConflicts
            ? RefMenu.Count(facts.uncommittedFiles.formatted(), color: GitColors.red, icon: Icon.warning.nsImage)
            : RefMenu.Count(facts.uncommittedFiles.formatted(), color: .systemOrange)
    }

    /// The tooltip of a worktree's row in history: the branch's whole name and
    /// the shortcut that shows it, then what the menu says about it besides its
    /// agents, which the row says itself. It ends with the folder, and with
    /// the lock's reason and what git said on lines of their own.
    ///
    /// - Parameter index: Where the worktree is among them, for its shortcut.
    static func help(for facts: WorktreeFacts, index: Int?) -> String {
        var facts = facts
        facts.agent = nil
        // A jj workspace is never on a branch, so it's named as the
        // workspace it is (decision 143).
        var title = facts.worktree.jjWorkspace.map { "Workspace \($0)" } ?? facts.worktree.title
        if let index, index < 9 { title += "  ⌘\(index + 1)" }
        let details = details(for: facts).map(\.text).joined(separator: " · ")
        return [title, details, facts.worktree.lockReasonLine, StatusFailureNote.worktree(facts.statusFailure)?.help]
            .compactMap(\.self)
            .filter { !$0.isEmpty }
            .joined(separator: "\n")
    }

    /// The amber of the waiting mark, for the menu, which AppKit draws. Made
    /// from SwiftUI's color, it keeps both its light and its dark version.
    static let agentWaitingColor = NSColor(AgentColors.warn)

    /// What's known about each of a repository's worktrees. The one the window
    /// shows takes what its model last read, which is fresher than the
    /// sidebar's look.
    ///
    /// - Parameters:
    ///   - agents: What agents are doing in them, or nil while their marks are
    ///     turned off.
    ///   - list: The sidebar's list, in which the monitor finds the worktree
    ///     each agent is in.
    static func facts(of repository: ListedRepository, shown: String, model: RepositoryModel?, agents: AgentMonitor?, in list: RepositoryList) -> [WorktreeFacts] {
        repository.worktrees.map { worktree in
            var facts = WorktreeFacts(
                worktree: worktree,
                uncommittedFiles: repository.uncommittedFiles[worktree.path] ?? 0,
                hasConflicts: repository.conflictedWorktrees.contains(worktree.path),
                statusFailure: repository.statusFailures[worktree.path],
                unfinished: repository.unfinishedWork[worktree.path],
                upstream: worktree.branch.flatMap { repository.upstreams[$0] },
                aheadOfMain: worktree.branch.flatMap { repository.aheadOfMain[$0] },
                isDeleting: repository.deletingWorktrees.contains(worktree.path)
            )
            facts.agent = agents?.summary(forWorktree: worktree.path, in: list)
            // The shown worktree's history has every workspace's, so a squash
            // here marks the agent's workspace that it left stale.
            facts.isStale = worktree.path == shown
                ? model?.workspaceIsStale == true
                : model?.history?.jj?.workspace(at: worktree.path)?.isStale == true
            if worktree.path == shown, let branch = model?.branch {
                facts.unfinished = branch.unfinished
                if let status = branch.status, status.branch == worktree.branch {
                    let hasUpstream = status.upstream != nil || status.upstreamIsGone
                    facts.upstream = hasUpstream
                        ? UpstreamCounts(ahead: status.ahead, behind: status.behind, isGone: status.upstreamIsGone)
                        : nil
                    // The sidebar counts against the main branch only for a
                    // branch that had no upstream when it last looked.
                    if hasUpstream { facts.aheadOfMain = nil }
                }
            }
            return facts
        }
    }
}
