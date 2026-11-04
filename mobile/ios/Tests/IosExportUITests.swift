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
        XCTAssertTrue(app.tables["academy.native.home"].waitForExistence(timeout: 45),
                      "The native Academy dashboard did not load.")
        XCTAssertEqual(app.webViews.count, 0)
        app.tabBars.buttons["Workspace"].tap()
        let workspace = app.tables["academy.native.workspace"]
        XCTAssertTrue(workspace.waitForExistence(timeout: 15))
        let certificates = app.cells["academy.native.workspace.certificates"]
        XCTAssertTrue(certificates.waitForExistence(timeout: 15))
        for _ in 0..<10 {
            if certificates.isHittable { break }
            workspace.swipeUp()
        }
        XCTAssertTrue(certificates.isHittable)
        certificates.tap()
        let catalogue = app.tables["academy.native.certificates"]
        XCTAssertTrue(catalogue.waitForExistence(timeout: 20))
        XCTAssertEqual(app.webViews.count, 0, "The certificate catalogue must use native navigation.")
        let creator = app.cells["academy.native.certificates.creator"]
        XCTAssertTrue(creator.waitForExistence(timeout: 15))
        for _ in 0..<10 {
            if creator.isHittable { break }
            catalogue.swipeUp()
        }
        XCTAssertTrue(creator.isHittable)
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

}
