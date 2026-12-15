import GitCore
import MenuUI
import SwiftUI

/// What the window does with the worktrees of the repository it shows, from
/// their rows in history and the menu on the repository's name (decision 176).
struct WorktreeActions {
    let repository: ListedRepository
    /// Shows the worktree in this folder in the window.
    var show: (String) -> Void
    /// Opens the worktree in this folder in a new window.
    var openInNewWindow: (String) -> Void
    /// Asks for the name of a new branch in a new worktree, which starts from
    /// the worktree in this folder, on a card that hangs from the menu it was
    /// asked for in, or from the repository's name.
    var newWorktree: (_ from: String, _ place: MenuAnchor.Place?) -> Void
    /// Asks where a worktree whose folder is missing is now.
    var locate: (Worktree) -> Void
    var delete: (Worktree) -> Void
    /// Takes the lock off a locked worktree.
    var unlock: (Worktree) -> Void
    /// Nil in a standalone window, where there's no sidebar (decision 169).
    var removeRepository: (() -> Void)?

    /// A worktree's menu, which is its row's in the sidebar.
    func menu(forWorktree worktree: Worktree, terminal: TerminalApp) -> [RefMenu.Entry] {
        // The repository's own folder can't be deleted, and what's done with
        // the repository is on its name.
        guard !worktree.isMain else { return menu(forMain: worktree, terminal: terminal, remove: nil) }
        return SidebarMenus.entries(
            forWorktree: worktree,
            isDeleting: repository.deletingWorktrees.contains(worktree.path),
            makesJJWorkspaces: repository.makesJJWorkspaces,
            terminal: terminal,
            actions: SidebarMenus.WorktreeActions(
                openInNewWindow: { openInNewWindow(worktree.path) },
                newWorktree: { newWorktree(worktree.path, MenuAnchor.current) },
                locate: { locate(worktree) },
                delete: { delete(worktree) },
                unlock: { unlock(worktree) },
                reveal: reveal,
                openInTerminal: openInTerminal
            )
        )
    }

    /// The repository's menu, which is its row's in the sidebar, for a
    /// right-click on its name.
    func menuForRepository(terminal: TerminalApp) -> [RefMenu.Entry] {
        guard let main = repository.worktrees.first, main.isMain else { return [] }
        return menu(forMain: main, terminal: terminal, remove: removeRepository)
    }

    private func menu(forMain main: Worktree, terminal: TerminalApp, remove: (() -> Void)?) -> [RefMenu.Entry] {
        SidebarMenus.entries(
            forRepository: main,
            cantOpen: false,
            makesJJWorkspaces: repository.makesJJWorkspaces,
            terminal: terminal,
            actions: SidebarMenus.RepositoryActions(
                openInNewWindow: { openInNewWindow(main.path) },
                newWorktree: { newWorktree(main.path, MenuAnchor.current) },
                // It's open, so nobody has to find it.
                locate: {},
                remove: remove,
                reveal: reveal,
                openInTerminal: openInTerminal
            )
        )
    }
}

/// A new worktree that someone has asked for in a window and not named yet.
struct NewWorktreeRequest: Equatable {
    /// The worktree it starts from.
    var start: WorktreeSelection
    /// The row whose menu asked for it, which its card hangs from, or nil for
    /// the repository's name.
    var place: MenuAnchor.Place?

    static func == (a: Self, b: Self) -> Bool {
        a.start == b.start && a.place?.view === b.place?.view && a.place?.rect == b.place?.rect
    }
}
