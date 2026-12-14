import CommitGraph
import GitCore
import HistoryUI
import IconUI
import SwiftUI

/// What floats at the foot of the graph while the review is beside it
/// (decision 175), and says where the worktree stands, in three parts:
///
/// - The strip is always there. It has the branch, what its agent is doing,
///   the counts that push and pull, and Fetch, which the branch's row has
///   where the review is under history.
/// - The card over it is the message box, while the row for uncommitted
///   changes is selected.
/// - The lip on top says what's waiting or what just happened, one thing at a
///   time (`Lip`).
///
/// With another commit selected the card folds away, and the lip says how many
/// files are waiting and how the message begins. Only one button is ever filled
/// with the brand's orange: Commit in the card, or Push or Pull in the strip
/// once there's nothing to commit.
struct GraphComposer: View {
    let model: RepositoryModel
    let worktree: Worktree
    let monitor: AgentMonitor
    let list: RepositoryList
    /// The repository's name, for the branch's popover.
    let repositoryName: String
    /// The repository's folder name, which picks the daily animation of an
    /// agent's mark (decision 171).
    let folderName: String
    /// Goes to the refs panel's filter, or nil when the refs panel doesn't fit.
    let switchBranch: (() -> Void)?
    /// Takes the worktree's lock off, from the branch's popover.
    let unlock: () -> Void
    /// Shows one of the repository's worktrees in the window.
    let showWorktree: (String, ObjectID?) -> Void
    /// Whether the strip shows what agents are doing, as the branch's row does.
    var marks = AgentMarksSetting()
    @Environment(\.accessibilityReduceMotion) private var reducesMotion

    /// The space between it and the graph's sides and bottom.
    private static let margin: CGFloat = 12
    /// How wide it gets, so that a message's lines stay easy to read beside a
    /// wide graph.
    private static let widest: CGFloat = 640
    /// As round as the cards that open from it.
    private static let cornerRadius = CardPopoverMetrics.cornerRadius
    private static let stripHeight: CGFloat = 38
    private static let lipHeight: CGFloat = 34
    /// How far the lip stands in from the card's sides.
    private static let lipInset: CGFloat = 12
    /// How tall the fade over it is, where history's rows go under it.
    private static let fadeHeight: CGFloat = 20

    private var motion: Animation? { reducesMotion ? nil : .snappy(duration: 0.24) }

    /// What the lip says.
    enum Lip: Equatable {
        /// What Roga is doing or just did, with Undo, or what the worktree is
        /// stuck partway through.
        case activity
        /// A checkout that's taking a while.
        case checkout
        /// An agent that waits for you.
        case agent
        /// The uncommitted changes, while something else is selected.
        case waiting

        /// The one the lip says, the most pressing first, or nil for no lip.
        static func shown(hasActivity: Bool, isCheckingOut: Bool, agentWaits: Bool, changesWait: Bool) -> Lip? {
            if hasActivity { return .activity }
            if isCheckingOut { return .checkout }
            if agentWaits { return .agent }
            return changesWait ? .waiting : nil
        }
    }

    var body: some View {
        BranchActivity(branch: model.branch, switchBranch: switchBranch) { words, counts, speaks in
            composer(words: words, counts: counts, rogaIsSpeaking: speaks)
        }
        .environment(\.branchCardPlacement, .above)
    }

    private func composer(words: BranchWords, counts: BranchCounts, rogaIsSpeaking: Bool) -> some View {
        let line = BranchBar.agentLine(worktree: worktree, monitor: monitor, marks: marks, list: list)
        let showsCard = model.showsMessageBox
        let lip = worktree.isBare ? nil : Lip.shown(
            hasActivity: rogaIsSpeaking || BranchWords.isStuck(model.branch),
            isCheckingOut: model.phase.isReady && model.slowCheckout != nil,
            agentWaits: line?.isWaiting == true,
            changesWait: !showsCard && model.hasChangesWaiting
        )
        let shape = RoundedRectangle(cornerRadius: Self.cornerRadius, style: .continuous)
        return VStack(spacing: 0) {
            if let lip {
                self.lip(lip, words: words, line: line)
                    // Its bottom edge goes under the card's top one.
                    .padding(.bottom, -1)
                    .transition(.move(edge: .bottom).combined(with: .opacity))
            }
            VStack(spacing: 0) {
                if showsCard {
                    CommitBox(composer: model.composer, isFloating: true) {
                        model.selectedChanges.askForFocus()
                    }
                    .fixedSize(horizontal: false, vertical: true)
                    .transition(.opacity)
                    Rectangle()
                        .fill(Palette.separator)
                        .frame(height: 1)
                }
                strip(line: lip == .agent ? nil : line, counts: counts, showsCard: showsCard)
            }
            .background(Palette.surface)
            .clipShape(shape)
            .overlay { shape.strokeBorder(CardPopoverMetrics.line) }
            .overlay {
                // The light goes around the composer while an agent writes in
                // it, as it goes along the box's edge under the files
                // (decision 68).
                if showsCard, model.composer.generator.isWriting {
                    AgentOutline(shape: .outline(cornerRadius: Self.cornerRadius), showsLine: false, isWorking: true)
                }
            }
            .background {
                shape
                    .fill(Palette.surface)
                    .shadow(color: CardPopoverMetrics.edgeShadow, radius: 1, y: 0.5)
                    .shadow(color: Self.shadow, radius: 8, y: 3)
            }
            .zIndex(1)
        }
        .frame(maxWidth: Self.widest)
        .padding(.horizontal, Self.margin)
        .padding(.bottom, Self.margin)
        .padding(.top, Self.fadeHeight)
        .frame(maxWidth: .infinity)
        .background {
            // History's rows fade out as they go under it, and none show
            // beside it, so that a press there doesn't select one.
            VStack(spacing: 0) {
                LinearGradient(colors: [Palette.surface.opacity(0), Palette.surface], startPoint: .top, endPoint: .bottom)
                    .frame(height: Self.fadeHeight)
                    .allowsHitTesting(false)
                Palette.surface
            }
        }
        .animation(motion, value: showsCard)
        .animation(motion, value: lip)
        .accessibilityElement(children: .contain)
    }

    /// Fainter than an open card's, since the composer stays, and stronger in
    /// the dark, where a shadow hardly shows on gray.
    private static let shadow = Color(nsColor: NSColor(name: nil) { appearance in
        NSColor(white: 0, alpha: appearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua ? 0.45 : 0.14)
    })

    // MARK: The strip

    private func strip(line: AgentLine?, counts: BranchCounts, showsCard: Bool) -> some View {
        var counts = counts
        // Pushing or pulling is what's next only once there's nothing to
        // commit.
        counts.isNext = !showsCard && !model.hasChangesWaiting
        // The filled button says how many itself.
        let status = model.branch.status
        let saysCount = counts.isNext && ((status?.behind ?? 0) > 0 || ((status?.ahead ?? 0) > 0 && status?.push != nil))
        return HStack(spacing: 0) {
            if worktree.isBare {
                Text(worktree.title)
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)
                    .padding(.leading, BranchBar.leadingPadding)
                Spacer(minLength: 0)
            } else {
                BranchControl(
                    branch: model.branch, worktree: worktree, repositoryName: repositoryName,
                    switchBranch: switchBranch, unlock: unlock, jj: model.jjBranchLine,
                    upstreamShown: line == nil && !saysCount ? .wholeOrNot : .hidden, offersNewBranch: true
                )
                .background {
                    Color.clear.modifier(NewRefPopovers(branch: model.branch, worktree: worktree, showWorktree: showWorktree, opensOnPress: false))
                }
                .padding(.leading, BranchBar.leadingPadding - BranchBar.partPadding)
                .layoutPriority(1)
                if let line {
                    HStack(spacing: 0) {
                        BranchBarDivider()
                        BranchAgentLine(line: line, monitor: monitor, model: model, repositoryName: folderName)
                    }
                    // Its words are the first to be cut short.
                    .layoutPriority(-1)
                    .transition(.opacity)
                }
                Spacer(minLength: 6)
                    .layoutPriority(-2)
                HStack(spacing: 2) {
                    counts
                        .fixedSize()
                    BranchButtons(branch: model.branch, worktree: worktree, showWorktree: showWorktree, showOperationLog: model.showOperationLog, showsNewBranch: false)
                }
                .layoutPriority(2)
            }
        }
        .lineLimit(1)
        .padding(.trailing, 3)
        .frame(height: Self.stripHeight)
        .frame(maxWidth: .infinity)
        // A step of gray under the message, as a header has over a list.
        .background(showsCard ? Palette.titleRow : Palette.surface)
        .animation(reducesMotion ? nil : .easeOut(duration: 0.2), value: line == nil)
    }

    // MARK: The lip

    private func lip(_ lip: Lip, words: BranchWords, line: AgentLine?) -> some View {
        let shape = UnevenRoundedRectangle(topLeadingRadius: Self.cornerRadius - 1, topTrailingRadius: Self.cornerRadius - 1, style: .continuous)
        return Group {
            switch lip {
            case .activity:
                alone(words)
                    .fixedSize()
                    .padding(.leading, 4)
            case .checkout:
                CheckoutNote(model: model)
                    .padding(.leading, 11)
            case .agent:
                if let line {
                    BranchAgentLine(line: line, monitor: monitor, model: model, repositoryName: folderName)
                        .padding(.horizontal, 3)
                }
            case .waiting:
                WaitingChanges(model: model)
            }
        }
        .lineLimit(1)
        .frame(maxWidth: .infinity, alignment: .leading)
        .frame(height: Self.lipHeight)
        .background(Palette.surface)
        .clipShape(shape)
        .overlay { shape.strokeBorder(CardPopoverMetrics.line) }
        .padding(.horizontal, Self.lipInset)
    }

    /// Roga's words without the line that comes before them after the branch.
    private func alone(_ words: BranchWords) -> BranchWords {
        var words = words
        words.startsWithLine = false
        return words
    }
}

/// The lip's words about the uncommitted changes while another commit is
/// selected: how many files, with their row's hollow dot in history, and how
/// the message begins. A click goes back to them, with the keyboard in the
/// message.
private struct WaitingChanges: View {
    let model: RepositoryModel
    @State private var isHovering = false

    var body: some View {
        let draft = model.composer.shownMessage.prefix { !$0.isNewline }
        let hasFailed = model.statusFailure != nil
        let title = hasFailed ? RepositoryModel.statusFailureTitle : RepositoryModel.filesTitle(model.uncommittedFiles, isJJ: model.isJJWorkspace)
        Button(action: model.writeMessage) {
            HStack(spacing: 8) {
                Circle()
                    .strokeBorder(dotColor, lineWidth: 2)
                    .frame(width: 9, height: 9)
                    .accessibilityHidden(true)
                Text(title)
                    .fontWeight(.medium)
                    .foregroundStyle(hasFailed ? Palette.red : .primary)
                    .fixedSize()
                if !draft.isEmpty {
                    Text(draft)
                        .foregroundStyle(.secondary)
                        .truncationMode(.tail)
                }
                Spacer(minLength: 0)
                Icon.chevronUp.image
                    .font(.system(size: 11, weight: .medium))
                    .foregroundStyle(.secondary)
                    .accessibilityHidden(true)
            }
            .font(.system(size: 12.5))
            .monospacedDigit()
            .padding(.horizontal, 12)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
            .background(isHovering ? Palette.hover : .clear)
            .contentShape(Rectangle())
            .onHover { isHovering = $0 }
        }
        .buttonStyle(.plain)
        .help(model.isJJWorkspace ? "Show Working Copy" : "Show Uncommitted Changes")
        .accessibilityLabel(title)
        .accessibilityValue(String(draft))
    }

    /// The color of the uncommitted row's dot, or gray in a file's history
    /// that leaves the row out.
    private var dotColor: Color {
        guard let row = model.workingTreeRow, let color = model.rowContent(row).lanes?.color else { return .secondary }
        return Palette.lane(color)
    }
}
