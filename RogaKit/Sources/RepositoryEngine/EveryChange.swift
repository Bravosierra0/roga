import Foundation
import GitCore
import GitRunner

extension StagedChanges {
    /// Reads everything that's uncommitted, as Commit All would commit it, and
    /// cuts its patch down to `budget` bytes, as for what's staged (decision
    /// 186).
    ///
    /// git shows a file it doesn't track only once the index knows of it, so
    /// this tells a copy of the index in a temporary folder about those files.
    /// The worktree's own index isn't written, and no file is copied into the
    /// repository.
    ///
    /// - Parameter leftOut: The submodules that staging everything leaves out
    ///   (decision 75).
    @concurrent
    static func loadEverything(
        in directory: String,
        leavingOut leftOut: [String] = [],
        budget: Int,
        format: ObjectFormat,
        git: Git,
        limit: Int = readLimit
    ) async throws -> StagedChanges {
        let base = try await base(in: directory, amending: false, format: format, git: git)
        let manager = FileManager.default
        let folder = manager.temporaryDirectory.appending(path: "roga-index-\(UUID().uuidString)")
        try manager.createDirectory(at: folder, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        defer { try? manager.removeItem(at: folder) }
        let index = folder.appending(path: "index").path(percentEncoded: false)
        // The copy keeps what git knows of each file's date and size, so that
        // it reads only the ones that changed. There's no index before the
        // first file is staged.
        let own = try await git.text(GitCommand("rev-parse", "--path-format=absolute", "--git-path", "index", in: directory))
        if manager.fileExists(atPath: own) { try manager.copyItem(atPath: own, toPath: index) }
        let environment = ["GIT_INDEX_FILE": index]

        try await addUntracked(in: directory, environment: environment, git: git)
        // `diff-index` takes a file whose date changed for one whose words did,
        // until the index has the new date. It exits with 1 when some did change.
        var refresh = GitCommand("update-index", "-q", "--refresh", in: directory)
        refresh.environment = environment
        refresh.successStatuses = [0, 1]
        _ = try await git.run(refresh)
        return try await load(
            ["diff-index", "--ignore-submodules=dirty"],
            [base.hex],
            paths: leftOut.isEmpty ? [] : [":(top)"] + leftOut.map { ":(top,exclude,literal)" + $0 },
            environment: environment,
            in: directory,
            budget: budget,
            git: git,
            limit: limit
        )
    }

    /// Tells an index about the files git doesn't track, without reading them.
    /// One that goes between listing it and adding it, as an agent's temporary
    /// files do, makes git refuse them all, so it lists them again then.
    private static func addUntracked(in directory: String, environment: [String: String], git: Git) async throws {
        var list = GitCommand("ls-files", "--others", "--exclude-standard", "-z", in: directory)
        list.environment = environment
        var add = GitCommand("add", "--intent-to-add", "--pathspec-from-file=-", "--pathspec-file-nul", in: directory)
        add.environment = environment.merging(["GIT_LITERAL_PATHSPECS": "1"]) { $1 }
        for triesLeft in (0..<3).reversed() {
            // A folder with a repository of its own ends in a slash, and has no
            // lines to show.
            let paths = try await git.run(list).output.split(separator: 0).filter { $0.last != UInt8(ascii: "/") }
            guard !paths.isEmpty else { return }
            do {
                _ = try await git.run(add, input: Array(paths.joined(separator: [0])))
                return
            } catch where triesLeft > 0 && error is GitError {
                continue
            }
        }
    }
}
