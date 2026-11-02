import XCTest

/// Runs only on an iOS Simulator/device. Host-side Python tests cannot prove that
/// the embedded interpreter, extension frameworks and WKWebView work together.
final class IosSmokeUITests: XCTestCase {
    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    func testOfflineDashboardCoursesAndPracticeOpen() throws {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.webViews.firstMatch.waitForExistence(timeout: 45), "The bundled learning studio did not open.")
        XCTAssertTrue(app.staticTexts["A little further, every day."].waitForExistence(timeout: 30),
                      "The dashboard did not finish loading through the embedded Python bridge.")
        try tapVisibleLink("Courses", in: app)
        XCTAssertTrue(app.staticTexts["Make room for your next skill."].waitForExistence(timeout: 20),
                      "The bundled course catalogue was unavailable.")
        try tapVisibleLink("Practice", in: app)
        XCTAssertTrue(app.staticTexts["Coding laboratory"].waitForExistence(timeout: 20),
                      "The local practice catalogue was unavailable.")
        app.terminate()
        app.launch()
        XCTAssertTrue(app.staticTexts["A little further, every day."].waitForExistence(timeout: 30),
                      "The Academy could not reopen its local database.")
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "MBANI Academy iOS dashboard"
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }

    private func tapVisibleLink(_ label: String, in app: XCUIApplication) throws {
        let links = app.links.matching(identifier: label)
        XCTAssertTrue(links.firstMatch.waitForExistence(timeout: 15), "Missing navigation: \(label)")
        guard let link = links.allElementsBoundByIndex.first(where: { $0.isHittable }) else {
            XCTFail("No visible navigation link: \(label)")
            return
        }
        link.tap()
    }
}
