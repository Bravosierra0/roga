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

    // MARK: Where it goes

    /// A screen with a Dock 80 points tall and a menu bar, and a window that
    /// reaches down behind the Dock.
    private static let screen = CGRect(x: 0, y: 80, width: 1600, height: 900)
    private static let window = CGRect(x: 100, y: 20, width: 1200, height: 800)
    private static let margin = CardPopoverMetrics.screenMargin
    private static let gap = CardPopoverMetrics.gap

    private static func place(_ width: CGFloat, _ height: CGFloat, _ placement: CardPlacement, from box: CGRect, in window: CGRect = window) -> CardPlace {
        CardPlace(of: CGSize(width: width, height: height), placement, from: box, linedUpTo: window.maxX, in: window, on: screen)
    }

    @Test func aCardGoesOnTheSideAskedForWithRoomThere() {
        let box = CGRect(x: 500, y: 600, width: 100, height: 30)
        #expect(Self.place(300, 400, .below, from: box) == CardPlace(of: CGSize(width: 300, height: 400), .below, from: box, linedUpTo: 1300, in: Self.window, on: Self.screen))
        #expect(Self.place(300, 400, .below, from: box).frame == CGRect(x: 500, y: 600 - Self.gap - 400, width: 300, height: 400))
        #expect(Self.place(300, 100, .above, from: box).frame == CGRect(x: 500, y: 630 + Self.gap, width: 300, height: 100))
        // At the window's right, its trailing edge lines up with the view's.
        let atEnd = CGRect(x: 1250, y: 600, width: 45, height: 30)
        #expect(Self.place(300, 400, .below, from: atEnd).frame.maxX == 1295)
    }

    /// New SSH Key… in the identity card: with no room under the Key field or
    /// over it, its card goes beside the field.
    @Test func aCardWithNoRoomUnderTheViewOrOverItGoesBesideIt() {
        let box = CGRect(x: 600, y: 420, width: 300, height: 24)
        let place = Self.place(320, 390, .below, from: box)
        #expect(place.side == .trailing)
        #expect(place.frame.minX == box.maxX + Self.gap)
        // And with no room after it, before it.
        let late = CGRect(x: 950, y: 420, width: 300, height: 24)
        #expect(Self.place(320, 390, .below, from: late).side == .leading)
        #expect(Self.place(320, 390, .below, from: late).frame.maxX == late.minX - Self.gap)
    }

    /// What the New SSH key card did: it opened small and then grew, down past
    /// the window's bottom and behind the Dock.
    @Test func aCardThatGrowsStaysInTheWindowAndOverTheDock() {
        let box = CGRect(x: 600, y: 420, width: 300, height: 24)
        let small = Self.place(320, 150, .below, from: box)
        #expect(small.side == .below && small.raised == 0)
        let tall = small.resized(to: CGSize(width: 320, height: 390), from: box, in: Self.window, on: Self.screen)
        #expect(tall.frame.minY == Self.screen.minY + Self.margin)
        #expect(tall.frame.height == 390)
        // Smaller again, it goes back under the view.
        #expect(tall.resized(to: CGSize(width: 320, height: 150), from: box, in: Self.window, on: Self.screen) == small)
    }

    @Test func aCardKeepsItsEdgeTowardTheViewAsItGrows() {
        let box = CGRect(x: 600, y: 500, width: 100, height: 24), taller = CGSize(width: 300, height: 260)
        let below = Self.place(300, 200, .below, from: box)
        #expect(below.resized(to: taller, from: box, in: Self.window, on: Self.screen).frame.maxY == below.frame.maxY)
        let above = Self.place(300, 200, .above, from: box)
        #expect(above.resized(to: taller, from: box, in: Self.window, on: Self.screen).frame.minY == above.frame.minY)
    }

    /// A card too tall for the window goes past its edges, but not the
    /// screen's, and one too tall for the screen keeps its title in sight.
    @Test func aCardTooBigForTheWindowStaysOnTheScreen() {
        let small = CGRect(x: 400, y: 400, width: 500, height: 300)
        let box = CGRect(x: 450, y: 600, width: 100, height: 24)
        let card = Self.place(300, 450, .below, from: box, in: small)
        #expect(card.frame.minY < small.minY)
        #expect(card.frame.minY >= Self.screen.minY + Self.margin)
        #expect(Self.place(300, 1200, .below, from: box, in: small).frame.maxY == Self.screen.maxY - Self.margin)
    }

    /// Whatever the side and wherever the view, all of it shows.
    @Test(arguments: [CardPlacement.below, .above, .trailing, .leading])
    func aCardIsAlwaysInsideTheWindowWhenItFits(placement: CardPlacement) {
        let seen = Self.window.intersection(Self.screen)
        for x in stride(from: 110.0, through: 1250, by: 95) {
            for y in stride(from: 90.0, through: 780, by: 69) {
                let box = CGRect(x: x, y: y, width: 40, height: 24)
                for height in [100.0, 390, 680] {
                    let place = Self.place(320, height, placement, from: box)
                    #expect(seen.contains(place.frame), "\(placement) from \(box), \(height) tall")
                    let grown = place.resized(to: CGSize(width: 320, height: 700), from: box, in: Self.window, on: Self.screen)
                    #expect(seen.contains(grown.frame), "\(placement) from \(box), grown from \(height)")
                }
            }
        }
    }
}
