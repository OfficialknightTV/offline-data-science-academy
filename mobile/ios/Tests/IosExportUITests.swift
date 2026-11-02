import XCTest

/// Exercise the learner's certificate navigation and the native PDF share sheet.
/// The workflow reads the resulting app-container file after this test finishes.
final class IosExportUITests: XCTestCase {
    private var application: XCUIApplication?

    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    override func tearDownWithError() throws {
        if let app = application, (testRun?.failureCount ?? 0) > 0 {
            let description = app.debugDescription
            print("MBANI PDF export failure accessibility tree:\n\(description)")
            let tree = XCTAttachment(string: description)
            tree.name = "MBANI PDF export failure accessibility tree"
            tree.lifetime = .keepAlways
            add(tree)
            if app.state == .runningForeground {
                let screenshot = XCTAttachment(screenshot: app.screenshot())
                screenshot.name = "MBANI PDF export failure screen"
                screenshot.lifetime = .keepAlways
                add(screenshot)
            }
        }
        application = nil
    }

    func testCreatorCertificateExportsThroughNativeShareSheet() throws {
        let app = XCUIApplication()
        application = app
        app.launch()
        XCTAssertTrue(app.staticTexts["A little further, every day."].waitForExistence(timeout: 45),
                      "The Academy dashboard did not load.")

        if let certificates = visibleLink("Certificates", in: app) {
            certificates.tap()
        } else {
            // WebKit may expose aria-haspopup controls as pop-up controls, and
            // report either their aria-label or visible text. Search all roles
            // by label/identifier, then tap only a visible, hittable control.
            let moreLabels = ["More Academy pages", "More"]
            let moreQuery = app.descendants(matching: .any).matching(NSPredicate(
                format: "label IN %@ OR identifier IN %@", moreLabels, moreLabels))
            let menuReady = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                moreQuery.allElementsBoundByIndex.contains(where: { $0.isHittable })
            }, object: app)
            _ = XCTWaiter.wait(for: [menuReady], timeout: 10)
            let more = moreQuery.allElementsBoundByIndex.first(where: { $0.isHittable })
            guard let more = more else {
                XCTFail("The Academy navigation menu was unavailable.")
                return
            }
            more.tap()
            let certificates = app.links.matching(identifier: "Certificates")
            XCTAssertTrue(certificates.firstMatch.waitForExistence(timeout: 10))
            guard let link = visibleLink("Certificates", in: app) else {
                XCTFail("Certificates was unavailable in the workspace menu.")
                return
            }
            link.tap()
        }

        XCTAssertTrue(app.staticTexts["Your certificates"].waitForExistence(timeout: 20))
        let creator = app.links["Open creator certificate"]
        XCTAssertTrue(creator.waitForExistence(timeout: 15))
        let page = app.webViews.firstMatch
        for _ in 0..<40 {
            if creator.isHittable { break }
            page.swipeUp(velocity: .fast)
        }
        XCTAssertTrue(creator.isHittable, "The creator certificate link could not be reached.")
        creator.tap()

        let export = app.buttons["academy.exportPDF"]
        XCTAssertTrue(export.waitForExistence(timeout: 20), "The native document toolbar did not open.")
        let ready = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            export.exists && export.isEnabled
        }, object: export)
        XCTAssertEqual(XCTWaiter.wait(for: [ready], timeout: 20), .completed,
                       "The certificate did not finish loading for PDF export.")
        export.tap()

        let shareSheet = app.otherElements["academy.exportShareSheet"]
        let systemShareSheet = app.otherElements["ActivityListView"]
        let rendered = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            let sheetExists = shareSheet.exists || systemShareSheet.exists
            let actions = app.descendants(matching: .any).matching(NSPredicate(
                format: "label == %@ OR label == %@ OR label == %@", "Copy", "Save to Files", "AirDrop"))
            return sheetExists && actions.allElementsBoundByIndex.contains(where: { $0.isHittable })
        }, object: nil)
        XCTAssertEqual(XCTWaiter.wait(for: [rendered], timeout: 25), .completed,
                       "The PDF export did not present the native share sheet.")

        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "MBANI creator certificate native PDF share sheet"
        screenshot.lifetime = .keepAlways
        add(screenshot)
        // Keep the sheet open while capturing evidence. Terminating the app here
        // preserves the real exported temporary file for simctl/PDFKit inspection;
        // dismissing the sheet would correctly trigger the app's file cleanup.
        app.terminate()
    }

    private func visibleLink(_ label: String, in app: XCUIApplication) -> XCUIElement? {
        app.links.matching(identifier: label).allElementsBoundByIndex.first(where: { $0.isHittable })
    }
}
