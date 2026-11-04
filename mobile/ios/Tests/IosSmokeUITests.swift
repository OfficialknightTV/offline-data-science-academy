import XCTest

/// Runs against actual UIKit controls. A restyled web page cannot satisfy the
/// core navigation checks because the primary screens must not host WKWebView.
final class IosSmokeUITests: XCTestCase {
    private var application: XCUIApplication?

    override func setUpWithError() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
    }

    override func tearDownWithError() throws {
        if let app = application, (testRun?.failureCount ?? 0) > 0 {
            capture("Native interface failure", app)
            let tree = XCTAttachment(string: app.debugDescription)
            tree.name = "Native interface failure accessibility tree"
            tree.lifetime = .keepAlways
            add(tree)
        }
        XCUIDevice.shared.orientation = .portrait
        application = nil
    }

    func testNativeOfflineHomeCourseLessonAndReopen() throws {
        let app = launchNative()
        assertNativeTable("academy.native.home", app)
        let wordmark = app.images["academy.native.wordmark"]
        XCTAssertTrue(wordmark.waitForExistence(timeout: 10), "The approved MBANI image wordmark is missing.")
        XCTAssertEqual(wordmark.frame.height, wordmark.frame.width * 132.0 / 784.0, accuracy: 0.75,
                       "The wordmark must retain the approved artwork proportions.")
        capture("01 Native Home", app)
        app.tabBars.buttons["Courses"].tap()
        assertNativeTable("academy.native.courses", app)
        capture("02 Native Courses", app)
        let course = app.cells["academy.native.course.data-science"]
        XCTAssertTrue(course.waitForExistence(timeout: 15))
        course.tap()
        assertNativeTable("academy.native.course.detail", app)
        capture("03 Native Course Roadmap", app)
        let lesson = app.cells["academy.native.lesson.fnd-files-and-directories"]
        XCTAssertTrue(lesson.waitForExistence(timeout: 15))
        scrollUntilHittable(lesson, in: app.tables["academy.native.course.detail"])
        XCTAssertTrue(lesson.isHittable)
        lesson.tap()
        let reader = app.scrollViews["academy.native.lesson"]
        XCTAssertTrue(reader.waitForExistence(timeout: 20), "The native lesson reader did not open.")
        XCTAssertEqual(app.webViews.count, 0, "The core lesson reader is still a web page.")
        assertWithinScreen(reader, app)
        capture("04 Native Lesson", app)
        let next = app.buttons["academy.native.lesson.next"]
        XCTAssertTrue(next.isHittable)
        next.tap()
        let position = app.staticTexts["academy.native.lesson.sectionPosition"]
        XCTAssertTrue(position.waitForExistence(timeout: 10))
        let savedPosition = position.label
        capture("05 Native Lesson Section", app)
        app.terminate()
        app.launch()
        assertNativeTable("academy.native.home", app)
        let resume = app.cells["academy.native.continue"]
        XCTAssertTrue(resume.waitForExistence(timeout: 10))
        resume.tap()
        XCTAssertTrue(reader.waitForExistence(timeout: 20))
        XCTAssertEqual(position.label, savedPosition, "The native reading position did not survive restart.")
        XCTAssertEqual(app.webViews.count, 0)
        capture("06 Native Offline Reading Reopen", app)
        let videos = app.buttons["academy.native.lesson.videos"]
        XCTAssertTrue(videos.isHittable)
        videos.tap()
        let videoSheet = app.scrollViews["academy.native.lesson.videoSupport"]
        XCTAssertTrue(videoSheet.waitForExistence(timeout: 10))
        XCTAssertTrue(app.buttons["academy.native.video.open"].firstMatch.exists)
        XCTAssertTrue(app.staticTexts["academy.native.video.status"].firstMatch.exists)
        XCTAssertFalse(app.buttons["Loading player…"].exists)
        XCTAssertEqual(app.webViews.count, 0, "Video support still creates the failing embedded player.")
        capture("07 Native Video Support", app)
    }

    func testNativePracticeFitsPhoneAndLandscape() throws {
        let app = launchNative()
        app.tabBars.buttons["Practice"].tap()
        assertNativeTable("academy.native.practice", app)
        capture("08 Native Practice", app)
        let exercise = app.cells["academy.native.exercise.sql-stationery-products"]
        XCTAssertTrue(exercise.waitForExistence(timeout: 15))
        exercise.tap()
        let answer = app.textViews["academy.native.answer"]
        XCTAssertTrue(answer.waitForExistence(timeout: 15), "The native answer editor did not open.")
        XCTAssertEqual(app.webViews.count, 0)
        let editorScroll = app.scrollViews["academy.native.exercise.scroll"]
        scrollUntilHittable(answer, in: editorScroll)
        assertWithinScreen(answer, app)
        capture("09 Native Exercise Editor", app)
        XCUIDevice.shared.orientation = .landscapeLeft
        let landscape = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            app.frame.width > app.frame.height
        }, object: nil)
        XCTAssertEqual(XCTWaiter.wait(for: [landscape], timeout: 10), .completed)
        scrollUntilHittable(answer, in: editorScroll)
        XCTAssertGreaterThanOrEqual(answer.frame.minX, app.frame.minX)
        XCTAssertLessThanOrEqual(answer.frame.maxX, app.frame.maxX)
        capture("10 Native Exercise Landscape", app)
        XCUIDevice.shared.orientation = .portrait
        scrollUntilHittable(answer, in: editorScroll)
        answer.tap()
        answer.typeText("deliberately invalid answer")
        let submit = app.buttons["academy.native.submit"]
        scrollUntilHittable(submit, in: editorScroll)
        XCTAssertTrue(submit.isHittable)
        submit.tap()
        let feedback = app.staticTexts["academy.native.feedback"]
        let response = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            feedback.exists && feedback.label != "Checking locally…" && !feedback.label.isEmpty
        }, object: nil)
        XCTAssertEqual(XCTWaiter.wait(for: [response], timeout: 15), .completed)
        app.navigationBars.buttons.element(boundBy: 0).tap()
        let choiceTask = app.cells["academy.native.exercise.foundation-path-trace"]
        XCTAssertTrue(choiceTask.waitForExistence(timeout: 15)); choiceTask.tap()
        let option = app.buttons["academy.native.option.a"]
        XCTAssertTrue(option.waitForExistence(timeout: 15))
        XCTAssertFalse(app.textViews["academy.native.answer"].exists, "Choice answers must not expose internal option codes.")
        option.tap()
        app.buttons["academy.native.submit"].tap()
        let choiceFeedback = app.staticTexts["academy.native.feedback"]
        let correct = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            choiceFeedback.exists && choiceFeedback.label.hasPrefix("Correct")
        }, object: nil)
        XCTAssertEqual(XCTWaiter.wait(for: [correct], timeout: 15), .completed)
        capture("10b Native Choice Practice", app)
    }

    func testNativeWorkspaceNotesPersistAfterRestart() throws {
        let app = launchNative()
        app.tabBars.buttons["Workspace"].tap()
        assertNativeTable("academy.native.workspace", app)
        XCTAssertTrue(app.tabBars.buttons["Home"].isHittable, "The workspace covers the native tab bar.")
        capture("11 Native Workspace", app)
        let notes = app.cells["academy.native.workspace.notes"]
        XCTAssertTrue(notes.waitForExistence(timeout: 15))
        scrollUntilHittable(notes, in: app.tables["academy.native.workspace"])
        notes.tap()
        XCTAssertTrue(app.tables["academy.native.notes"].waitForExistence(timeout: 15))
        app.buttons["academy.native.notes.add"].tap()
        let title = app.textFields["academy.native.notes.title"]
        XCTAssertTrue(title.waitForExistence(timeout: 15))
        let marker = "Native check " + UUID().uuidString
        title.tap()
        title.typeText(marker)
        let editor = app.textViews["academy.native.notes.editor"]
        XCTAssertTrue(editor.waitForExistence(timeout: 15))
        editor.tap()
        editor.typeText("Saved offline from the native iPhone editor.")
        let save = app.buttons["academy.native.notes.save"]
        XCTAssertTrue(save.isHittable)
        save.tap()
        XCTAssertTrue(app.tables["academy.native.notes"].waitForExistence(timeout: 15))
        capture("12 Native Notes Saved", app)
        app.terminate()
        app.launch()
        assertNativeTable("academy.native.home", app)
        app.tabBars.buttons["Workspace"].tap()
        let reopenedNotes = app.cells["academy.native.workspace.notes"]
        XCTAssertTrue(reopenedNotes.waitForExistence(timeout: 15))
        scrollUntilHittable(reopenedNotes, in: app.tables["academy.native.workspace"])
        reopenedNotes.tap()
        let saved = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", marker)).firstMatch
        XCTAssertTrue(saved.waitForExistence(timeout: 15), "The native note did not survive process restart.")
        XCTAssertEqual(app.webViews.count, 0)
        capture("13 Native Notes Restored", app)
    }

    private func launchNative() -> XCUIApplication {
        let app = XCUIApplication()
        application = app
        app.launch()
        XCTAssertTrue(app.tables["academy.native.home"].waitForExistence(timeout: 45))
        for label in ["Home", "Courses", "Practice", "Workspace"] {
            XCTAssertTrue(app.tabBars.buttons[label].exists)
        }
        return app
    }

    private func assertNativeTable(_ identifier: String, _ app: XCUIApplication,
                                   file: StaticString = #filePath, line: UInt = #line) {
        let table = app.tables[identifier]
        XCTAssertTrue(table.waitForExistence(timeout: 20), "Missing native table: \(identifier)", file: file, line: line)
        XCTAssertEqual(app.webViews.count, 0, "The main interface still hosts a web page.", file: file, line: line)
        assertWithinScreen(table, app, file: file, line: line)
        XCTAssertGreaterThanOrEqual(table.frame.width, app.frame.width * 0.90,
                                    "Content is constrained to a narrow webpage column.", file: file, line: line)
    }

    private func assertWithinScreen(_ element: XCUIElement, _ app: XCUIApplication,
                                    file: StaticString = #filePath, line: UInt = #line) {
        let frame = element.frame
        let screen = app.frame
        XCTAssertFalse(frame.isEmpty, file: file, line: line)
        XCTAssertGreaterThanOrEqual(frame.minX, screen.minX - 2, file: file, line: line)
        XCTAssertLessThanOrEqual(frame.maxX, screen.maxX + 2, file: file, line: line)
        XCTAssertGreaterThanOrEqual(frame.minY, screen.minY - 2, file: file, line: line)
        XCTAssertLessThanOrEqual(frame.maxY, screen.maxY + 2, file: file, line: line)
    }

    private func scrollUntilHittable(_ element: XCUIElement, in container: XCUIElement) {
        for _ in 0..<10 {
            if element.isHittable { return }
            container.swipeUp()
        }
    }

    private func capture(_ name: String, _ app: XCUIApplication) {
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
