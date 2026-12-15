import AgentHooks
import Foundation

/// How many of a repository's agents are in one state that asks something of
/// someone, and where, for the row along the top of the window (decisions 176
/// and 187).
struct AgentCount: Equatable, Identifiable {
    /// The states, in the order in which they need someone.
    enum State: Int, CaseIterable {
        case waiting
        /// The agent's turn ended with an error.
        case stopped
        /// The agent's turn ended since someone last looked.
        case finished

        /// The state of a session that has something for someone to do or look
        /// at. One that's working doesn't, and its row in history says so.
        init?(_ phase: AgentPhase) {
            switch phase {
            case .idle, .working: return nil
            case .waiting: self = .waiting
            case .finished(let failed): self = failed ? .stopped : .finished
            }
        }
    }

    /// A worktree with agents in that state.
    struct Place: Equatable {
        var worktree: String
        var summary: AgentSummary
    }

    var state: State
    /// The one whose agent has been in the state longest first.
    var places: [Place]

    var id: State { state }
    var agents: Int { places.map(\.summary.sessions).reduce(0, +) }

    /// The words after the mark, as in "1 needs approval", "2 waiting for
    /// you" or "3 finished". Agents that wait for an answer and agents that wait
    /// for approval are counted together, as waiting.
    var words: String {
        let count = agents.formatted()
        switch state {
        case .waiting where places.allSatisfy { $0.summary.state == .waiting(.permission) }:
            return "\(count) \(agents == 1 ? "needs" : "need") approval"
        case .waiting: return "\(count) waiting for you"
        case .stopped: return "\(count) stopped"
        case .finished: return "\(count) finished"
        }
    }

    /// The worktree a click shows: the one whose agent has been at it longest,
    /// or the next one when that's what the window already shows, so that
    /// clicking again goes through all of them. It's nil when the window shows
    /// the only one, since there's nowhere to go then.
    ///
    /// - Parameter shown: The folder of the worktree whose row is selected in
    ///   history, or nil while something else is.
    func destination(from shown: String?) -> String? {
        guard let index = places.firstIndex(where: { $0.worktree == shown }) else { return places.first?.worktree }
        return places.count > 1 ? places[(index + 1) % places.count].worktree : nil
    }

    /// The tooltip: what the agents in each worktree are doing, on a line each,
    /// as in "offline-maps: Codex is waiting for you to allow: git push, for 2
    /// minutes".
    ///
    /// - Parameter title: What a worktree is called, by its folder.
    func help(now: Date, title: (String) -> String) -> String {
        places.map { place in
            let agents = place.summary.sessions == 1 ? place.summary.hosts.first?.name ?? "An agent" : "\(place.summary.sessions) agents"
            return title(place.worktree) + ": " + (state == .stopped ? "\(agents) stopped with an error" : place.summary.help(now: now))
        }.joined(separator: "\n")
    }
}

extension AgentMonitor {
    /// How many agents are in each state that needs someone in some worktrees,
    /// without the states nobody's in. What has finished counts until someone looks at its
    /// worktree, as its mark shows until then.
    func counts(forWorktrees paths: [String], in list: RepositoryList) -> [AgentCount] {
        var places: [AgentCount.State: [AgentCount.Place]] = [:]
        for path in paths {
            let byState = Dictionary(grouping: unseenSessions(inWorktree: path, in: list)) { AgentCount.State($0.phase) }
            for (state, sessions) in byState {
                guard let state, let summary = AgentSummary(sessions) else { continue }
                places[state, default: []].append(AgentCount.Place(worktree: path, summary: summary))
            }
        }
        return AgentCount.State.allCases.compactMap { state in
            places[state].map { places in
                AgentCount(state: state, places: places.sorted { ($0.summary.since, $0.worktree) < ($1.summary.since, $1.worktree) })
            }
        }
    }
}
