import Testing
@testable import RogaUI

/// What the lip over the composer says, which is one thing at a time.
@Suite
struct GraphComposerTests {
    typealias Lip = GraphComposer.Lip

    @Test func whatRogaIsDoingComesBeforeEverythingElse() {
        #expect(Lip.shown(hasActivity: true, isCheckingOut: true, agentWaits: true, changesWait: true) == .activity)
    }

    @Test func anAgentThatWaitsComesBeforeTheChanges() {
        #expect(Lip.shown(hasActivity: false, isCheckingOut: true, agentWaits: true, changesWait: true) == .checkout)
        #expect(Lip.shown(hasActivity: false, isCheckingOut: false, agentWaits: true, changesWait: true) == .agent)
    }

    @Test func theChangesWaitWhileNothingElseDoes() {
        #expect(Lip.shown(hasActivity: false, isCheckingOut: false, agentWaits: false, changesWait: true) == .waiting)
        #expect(Lip.shown(hasActivity: false, isCheckingOut: false, agentWaits: false, changesWait: false) == nil)
    }

    @Test func itCountsTheFiles() {
        #expect(RepositoryModel.filesTitle(1, isJJ: false) == "1 uncommitted file")
        #expect(RepositoryModel.filesTitle(3, isJJ: false) == "3 uncommitted files")
        #expect(RepositoryModel.filesTitle(0, isJJ: true) == "No changed files")
        #expect(RepositoryModel.filesTitle(2, isJJ: true) == "2 changed files")
    }
}
