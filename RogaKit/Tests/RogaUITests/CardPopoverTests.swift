import AppKit
import SwiftUI
import Testing
@testable import RogaUI

@MainActor
struct CardPopoverTests {
    private static let room = CardPopoverMetrics.shadowRoom

    /// A window that never shows, with a card of this size in it.
    private static func stage(width: CGFloat = 300, height: CGFloat = 400) -> CardStage {
        let stage = CardStage(card: NSView())
        stage.setFrameSize(CGSize(width: width, height: height))
        return stage
    }

    private static func slide(_ stage: CardStage) -> CABasicAnimation? {
        stage.subviews.first?.layer?.animation(forKey: "slide") as? CABasicAnimation
    }

    /// A list that's as tall as its rows, which it knows only once they've been
    /// laid out, as the refs card's is.
    private struct GrowingList: View {
        @State private var height: CGFloat = 200

        var body: some View {
            ScrollView {
                Color.clear
                    .frame(height: 500)
                    .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { height = $0 }
            }
            .frame(width: 300, height: height)
        }
    }

    /// Otherwise the card opens at one height and jumps to another.
    @Test func aCardIsMeasuredOnceItsListKnowsHowTallItIs() {
        let window = NSWindow(contentRect: .zero, styleMask: .borderless, backing: .buffered, defer: true)
        let host = NSHostingView(rootView: GrowingList())
        window.contentView = CardStage(card: host)
        #expect(host.fittingSize.height == 200)
        #expect(CardStage.settledSize(of: host) == CGSize(width: 300, height: 500))
    }

    @Test func theCardFillsItsWindowWhateverSizeItWasMeasuredAt() throws {
        let stage = CardStage(card: NSView())
        let card = try #require(stage.subviews.first)
        card.setFrameSize(CGSize(width: 300, height: 200))
        stage.setFrameSize(CGSize(width: 300, height: 400))
        #expect(card.frame == CGRect(x: 0, y: 0, width: 300, height: 400))
    }

    /// A card over the branch's name comes up out of it, and one under it comes
    /// down, each with what isn't out yet cut off at the edge it comes from.
    @Test(arguments: [(NSRectEdge.minY, CGFloat(-1)), (.maxY, 1)])
    func aDrawerSlidesOutAtItsFullHeight(side: NSRectEdge, sign: CGFloat) throws {
        let stage = Self.stage()
        stage.bringIn(.drawer, from: side, reducesMotion: false)
        let slide = try #require(Self.slide(stage))
        #expect(slide.keyPath == "transform.translation.y")
        #expect(slide.fromValue as? CGFloat == sign * (400 - Self.room.top - Self.room.bottom))
        #expect(slide.toValue as? Int == 0)
        #expect(stage.layer?.mask != nil)
        #expect(stage.subviews.first?.layer?.animation(forKey: "fade") == nil)
    }

    @Test func aDrawerShowsOnlyPastTheEdgeItComesFrom() {
        let window = CGRect(x: 0, y: 0, width: 300, height: 400)
        #expect(CardStage.opening(in: window, from: .minY) == CGRect(x: 0, y: Self.room.bottom, width: 300, height: 400 - Self.room.bottom))
        #expect(CardStage.opening(in: window, from: .maxY) == CGRect(x: 0, y: 0, width: 300, height: 400 - Self.room.top))
    }

    /// As when the branches have been read while it's still on its way.
    @Test func aDrawerThatGrowsOnItsWaySlidesOutTheRest() throws {
        let stage = Self.stage()
        stage.bringIn(.drawer, from: .minY, reducesMotion: false)
        stage.setFrameSize(CGSize(width: 300, height: 650))
        // With no screen to say how much of it is still to come, all of it is
        // out but what it grew by.
        #expect(try #require(Self.slide(stage)).fromValue as? CGFloat == -250)
    }

    @Test func anyOtherCardFadesInOverAFewPoints() throws {
        let stage = Self.stage()
        stage.bringIn(.fade, from: .maxY, reducesMotion: false)
        #expect(try #require(Self.slide(stage)).fromValue as? CGFloat == CardPopoverMetrics.travel)
        #expect(stage.subviews.first?.layer?.animation(forKey: "fade") != nil)
        #expect(stage.layer?.mask == nil)
    }

    @Test(arguments: [CardMotion.fade, .drawer]) func withLessMotionACardOnlyFadesIn(motion: CardMotion) {
        let stage = Self.stage()
        stage.bringIn(motion, from: .minY, reducesMotion: true)
        #expect(Self.slide(stage) == nil)
        #expect(stage.subviews.first?.layer?.animation(forKey: "fade") != nil)
        #expect(stage.layer?.mask == nil)
    }

    @Test func aCardThatChangesSizeKeepsItsEdgeTowardTheView() {
        let frame = CGRect(x: 10, y: 100, width: 300, height: 400), size = CGSize(width: 300, height: 600)
        #expect(CardPopoverController<EmptyView>.frame(frame, resizedTo: size, keepsBottom: true).minY == 100)
        #expect(CardPopoverController<EmptyView>.frame(frame, resizedTo: size, keepsBottom: false).maxY == 500)
    }
}
