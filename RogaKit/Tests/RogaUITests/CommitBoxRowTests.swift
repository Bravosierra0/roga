import AgentEngine
import AppKit
import GitCore
import GitRunner
import RepositoryEngine
import SwiftUI
import TestSupport
import Testing
@testable import RogaUI

/// The row of buttons under the message (decision 180): what its count says,
/// how it gives up words when it's short of room, and that each button is as
/// wide as the row thinks it is.
@Suite(.timeLimit(.minutes(1)), .removesTemporaryFolders)
struct CommitBoxRowTests {
    private func width(_ view: some View) -> CGFloat {
        NSHostingView(rootView: view.buttonStyle(BoxToolStyle()).font(.system(size: BoxRow.fontSize))).fittingSize.width
    }

    private func composer() async throws -> CommitComposer {
        let path = try makeTemporaryFolder()
        let git = try await TestGit.make()
        _ = try await git.text(GitCommand(["init", "--quiet"], in: path))
        let session = try await RepositorySession.open(containing: path, git: git)
        return RepositoryModel(session: session, worktree: path, keepsCommitGraphCurrent: { false }).composer
    }

    // MARK: The count

    @Test func countsEachFileOnceAndTheLinesOfAll() throws {
        func file(_ path: String, _ added: Int, _ removed: Int) -> DiffFile {
            DiffFile(status: .modified, path: path, oldMode: 0o100644, newMode: 0o100644, lines: .init(added: added, removed: removed))
        }
        let changes = WorktreeChanges(fileCount: 3, unstaged: [file("a", 20, 4), file("b", 5, 0)], untracked: [], staged: [file("a", 6, 2), file("c", 0, 0)])
        let count = try #require(ChangeCount(changes))
        #expect(count == ChangeCount(files: 3, added: 31, removed: 6))
        #expect(count.filesWords == "3 files")
        #expect(count.spoken == "3 files, 31 lines added and 6 removed")
        #expect(ChangeCount(WorktreeChanges()) == nil)
        // A picture has no lines to count.
        let picture = ChangeCount(files: 1, added: 0, removed: 0)
        #expect(!picture.hasLines)
        #expect(picture.spoken == "1 file")
    }

    // MARK: Room

    @Test func givesUpWordsOneStepAtATime() {
        let steps = BoxRowFit.widestFirst
        #expect(steps.first == BoxRowFit())
        // Commit's count goes first of what shows every time, since the
        // message's place says it.
        #expect(steps[2] == BoxRowFit(isUndoIcon: true, isCommitShort: true))
        #expect(steps.allSatisfy { !$0.isStacked })
    }

    /// With Commit on a line of its own, the tools have all of theirs.
    @Test func commitTakesALineOfItsOwnLast() {
        func fit(_ room: CGFloat) -> BoxRowFit {
            BoxRowFit.widest(in: room, tools: { [$0.isCountShort ? 60 : 120, $0.isGenerateIcon ? 40 : 90] }, commit: { $0.isCommitShort ? 90 : 140 })
        }
        #expect(!fit(60 + 40 + 90 + 9).isStacked)
        #expect(fit(60 + 40 + 90 + 8) == BoxRowFit(isUndoIcon: true, isCommitShort: false, isCountPlain: true, isKindShort: true, isGenerateIcon: true, isStacked: true))
        #expect(fit(130) == BoxRowFit(isUndoIcon: true, isCommitShort: true, isCountPlain: true, isKindShort: true, isGenerateIcon: true, isCountShort: true, isStacked: true))
    }

    /// In any width from the narrowest panel up, what the row chooses fits.
    @Test func whatItChoosesFits() {
        let count = ChangeCount(files: 12, added: 1204, removed: 356)
        func tools(_ fit: BoxRowFit) -> [CGFloat] {
            [
                ChangeCountMenu.width(count, fit: fit), CommitKindMenu.width(.new, fit: fit),
                GenerateButton<EmptyView>.width(agent: .claude, rewrites: false, isCompact: fit.isGenerateIcon), CommitSigningButton.width(nil),
            ]
        }
        func commit(_ fit: BoxRowFit) -> CGFloat {
            CommitButton.width(title: fit.isCommitShort ? "Commit All" : "Stage All and Commit", hasMenu: true)
        }
        var last: Int?
        for room in stride(from: CGFloat(700), through: 220, by: -1) {
            let fit = BoxRowFit.widest(in: room, tools: tools, commit: commit)
            let leading = tools(fit).reduce(0, +) + 3 * BoxRow.spacing
            if fit.isStacked {
                #expect(max(leading, commit(fit)) <= room)
            } else {
                #expect(leading + commit(fit) < room)
            }
            // It only ever gives up more as the room shrinks.
            if let step = BoxRowFit.widestFirst.firstIndex(of: fit) {
                if let last { #expect(step >= last) }
                last = step
            }
        }
        // With history as wide as it gets by itself, 500 points, every button
        // but Commit says all it can, or nearly.
        let usual = BoxRowFit.widest(in: 500 - 24 - 13, tools: { fit in
            [ChangeCountMenu.width(ChangeCount(files: 3, added: 31, removed: 6), fit: fit)] + tools(fit).dropFirst()
        }, commit: { CommitButton.width(title: $0.isCommitShort ? "Commit" : "Commit 2 Files", hasMenu: true) })
        #expect(!usual.isKindShort && !usual.isGenerateIcon && !usual.isCountShort)
    }

    // MARK: Widths

    /// The row chooses by measuring words rather than views, so the two have
    /// to agree.
    @Test func eachButtonIsAsWideAsTheRowThinks() async throws {
        let composer = try await composer()
        func check(_ measured: CGFloat, _ expected: CGFloat, _ name: String) {
            #expect(abs(measured - expected) <= 3, "\(name) is \(measured) wide, and the row thinks \(expected)")
        }
        for count in [ChangeCount(files: 1, added: 0, removed: 0), ChangeCount(files: 3, added: 31, removed: 6), ChangeCount(files: 1204, added: 15320, removed: 8809)] {
            for fit in [BoxRowFit(), BoxRowFit(isCountPlain: true), BoxRowFit(isCountPlain: true, isCountShort: true)] {
                check(width(ChangeCountMenu(count: count, composer: composer, fit: fit)), ChangeCountMenu.width(count, fit: fit), "\(count)")
            }
        }
        for kind in [CommitComposer.Kind.new, .first, .amend("80027bbe")] {
            for fit in [BoxRowFit(), BoxRowFit(isKindShort: true), BoxRowFit(isKindShort: true, isKindIcon: true)] {
                check(width(CommitKindMenu(kind: kind, composer: composer, fit: fit)), CommitKindMenu.width(kind, fit: fit), "\(kind)")
            }
        }
        for rewrites in [false, true] {
            for isCompact in [false, true] {
                let button = GenerateButton(agent: .claude, rewrites: rewrites, isCompact: isCompact, readiness: .ready, isChoosing: .constant(false), generate: {}, choices: { EmptyView() })
                check(width(button), GenerateButton<EmptyView>.width(agent: .claude, rewrites: rewrites, isCompact: isCompact), "Generate")
            }
        }
        for isShort in [false, true] {
            let action = composer.action
            check(width(CommitButton(composer: composer, isShort: isShort)), CommitButton.width(title: isShort ? action.shortTitle : action.title, hasMenu: composer.hasMoreWaysToCommit), "Commit")
        }
    }
}
