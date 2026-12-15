import AppKit
import GitCore
import IconUI
import SwiftUI
import Testing
@testable import RogaUI

/// The commit panel's Signature line puts the key at the end of its words'
/// line when there's room, and on a line of its own otherwise (decision 179).
@MainActor struct SignatureLineLayoutTests {
    static let key = "40F0F34AE5E6644B"
    static let sshKey = "SHA256:nThbg6kXUpJWGl7E1IGOCspRomTxdCARLviKw6E5SY8"

    /// How tall the line is at a width.
    func height(_ words: SignatureWords, key: String?, width: CGFloat) -> CGFloat {
        let host = NSHostingView(rootView: SignatureLineContent(words: words, key: key).frame(width: width))
        return host.fittingSize.height
    }

    /// The width from which the key goes beside the words.
    var threshold: CGFloat { SignatureLineRoom.words + 8 + SignatureLineRoom.key }

    static let signed = SignatureWords(format: .openPGP, check: nil)
    static let good = SignatureWords(format: .openPGP, check: SignatureCheck(result: .good))
    static let missing = SignatureWords(format: .openPGP, check: SignatureCheck(result: .missingKey))

    @Test func theKeyEndsTheWordsLineWhenThereIsRoom() {
        let wide = height(Self.good, key: Self.key, width: 560)
        let narrow = height(Self.good, key: Self.key, width: 230)
        #expect(wide < narrow)
        // One line is as tall as the words' line alone, and two lines are
        // more than that.
        #expect(wide < 20)
        #expect(narrow > 25)
    }

    /// The check's answer changes the words, and the key arrives after the
    /// commit shows, and neither moves anything, whatever the width.
    @Test func neitherTheWordsNorTheKeyChangeTheHeight() {
        for width in [threshold - 1, threshold, threshold + 1, 230, 560] {
            let heights = [Self.signed, Self.good, Self.missing].flatMap { words in
                [nil, Self.key, Self.sshKey].map { height(words, key: $0, width: width) }
            }
            #expect(Set(heights).count == 1, "at \(width): \(heights)")
        }
    }

    /// The longest words fit beside the key, so none of them is cut short there.
    @Test func theRoomForWordsHoldsTheLongestOfThem() {
        let font = NSFont.systemFont(ofSize: 12)
        let longest = SignatureWords.fixedTitles.map { ($0 as NSString).size(withAttributes: [.font: font]).width }.max() ?? 0
        #expect(SignatureLineRoom.words >= longest)
        #expect(SignatureWords.fixedTitles.contains("Signed with a key not on this Mac"))
    }
}
