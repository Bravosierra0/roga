import Darwin
import Foundation
import GitCore
import GitRunner
import TestSupport
import Testing
@testable import RepositoryEngine

/// Counting the lines of files git doesn't track yet (decision 181).
@Suite(.timeLimit(.minutes(1)))
struct UntrackedLinesTests {
    private func files(_ paths: [String]) -> [DiffFile] {
        paths.map { DiffFile(status: .untracked, path: $0, oldMode: 0, newMode: 0, lines: DiffFile.LineCounts(added: 0, removed: 0)) }
    }

    /// Roga's count is the one git gives once the files are staged, so the
    /// numbers don't change as they are.
    @Test func countsWhatGitCountsOnceTheyreStaged() async throws {
        let folder = try makeTemporaryFolder()
        let git = try await TestGit.make()
        _ = try await git.run(GitCommand("init", "--quiet", in: folder))
        let long = Data(repeating: UInt8(ascii: "x"), count: 300_000) + Data("\n".utf8)
        let contents: [String: Data] = [
            "lines.txt": Data("a\nb\n".utf8),
            "no-newline.txt": Data("a\nb".utf8),
            "one-newline.txt": Data("\n".utf8),
            "empty.txt": Data(),
            "windows.txt": Data("a\r\nb\r\n".utf8),
            // Longer than one read, with lines that end in the next one.
            "long.txt": long + long + Data("end".utf8),
            "picture.png": Data([0x89, 0x50, 0x00, 0x0A, 0x0A]),
            // git looks for a zero byte only near the start.
            "late-zero.txt": Data(repeating: UInt8(ascii: "\n"), count: 9_000) + Data([0, 0x0A]),
            "name with spaces é.txt": Data("a\n".utf8),
        ]
        for (path, data) in contents { try data.write(to: URL(filePath: folder + "/" + path)) }
        try FileManager.default.createSymbolicLink(atPath: folder + "/link", withDestinationPath: "long.txt")
        let session = try await RepositorySession.open(containing: folder, git: git)
        let untracked = try await session.changes(in: folder).untracked
        #expect(Set(untracked.map(\.path)) == Set(contents.keys).union(["link"]))

        _ = try await git.run(GitCommand("add", "--all", in: folder))
        let staged = try await session.changes(in: folder).staged
        func lines(_ files: [DiffFile]) -> [String: DiffFile.LineCounts?] {
            Dictionary(uniqueKeysWithValues: files.map { ($0.path, $0.lines) })
        }
        #expect(lines(untracked) == lines(staged))
        #expect(untracked.first { $0.path == "picture.png" }?.lines == nil)
        #expect(untracked.first { $0.path == "no-newline.txt" }?.lines?.added == 2)
    }

    /// A file past a limit has no count, and the ones after it still do while
    /// there's room.
    @Test func stopsAtItsLimits() throws {
        let folder = try makeTemporaryFolder()
        try Data("a\nb\nc\nd\n".utf8).write(to: URL(filePath: folder + "/big"))
        for name in ["one", "two", "three"] { try Data("a\nb\n".utf8).write(to: URL(filePath: folder + "/" + name)) }
        let files = files(["big", "one", "two", "three"])
        func added(_ limits: UntrackedLines.Limits) -> [Int?] {
            UntrackedLines.counted(files, in: folder, limits: limits).map { $0.lines?.added }
        }
        #expect(added(.init()) == [4, 2, 2, 2])
        #expect(added(.init(file: 4)) == [0, 2, 2, 2])
        #expect(added(.init(bytes: 12)) == [4, 2, 0, 0])
        #expect(added(.init(files: 2)) == [4, 2, 0, 0])
    }

    /// Something that isn't a file keeps its counts of zero, and a pipe with
    /// nobody writing to it isn't waited for.
    @Test func leavesAloneWhatIsntAFile() throws {
        let folder = try makeTemporaryFolder()
        #expect(mkfifo(folder + "/pipe", 0o600) == 0)
        try FileManager.default.createDirectory(atPath: folder + "/nested", withIntermediateDirectories: true)
        let counted = UntrackedLines.counted(files(["pipe", "nested/", "gone"]), in: folder)
        #expect(counted.map(\.lines) == Array(repeating: DiffFile.LineCounts(added: 0, removed: 0), count: 3))
    }
}
