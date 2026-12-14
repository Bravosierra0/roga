import AppKit
import GitCore
import HistoryUI
import MenuUI
import SwiftUI

/// Places the AppKit commit list in SwiftUI (decision 7). The list reads
/// rows from the model itself, and SwiftUI only tells it when history or the
/// selected row has changed.
struct CommitList: NSViewRepresentable {
    let model: RepositoryModel
    /// The model's history version, so that SwiftUI updates the list when it
    /// changes.
    let version: Int
    /// The model's selected rows, which are set from outside the list when a
    /// new history puts the commit in another row, or when the commit panel
    /// goes to a parent, or when a branch is reviewed.
    let selectedRows: IndexSet
    /// How much of the list's foot the composer covers (decision 175).
    var footRoom: CGFloat = 0
    /// Shows one of the repository's worktrees in the window, by its folder,
    /// with a commit selected in it.
    let showWorktree: (String, ObjectID?) -> Void

    func makeCoordinator() -> Coordinator {
        Coordinator(model: model)
    }

    func makeNSView(context: Context) -> NSScrollView {
        context.coordinator.controller.scrollView
    }

    func updateNSView(_ view: NSScrollView, context: Context) {
        context.coordinator.showWorktree = showWorktree
        context.coordinator.worktreeMenu = context.environment.worktreeRowMenu
        context.coordinator.agentAnimationName = context.environment[ListedRepository.self]?.folderName ?? ""
        context.coordinator.controller.footRoom = footRoom
        context.coordinator.show(version, selecting: selectedRows)
    }

    final class Coordinator {
        let controller: CommitTableController
        var showWorktree: (String, ObjectID?) -> Void = { _, _ in }
        /// What right-clicking a worktree's row offers besides what the
        /// changes in it do.
        var worktreeMenu: (String) -> [RefMenu.Entry] = { _ in [] }
        /// The repository's folder name, which picks the daily animation of an
        /// agent's mark (decision 171).
        var agentAnimationName = ""
        private var shownVersion: Int?
        /// What agents say in the worktrees' rows, by the worktree's folder.
        /// Each one is kept while its worktree has a row, so that nothing in
        /// it starts over as the rows around it change.
        private var labels: [String: LiveRowLabelView] = [:]

        private let model: RepositoryModel

        init(model: RepositoryModel) {
            self.model = model
            controller = CommitTableController(source: CommitTableController.Source(
                count: { model.rowCount },
                content: { model.rowContent($0) },
                loadText: { await model.loadText(for: $0) },
                selectRows: { _ in }
            ))
            controller.source.selectRows = { [unowned self] rows in
                // A click on another worktree's row shows that worktree, whose
                // row is in the same place (decision 176).
                if rows.count == 1, let row = rows.first, let worktree = model.otherWorktree(atRow: row) {
                    showWorktree(worktree, nil)
                } else {
                    model.selectRows(rows)
                }
            }
            controller.source.rowsBeforeCommits = { model.rowOffset }
            controller.source.label = { [unowned self] row in label(atRow: row, of: model) }
            controller.source.toggleFold = { model.toggleTopRows() }
            // The window builds a new list each time it shows the worktree, and
            // a list that's gone shows nothing.
            model.rowsInView = { [weak controller = self.controller] in controller?.rowsInView ?? 0..<0 }
            controller.source.checkOut = { [unowned self] badge in
                model.checkOut(badge) { [unowned self] in showWorktree($0, $1) }
            }
            controller.source.goToRow = { [unowned self] row in
                model.goToRow(row) { [unowned self] in showWorktree($0, $1) }
            }
            controller.source.menuEntries = { [unowned self] row, badge in
                model.menuEntries(forRow: row, badge: badge, worktreeMenu: worktreeMenu) { [unowned self] in showWorktree($0, $1) }
            }
            controller.source.pointAtRow = { row in model.pointAt(row: row) }
            controller.source.resolveConflict = { row in model.resolveConflict(atRow: row) }
            controller.source.cancel = { model.leaveFileScope() }
        }

        func show(_ version: Int, selecting rows: IndexSet) {
            if version != shownVersion {
                shownVersion = version
                let worktrees = Set(model.topRows.compactMap(\.worktree))
                labels = labels.filter { worktrees.contains($0.key) }
                controller.reloadData()
            }
            controller.select(rows: rows)
        }

        /// What an agent says in a worktree's row, or nil for a row that says
        /// something else.
        private func label(atRow row: Int, of model: RepositoryModel) -> NSView? {
            guard model.agentWords(atRow: row) != nil, let worktree = model.topRows[row].worktree else { return nil }
            if let label = labels[worktree] { return label }
            let label = LiveRowLabelView(rootView: LiveRowLabel(model: model, worktree: worktree, animationName: agentAnimationName))
            labels[worktree] = label
            return label
        }
    }
}
