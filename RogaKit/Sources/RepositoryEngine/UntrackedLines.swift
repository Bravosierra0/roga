import Darwin
import GitCore

/// Counts the lines of files git doesn't track yet, so that what's uncommitted
/// adds up to the same before and after they're staged (decision 181).
///
/// git counts them only against the index, or one file to a process with
/// `--no-index`, so Roga reads them itself. It counts as `git diff --numstat`
/// does: a last line with no newline is a line, a link is one line, and a file
/// with a zero byte near its start is binary and has none.
enum UntrackedLines {
    /// How much Roga reads each time it lists a worktree's files, which it does
    /// again whenever one of them changes. A folder of build products that
    /// isn't ignored can have any number of files of any size.
    struct Limits {
        /// The largest file whose lines count.
        var file = 8 << 20
        /// The most it reads in all.
        var bytes = 64 << 20
        /// The most files it opens.
        var files = 5_000
    }

    /// How far into a file git looks for a zero byte.
    private static let binaryCheck = 8_000
    private static let chunk = 256 << 10

    /// The same files with their lines counted. One past a limit keeps its
    /// counts of zero, and so does one Roga can't read, or a folder with a
    /// repository of its own.
    static func counted(_ files: [DiffFile], in directory: String, limits: Limits = Limits()) -> [DiffFile] {
        guard !files.isEmpty else { return files }
        var files = files
        var left = limits.bytes
        withUnsafeTemporaryAllocation(byteCount: chunk, alignment: 16) { buffer in
            for index in files.indices.prefix(limits.files) {
                guard !Task.isCancelled else { return }
                switch count(directory + "/" + files[index].path, atMost: min(limits.file, left), reading: &left, into: buffer) {
                case .lines(let added): files[index].lines = DiffFile.LineCounts(added: added, removed: 0)
                case .binary: files[index].lines = nil
                case nil: break
                }
            }
        }
        return files
    }

    private enum Count {
        case lines(Int)
        case binary
    }

    private static func count(_ path: String, atMost limit: Int, reading left: inout Int, into buffer: UnsafeMutableRawBufferPointer) -> Count? {
        var info = stat()
        guard lstat(path, &info) == 0 else { return nil }
        if info.st_mode & S_IFMT == S_IFLNK { return .lines(1) }
        // Opening a pipe would wait for someone to write to it, and reading a
        // file iCloud has taken off the disk would download it.
        guard info.st_mode & S_IFMT == S_IFREG, info.st_flags & UInt32(SF_DATALESS) == 0, info.st_size <= limit else { return nil }
        let file = open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        guard file >= 0 else { return nil }
        defer { close(file) }

        var lines = 0
        var total = 0
        var last = UInt8(ascii: "\n")
        while true {
            let size = read(file, buffer.baseAddress, buffer.count)
            guard size >= 0 else { return nil }
            if size == 0 { break }
            left -= size
            let bytes = UnsafeRawBufferPointer(rebasing: buffer[..<size])
            if total < binaryCheck, memchr(bytes.baseAddress!, 0, min(size, binaryCheck - total)) != nil { return .binary }
            total += size
            // It can grow while Roga reads it, as a log does.
            guard total <= limit else { return nil }
            lines += newlines(in: bytes)
            last = bytes[size - 1]
        }
        return .lines(last == UInt8(ascii: "\n") ? lines : lines + 1)
    }

    private static func newlines(in bytes: UnsafeRawBufferPointer) -> Int {
        var count = 0
        var start = bytes.baseAddress!
        let end = start + bytes.count
        while start < end, let found = memchr(start, Int32(UInt8(ascii: "\n")), end - start) {
            count += 1
            start = UnsafeRawPointer(found) + 1
        }
        return count
    }
}
