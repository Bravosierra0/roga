import AgentEngine
import IconUI
import SwiftUI

/// The Describe button in the row inside the message box (decisions 41, 98
/// and 186). It says Describe with the agent's icon in front while the box is
/// empty (decision 161), or the icon alone when the row is short of room, and
/// Rewrite once the box has words for the agent to start from, with a chevron
/// beside it that opens the agent popover, as a card over the button, for
/// choosing the agent, its model and its effort.
///
/// It's as flat as the rest of the row until the pointer arrives
/// (decision 180). The agent's icon is what marks it as an agent's command at
/// rest, and the orange line that marks every such command (decision 68)
/// comes with the pointer, along with the gray and the thin line that cuts it
/// in two.
struct GenerateButton<Choices: View>: View {
    /// The agent a click runs.
    let agent: NamedAgent
    /// Whether the box has text, which the agent then rewrites rather than
    /// starting afresh.
    let rewrites: Bool
    /// Whether it's only the agent's icon, for a row that's short of room.
    var isCompact = false
    /// Whether it describes a jj workspace's working copy (decision 157).
    var describes = false
    let readiness: MessageGenerator.Readiness
    @Binding var isChoosing: Bool
    let generate: () -> Void
    @ViewBuilder let choices: () -> Choices
    @State private var isHovering: Bool

    /// - Parameter isHovering: Whether it starts out with the pointer over it,
    ///   for pictures of it.
    init(
        agent: NamedAgent,
        rewrites: Bool,
        isCompact: Bool = false,
        describes: Bool = false,
        readiness: MessageGenerator.Readiness,
        isChoosing: Binding<Bool>,
        isHovering: Bool = false,
        generate: @escaping () -> Void,
        @ViewBuilder choices: @escaping () -> Choices
    ) {
        self.agent = agent
        self.rewrites = rewrites
        self.isCompact = isCompact
        self.describes = describes
        self.readiness = readiness
        _isChoosing = isChoosing
        _isHovering = State(initialValue: isHovering)
        self.generate = generate
        self.choices = choices
    }

    private var isEnabled: Bool { readiness == .ready }

    /// Whether its edges show, which they do for the pointer and while the
    /// popover it opens is there.
    private var isRaised: Bool { isEnabled && (isHovering || isChoosing) }

    var body: some View {
        let title = Self.title(agent: agent, rewrites: rewrites, isCompact: isCompact, describes: describes)
        HStack(spacing: 0) {
            Button(action: generate) {
                HStack(spacing: BoxRow.gap) {
                    if let icon = title.icon {
                        BoxRow.icon(icon)
                            .foregroundStyle(isEnabled && title.words.isEmpty ? Color.primary : DialogColors.note)
                    }
                    if !title.words.isEmpty {
                        Text(title.words)
                            .lineLimit(1)
                    }
                }
                .padding(.leading, BoxRow.padding)
                .padding(.trailing, Self.chevronGap)
                .frame(maxHeight: .infinity)
                .contentShape(Rectangle())
            }
            // The tooltip goes outside what's disabled, since it's what says
            // why the button can't be pressed.
            .disabled(!isEnabled)
            .help(Self.help(agent: agent, rewrites: rewrites, readiness: readiness, describes: describes))
            .accessibilityLabel(describes ? "Describe with \(agent.name)" : rewrites ? "Rewrite with \(agent.name)" : Self.title(agent: agent).spoken)
            Rectangle()
                .fill(isRaised ? SettingsColors.line : .clear)
                .frame(width: 1)
            Button {
                isChoosing.toggle()
            } label: {
                BoxRow.chevron
                    .padding(.leading, Self.chevronGap)
                    .padding(.trailing, BoxRow.padding)
                    .frame(maxHeight: .infinity)
                    .contentShape(Rectangle())
            }
            .opensOnPress($isChoosing)
            .disabled(!isEnabled)
            .help("Choose an Agent")
            .accessibilityLabel("Choose an Agent")
        }
        .buttonStyle(BoxToolStyle())
        .font(.system(size: BoxRow.fontSize))
        .foregroundStyle(isEnabled ? Color.primary : DialogColors.note)
        .frame(height: BoxRow.toolHeight)
        .background(isRaised ? DialogColors.card : .clear)
        .clipShape(RoundedRectangle(cornerRadius: BoxRow.cornerRadius, style: .continuous))
        .overlay {
            AgentOutline(shape: .outline(cornerRadius: BoxRow.cornerRadius), showsLine: isRaised, isEnabled: isEnabled, isHovering: isHovering, isLit: isChoosing)
        }
        .onHover { isHovering = $0 }
        .fixedSize()
        // A card, as the branch row's popovers are (decision 139), over the
        // whole button and lined up with it, since the message box is near
        // the window's bottom. A press on either half while it's open is the
        // button's: the chevron closes it, and Describe runs what was picked.
        .cardPopover(isPresented: $isChoosing, placement: .above) {
            choices()
        }
    }

    /// The room on either side of the thin line before the chevron.
    private static var chevronGap: CGFloat { 3 }
}

extension GenerateButton {
    /// What the main button says while the box is empty: Describe after the
    /// agent's icon, which is how it says which agent a click runs, since the
    /// popover is the only other place that says (decision 161).
    static func title(agent: NamedAgent) -> AgentWords {
        AgentWords(agent, "Describe", named: "Describe with \(agent.shortName)")
    }

    /// What it says once the box has words, where the chevron beside it and its
    /// tooltip say which agent, and the box is short of room for more.
    static var rewriteTitle: String { "Rewrite" }

    /// What the main button says: Rewrite once the box has words, and
    /// otherwise Describe, each after the agent's icon, or the icon alone when
    /// the row is short of room. In a jj workspace it says Describe, whatever's
    /// in the box, since the agent's words go on the change rather than in the
    /// box (decision 157). A custom agent has no icon, so Describe names it
    /// instead until the row is short of room, and Rewrite stays a word.
    static func title(agent: NamedAgent, rewrites: Bool, isCompact: Bool, describes: Bool = false) -> AgentWords {
        let word = rewrites && !describes ? rewriteTitle : "Describe"
        let named = rewrites && !describes ? rewriteTitle : "\(word) with \(agent.shortName)"
        guard isCompact else { return AgentWords(agent, word, named: named) }
        return AgentWords(icon: agent.icon, words: agent.icon == nil ? word : "", spoken: named)
    }

    /// How wide the button is with those words: the icon, the words, the thin
    /// line and the chevron, and the room between them.
    static func width(agent: NamedAgent, rewrites: Bool, isCompact: Bool, describes: Bool = false) -> CGFloat {
        let title = title(agent: agent, rewrites: rewrites, isCompact: isCompact, describes: describes)
        let icon = title.icon == nil ? 0 : BoxRow.iconSize + (title.words.isEmpty ? 0 : BoxRow.gap)
        let words = title.words.isEmpty ? 0 : BoxRow.width(title.words)
        return 2 * BoxRow.padding + icon + words + 2 * chevronGap + 1 + BoxRow.chevronSize
    }

    /// What the main button's tooltip says: why it can't run when there's
    /// nothing to describe or a rebase has stopped, and otherwise what a click does. While
    /// the box is busy for a while, as when a commit is being made, it leaves
    /// out the shortcut, which can't run yet either.
    static func help(agent: NamedAgent, rewrites: Bool, readiness: MessageGenerator.Readiness, describes: Bool = false) -> String {
        let words = describes
            ? "Describe the working copy with \(agent.name)"
            : rewrites ? "Rewrite the commit message with \(agent.name) using the current draft" : "Describe the changes with \(agent.name)"
        switch readiness {
        case .ready:
            return "\(words) (\(RepositoryCommands.generateMessageShortcut.symbols))"
        case .nothingStaged:
            return "Stage changes to describe them"
        case .nothingChanged:
            return describes ? "Edit files to describe the working copy" : "Edit files to describe the changes"
        case .rebasing:
            return "Finish the rebase to describe changes"
        case .busy:
            return words
        }
    }
}

/// Whether the message box shows the Describe button, and how (decision 41).
enum GenerateButtonState: Equatable {
    /// Agents are off, no agent can be used, or an agent is writing
    /// already, and Stop is in its place.
    case hidden
    /// `describes` is whether it describes a jj workspace's working copy,
    /// where it doesn't say Rewrite (decision 157).
    case shown(agent: NamedAgent, rewrites: Bool, readiness: MessageGenerator.Readiness, describes: Bool = false)

    init(agent: NamedAgent?, hasText: Bool, isWriting: Bool, readiness: MessageGenerator.Readiness, describes: Bool = false) {
        guard let agent, !isWriting else {
            self = .hidden
            return
        }
        self = .shown(agent: agent, rewrites: hasText && !describes, readiness: readiness, describes: describes)
    }
}
