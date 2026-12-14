import SwiftUI

/// Where the review goes, which is the files of what's selected in history and
/// the diff of one of them (decision 175).
///
/// Beside history, the graph has the window's whole height, with the composer
/// floating at its foot. There's no room for that in a narrow window, where
/// the review goes under history, the branch has its row over it, and the
/// message box is under the files.
enum PanelArrangement: Equatable {
    /// Under history, with the files beside the diff.
    case under
    /// Beside history, with the files over the diff.
    case beside

    /// The narrowest history gets beside the review. It keeps room for a
    /// commit's subject after a few lanes, and for the composer's buttons.
    nonisolated static let minimumHistoryWidth = 320.0
    /// The narrowest the review gets beside history, which is what the diff
    /// has under history in a new window, with the sidebar and the refs panel
    /// beside it. So a new window has the review beside history.
    nonisolated static let minimumReviewWidth = 356.0
    /// The narrowest blame gets there: its gutter, which is 264 points and the
    /// lines' numbers, and about as much code as a narrow diff has.
    nonisolated static let minimumBlameWidth = 640.0
    /// How much of the width history takes until someone drags the line, and
    /// the most it takes, so that a wide window's room goes to the diff.
    nonisolated static let historyShare = 0.43
    nonisolated static let widestHistoryUntilDragged = 500.0

    /// The shortest the files and the diff get while the files are over it:
    /// a header and a few rows or lines.
    nonisolated static let minimumFilesHeight = 120.0
    nonisolated static let minimumDiffHeight = 160.0
    /// How much of the height the files take until someone drags the line.
    nonisolated static let filesShare = 0.32

    /// Whether the middle of the window has room for both, side by side. The
    /// window works it out as it's laid out, away from the main actor.
    ///
    /// - Parameter review: The narrowest the review can be.
    nonisolated static func fitsBeside(width: Double, review: Double = minimumReviewWidth) -> Bool {
        width >= minimumHistoryWidth + 1 + review
    }

    /// How wide history is beside the review, from how wide someone dragged
    /// it, or 0 until they do. It leaves the review its narrowest.
    nonisolated static func historyWidth(_ wanted: Double, in width: Double, review: Double = minimumReviewWidth) -> Double {
        let widest = max(minimumHistoryWidth, width - review - 1)
        let start = min((width * historyShare).rounded(), widestHistoryUntilDragged)
        return min(max(wanted > 0 ? wanted : start, minimumHistoryWidth), widest)
    }

    /// How tall the files are over the diff, from how tall someone dragged
    /// them, or 0 until they do. It leaves the diff its shortest.
    nonisolated static func filesHeight(_ wanted: Double, in height: Double) -> Double {
        let tallest = max(minimumFilesHeight, height - minimumDiffHeight - 1)
        return min(max(wanted > 0 ? wanted : (height * filesShare).rounded(), minimumFilesHeight), tallest)
    }
}

extension EnvironmentValues {
    /// Whether the panels under history can fold down to their headers, which
    /// they can't in a window wide enough to have them beside it, where that
    /// would give history nothing.
    @Entry var canMinimizePanels = true
}

extension Binding where Value == LowerPanelSize {
    /// The size, as a window with the review beside history has it, where
    /// minimized panels are at their regular size.
    var withoutMinimized: Binding<LowerPanelSize> {
        Binding {
            wrappedValue == .minimized ? .regular : wrappedValue
        } set: {
            wrappedValue = $0 == .minimized ? .regular : $0
        }
    }
}
