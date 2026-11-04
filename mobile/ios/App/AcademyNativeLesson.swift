import UIKit

/// The lesson reader uses TextKit and UIKit controls, backed by the same local
/// course records as the other platforms. No website page is loaded here.
final class AcademyNativeLessonController: UIViewController {
    private let lessonID: String
    private let scrollView = UIScrollView()
    private let stack = UIStackView()
    private let footer = UIToolbar()
    private let counter = UILabel()
    private var previousItem: UIBarButtonItem!
    private var nextItem: UIBarButtonItem!
    private var lesson: [String: Any] = [:]
    private var sections: [[String: Any]] = []
    private var exercises: [[String: Any]] = []
    private var videos: [[String: Any]] = []
    private var sectionIndex = 0
    private var exercisesLoaded = false
    private var videosLoaded = false
    private var videoRequestPending = false
    private weak var overviewVideoButton: UIButton?
    private var videoFailure: String?
    private var completionPending = false
    private var loaded = false

    init(lessonID: String) {
        self.lessonID = lessonID
        super.init(nibName: nil, bundle: nil)
        title = "Lesson"
        hidesBottomBarWhenPushed = true
    }

    required init?(coder: NSCoder) { fatalError("Use init(lessonID:)") }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = AcademyTheme.background
        navigationItem.largeTitleDisplayMode = .never
        scrollView.accessibilityIdentifier = "academy.native.lesson"
        footer.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(footer)
        NSLayoutConstraint.activate([
            footer.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            footer.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            footer.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor)
        ])
        NativeLessonUI.canvas(scrollView, stack: stack, in: view, bottom: footer.topAnchor)
        counter.font = .preferredFont(forTextStyle: .caption1)
        counter.adjustsFontForContentSizeCategory = true
        counter.textAlignment = .center
        counter.numberOfLines = 2
        counter.accessibilityIdentifier = "academy.native.lesson.sectionPosition"
        previousItem = UIBarButtonItem(image: UIImage(systemName: "chevron.left"), primaryAction: UIAction { [weak self] _ in self?.move(-1) })
        previousItem.accessibilityLabel = "Previous section"
        previousItem.accessibilityIdentifier = "academy.native.lesson.previous"
        nextItem = UIBarButtonItem(image: UIImage(systemName: "chevron.right"), primaryAction: UIAction { [weak self] _ in self?.move(1) })
        nextItem.accessibilityLabel = "Next section"
        nextItem.accessibilityIdentifier = "academy.native.lesson.next"
        footer.items = [previousItem, NativeLessonUI.flexibleSpace(), UIBarButtonItem(customView: counter), NativeLessonUI.flexibleSpace(), nextItem]
        previousItem.isEnabled = false
        nextItem.isEnabled = false
        stack.addArrangedSubview(NativeLessonUI.label("Opening lesson…", style: .body))
        loadLesson()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        if loaded { loadExercises() }
    }

    private var route: String { "/api/lessons/" + NativeLessonUI.pathID(lessonID) }

    private func loadLesson() {
        AcademyNativeRuntime.shared.request(path: route) { [weak self] result in
            guard let self = self else { return }
            switch result {
            case .failure(let error):
                self.showLoadFailure(error.localizedDescription)
            case .success(let item):
                self.lesson = item
                self.title = item["title"] as? String ?? "Lesson"
                if item["locked"] as? Bool == true {
                    self.showLoadFailure(item["message"] as? String ?? "Complete the prerequisite lessons first.", retry: false)
                    return
                }
                self.sections = item["sections"] as? [[String: Any]] ?? []
                guard !self.sections.isEmpty else {
                    self.showLoadFailure("This lesson has no readable sections.")
                    return
                }
                self.loaded = true
                self.loadExercises()
                self.loadVideos()
                AcademyNativeRuntime.shared.request(path: self.route + "/reading-position") { [weak self] position in
                    guard let self = self else { return }
                    if case .success(let record) = position,
                       let saved = record["section_id"] as? String,
                       let index = self.sections.firstIndex(where: { $0["id"] as? String == saved }) {
                        self.sectionIndex = index
                    }
                    self.renderSection()
                    if case .failure = position {
                        self.stack.addArrangedSubview(NativeLessonUI.label("Your saved reading position could not be read. The lesson remains available; saved completion records were kept.", style: .footnote))
                    }
                }
            }
        }
    }

    private func showLoadFailure(_ message: String, retry: Bool = true) {
        NativeLessonUI.clear(stack)
        let heading = NativeLessonUI.label(lesson["title"] as? String ?? "Lesson unavailable", style: .title2)
        heading.accessibilityIdentifier = "academy.native.lesson.title"
        stack.addArrangedSubview(heading)
        stack.addArrangedSubview(NativeLessonUI.label(message, style: .body))
        if retry {
            stack.addArrangedSubview(NativeLessonUI.button("Try again", image: "arrow.clockwise") { [weak self] in self?.loadLesson() })
        }
    }

    private func loadExercises() {
        AcademyNativeRuntime.shared.request(path: "/api/exercises") { [weak self] result in
            guard let self = self else { return }
            switch result {
            case .success(let response):
                self.exercises = (response["items"] as? [[String: Any]] ?? []).filter { $0["lesson_id"] as? String == self.lessonID }
                self.exercisesLoaded = true
            case .failure:
                self.exercisesLoaded = false
            }
            if self.loaded, ["practice", "review"].contains(self.sections[self.sectionIndex]["kind"] as? String ?? "") {
                self.renderSection()
            }
        }
    }

    private func loadVideos() {
        AcademyNativeRuntime.shared.request(path: route + "/videos") { [weak self] result in
            guard let self = self else { return }
            self.videosLoaded = true
            switch result {
            case .success(let response):
                self.videos = response["videos"] as? [[String: Any]] ?? []
                self.videoFailure = nil
            case .failure(let error): self.videoFailure = error.localizedDescription
            }
            self.updateNavigation()
            self.overviewVideoButton?.isEnabled = true
        }
    }

    private func updateNavigation() {
        let choices = sections.enumerated().map { index, section in
            UIAction(title: section["title"] as? String ?? "Section", state: index == sectionIndex ? .on : .off) { [weak self] _ in
                self?.choose(index)
            }
        }
        let menu = UIBarButtonItem(title: "Sections", image: UIImage(systemName: "list.bullet"), primaryAction: nil,
                                   menu: UIMenu(title: "Lesson sections", children: choices))
        menu.accessibilityIdentifier = "academy.native.lesson.sections"
        let watch = UIBarButtonItem(image: UIImage(systemName: "play.rectangle"), primaryAction: UIAction { [weak self] _ in self?.openVideos() })
        watch.accessibilityLabel = "Video support"
        watch.accessibilityIdentifier = "academy.native.lesson.videos"
        watch.isEnabled = videosLoaded && !videoRequestPending
        navigationItem.rightBarButtonItems = [menu, watch]
    }

    private func move(_ offset: Int) { choose(sectionIndex + offset) }

    private func choose(_ index: Int) {
        guard sections.indices.contains(index) else { return }
        sectionIndex = index
        renderSection()
        let identifier = sections[index]["id"] as? String ?? "overview"
        AcademyNativeRuntime.shared.request(path: route + "/reading-position", method: "POST", body: ["section_id": identifier]) { [weak self] result in
            switch result {
            case .success:
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
            case .failure(let error): self?.notice("Reading position was not saved", error.localizedDescription)
            }
        }
    }

    private func renderSection() {
        guard sections.indices.contains(sectionIndex) else { return }
        NativeLessonUI.clear(stack)
        overviewVideoButton = nil
        let section = sections[sectionIndex]
        let heading = NativeLessonUI.label(section["title"] as? String ?? "Lesson", style: .title2)
        heading.accessibilityIdentifier = "academy.native.lesson.sectionTitle"
        stack.addArrangedSubview(heading)
        let kind = section["kind"] as? String ?? "content"
        if kind == "overview" {
            let titleLabel = NativeLessonUI.label(lesson["title"] as? String ?? "Lesson", style: .title1)
            titleLabel.accessibilityIdentifier = "academy.native.lesson.title"
            stack.insertArrangedSubview(titleLabel, at: 0)
            stack.addArrangedSubview(NativeLessonUI.label("Bundled lesson · available offline on this iPhone. Videos and external links need internet.", style: .footnote))
            if let objectives = lesson["objectives"] as? [String], !objectives.isEmpty {
                stack.addArrangedSubview(NativeLessonUI.label("What you will practise", style: .headline))
                objectives.forEach { stack.addArrangedSubview(NativeLessonUI.markdown("• " + $0)) }
            }
        }
        if kind == "practice" || kind == "review" {
            addPractice(review: kind == "review")
        } else {
            NativeLessonUI.appendMarkdown(section["body"] as? String ?? "", to: stack)
            if kind == "overview" {
                let button = NativeLessonUI.button("Video support", image: "play.rectangle") { [weak self] in self?.openVideos() }
                button.isEnabled = videosLoaded && !videoRequestPending
                overviewVideoButton = button
                stack.addArrangedSubview(button)
            }
        }
        counter.text = "Section \(sectionIndex + 1) of \(sections.count)"
        previousItem.isEnabled = sectionIndex > 0
        nextItem.isEnabled = sectionIndex + 1 < sections.count
        updateNavigation()
        scrollView.setContentOffset(CGPoint(x: 0, y: -scrollView.adjustedContentInset.top), animated: false)
        UIAccessibility.post(notification: .screenChanged, argument: heading)
    }

    private func addPractice(review: Bool) {
        guard exercisesLoaded else {
            stack.addArrangedSubview(NativeLessonUI.label("Practice records could not be loaded. Your existing answers and progress were kept.", style: .body))
            stack.addArrangedSubview(NativeLessonUI.button("Reload practice", image: "arrow.clockwise") { [weak self] in self?.loadExercises() })
            return
        }
        let required = exercises.filter { $0["optional"] as? Bool != true }
        let passed = required.filter { $0["ever_correct"] as? Bool == true }.count
        stack.addArrangedSubview(NativeLessonUI.label("\(passed) of \(required.count) required practice tasks passed. Reading a section and watching a video do not count as passing a task.", style: .body))
        if exercises.isEmpty {
            stack.addArrangedSubview(NativeLessonUI.label("There are no linked graded tasks for this lesson.", style: .body))
        }
        for task in exercises {
            guard let identifier = task["id"] as? String else { continue }
            let passed = task["ever_correct"] as? Bool == true
            let optional = task["optional"] as? Bool == true
            let button = NativeLessonUI.button((task["title"] as? String ?? "Practice") + (optional ? " · optional" : ""),
                                              image: passed ? "checkmark.circle.fill" : "chevron.right") { [weak self] in
                self?.navigationController?.pushViewController(AcademyNativeExerciseController(exerciseID: identifier), animated: true)
            }
            button.accessibilityIdentifier = "academy.native.lesson.exercise." + identifier
            stack.addArrangedSubview(button)
        }
        if review {
            let completed = lesson["completed"] as? Bool == true
            stack.addArrangedSubview(NativeLessonUI.label(completed ? "Lesson completion is saved on this device." : "Complete the required tasks, review your work, then record this lesson as complete.", style: .body))
            let button = NativeLessonUI.button(completed ? "Lesson complete" : "Complete lesson", image: "checkmark.circle") { [weak self] in self?.completeLesson() }
            button.isEnabled = !completed && !completionPending && passed == required.count
            button.accessibilityIdentifier = "academy.native.lesson.complete"
            stack.addArrangedSubview(button)
        }
    }

    private func completeLesson() {
        guard !completionPending else { return }
        completionPending = true
        renderSection()
        AcademyNativeRuntime.shared.request(path: route + "/complete", method: "POST", body: [:]) { [weak self] result in
            guard let self = self else { return }
            self.completionPending = false
            switch result {
            case .success(let response) where response["completed"] as? Bool == true:
                self.lesson["completed"] = true
                self.renderSection()
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
            case .success:
                self.notice("Lesson is not complete", "Complete all required practice tasks and prerequisites first.")
                self.renderSection()
            case .failure(let error):
                self.notice("Completion was not saved", error.localizedDescription)
                self.renderSection()
            }
        }
    }

    private func openVideos() {
        guard presentedViewController == nil, !videoRequestPending else { return }
        videoRequestPending = true
        overviewVideoButton?.isEnabled = false
        updateNavigation()
        // Read again when reopening the sheet, so a saved bookmark/watched flag
        // cannot be overwritten by the previous sheet's cached values.
        AcademyNativeRuntime.shared.request(path: route + "/videos") { [weak self] result in
            guard let self = self else { return }
            self.videoRequestPending = false
            self.videosLoaded = true
            switch result {
            case .success(let response):
                self.videos = response["videos"] as? [[String: Any]] ?? []
                self.videoFailure = nil
            case .failure(let error): self.videoFailure = error.localizedDescription
            }
            self.overviewVideoButton?.isEnabled = true
            self.updateNavigation()
            guard self.presentedViewController == nil, self.viewIfLoaded?.window != nil else { return }
            let controller = AcademyNativeVideoController(lessonID: self.lessonID, videos: self.videos,
                                                         failure: self.videoFailure, loading: false)
            let navigation = UINavigationController(rootViewController: controller)
            navigation.modalPresentationStyle = .pageSheet
            if let sheet = navigation.sheetPresentationController {
                sheet.detents = [.large()]
                sheet.prefersGrabberVisible = true
            }
            self.present(navigation, animated: true)
        }
    }

    private func notice(_ title: String, _ text: String) {
        let alert = UIAlertController(title: title, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }
}

private final class AcademyNativeVideoController: UIViewController {
    private let lessonID: String
    private let videos: [[String: Any]]
    private let failure: String?
    private let loading: Bool

    init(lessonID: String, videos: [[String: Any]], failure: String?, loading: Bool) {
        self.lessonID = lessonID
        self.videos = videos
        self.failure = failure
        self.loading = loading
        super.init(nibName: nil, bundle: nil)
        title = "Video support"
    }

    required init?(coder: NSCoder) { fatalError("Use init(lessonID:videos:failure:loading:)") }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = AcademyTheme.background
        navigationItem.rightBarButtonItem = UIBarButtonItem(systemItem: .done, primaryAction: UIAction { [weak self] _ in self?.dismiss(animated: true) })
        let scroll = UIScrollView()
        scroll.accessibilityIdentifier = "academy.native.lesson.videoSupport"
        let stack = UIStackView()
        NativeLessonUI.canvas(scroll, stack: stack, in: view, bottom: view.keyboardLayoutGuide.topAnchor)
        stack.addArrangedSubview(NativeLessonUI.label("Watch in YouTube", style: .title2))
        stack.addArrangedSubview(NativeLessonUI.label("Videos open in YouTube or your browser and need internet. Your lesson remains available offline on this iPhone. Return here to save a bookmark or watched marker; playback outside the app is not tracked automatically.", style: .body))
        if let failure = failure {
            stack.addArrangedSubview(NativeLessonUI.label("Video references could not be loaded: " + failure + " Close this sheet and reopen the lesson to try again.", style: .body))
        } else if videos.isEmpty {
            stack.addArrangedSubview(NativeLessonUI.label(loading ? "Video references are still being read from this device. Close and reopen this sheet after the lesson finishes opening." : "No video support is listed for this lesson.", style: .body))
        }
        for video in videos { stack.addArrangedSubview(AcademyNativeVideoCard(lessonID: lessonID, video: video)) }
    }
}

private final class AcademyNativeVideoCard: UIView {
    private let lessonID: String
    private let video: [String: Any]
    private let bookmark = UITextField()
    private let watched = UISwitch()
    private let status = UILabel()
    private var saveButton: UIButton!

    init(lessonID: String, video: [String: Any]) {
        self.lessonID = lessonID
        self.video = video
        super.init(frame: .zero)
        backgroundColor = AcademyTheme.card
        layer.cornerRadius = 18
        let content = UIStackView()
        content.axis = .vertical
        content.spacing = 14
        content.translatesAutoresizingMaskIntoConstraints = false
        addSubview(content)
        NSLayoutConstraint.activate([
            content.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 16),
            content.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -16),
            content.topAnchor.constraint(equalTo: topAnchor, constant: 16),
            content.bottomAnchor.constraint(equalTo: bottomAnchor, constant: -16)
        ])
        let identifier = video["id"] as? String ?? "video"
        let progress = video["progress"] as? [String: Any] ?? [:]
        content.addArrangedSubview(NativeLessonUI.label(video["title"] as? String ?? "Video", style: .headline))
        content.addArrangedSubview(NativeLessonUI.label(video["creator"] as? String ?? "", style: .subheadline))
        for key in ["focus", "compatibility_note", "practice_prompt"] {
            if let text = video[key] as? String, !text.isEmpty { content.addArrangedSubview(NativeLessonUI.label(text, style: .body)) }
        }
        let open = NativeLessonUI.button("Open on YouTube", image: "arrow.up.right.square") { [weak self] in self?.openYouTube() }
        open.accessibilityIdentifier = "academy.native.video.open"
        content.addArrangedSubview(open)
        content.addArrangedSubview(NativeLessonUI.label("Bookmark time (minutes:seconds)", style: .subheadline))
        bookmark.text = NativeLessonUI.time(progress["position_seconds"] as? Int ?? video["start_seconds"] as? Int ?? 0)
        bookmark.font = .preferredFont(forTextStyle: .body)
        bookmark.adjustsFontForContentSizeCategory = true
        bookmark.borderStyle = .roundedRect
        bookmark.keyboardType = .numbersAndPunctuation
        bookmark.accessibilityLabel = "Bookmark time"
        bookmark.accessibilityIdentifier = "academy.native.lesson.video.bookmark." + identifier
        let keyboardToolbar = UIToolbar()
        keyboardToolbar.sizeToFit()
        keyboardToolbar.items = [NativeLessonUI.flexibleSpace(), UIBarButtonItem(systemItem: .done, primaryAction: UIAction { [weak self] _ in self?.bookmark.resignFirstResponder() })]
        bookmark.inputAccessoryView = keyboardToolbar
        content.addArrangedSubview(bookmark)
        watched.isOn = progress["watched"] as? Bool ?? false
        watched.accessibilityLabel = "Watched, self recorded"
        watched.accessibilityIdentifier = "academy.native.lesson.video.watched." + identifier
        let row = UIStackView(arrangedSubviews: [NativeLessonUI.label("Watched (self recorded)", style: .body), watched])
        row.alignment = .center
        row.spacing = 12
        content.addArrangedSubview(row)
        saveButton = NativeLessonUI.button("Save viewing record", image: "bookmark") { [weak self] in self?.save() }
        saveButton.accessibilityIdentifier = "academy.native.lesson.video.save." + identifier
        content.addArrangedSubview(saveButton)
        status.font = .preferredFont(forTextStyle: .footnote)
        status.adjustsFontForContentSizeCategory = true
        status.numberOfLines = 0
        status.textColor = .secondaryLabel
        status.accessibilityIdentifier = "academy.native.video.status"
        status.text = "Viewing records are optional and separate from graded practice."
        content.addArrangedSubview(status)
    }

    required init?(coder: NSCoder) { fatalError("Use init(lessonID:video:)") }

    private func seconds() -> Int? {
        let parts = (bookmark.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines).split(separator: ":", omittingEmptySubsequences: false)
        guard (1...3).contains(parts.count) else { return nil }
        let values = parts.compactMap { Int($0) }
        guard values.count == parts.count, values.allSatisfy({ $0 >= 0 && $0 <= 86400 }), values.dropFirst().allSatisfy({ $0 < 60 }) else { return nil }
        let total = values.reduce(0) { $0 * 60 + $1 }
        let start = video["start_seconds"] as? Int ?? 0
        let end = video["end_seconds"] as? Int ?? 86400
        return total >= start && total <= end ? total : nil
    }

    private func openYouTube() {
        guard let videoID = video["video_id"] as? String,
              videoID.range(of: "^[A-Za-z0-9_-]{11}$", options: .regularExpression) != nil else {
            status.text = "This video reference is invalid. The offline lesson is still available."
            return
        }
        var url = URLComponents()
        url.scheme = "https"
        url.host = "www.youtube.com"
        url.path = "/watch"
        url.queryItems = [URLQueryItem(name: "v", value: videoID), URLQueryItem(name: "t", value: String(seconds() ?? video["start_seconds"] as? Int ?? 0))]
        guard let destination = url.url else { return }
        UIApplication.shared.open(destination, options: [:]) { [weak self] opened in
            self?.status.text = opened ? "Opened YouTube. Playback needs internet. Return here to save your viewing record." : "YouTube could not open. Check your connection and try again. The lesson remains available offline."
        }
    }

    private func save() {
        guard let position = seconds(), let identifier = video["id"] as? String else {
            status.text = "Enter a valid bookmark within this video's lesson segment (for example 2:30)."
            return
        }
        bookmark.resignFirstResponder()
        saveButton.isEnabled = false
        let body: [String: Any] = ["reference_id": identifier, "position_seconds": position, "watched": watched.isOn]
        AcademyNativeRuntime.shared.request(path: "/api/lessons/" + NativeLessonUI.pathID(lessonID) + "/videos/progress", method: "POST", body: body) { [weak self] result in
            guard let self = self else { return }
            self.saveButton.isEnabled = true
            switch result {
            case .success:
                self.status.text = "Viewing record saved on this iPhone."
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
            case .failure(let error): self.status.text = "Viewing record was not saved: " + error.localizedDescription
            }
        }
    }
}

private enum NativeLessonUI {
    static func pathID(_ value: String) -> String {
        value.addingPercentEncoding(withAllowedCharacters: CharacterSet.alphanumerics.union(CharacterSet(charactersIn: "-._~"))) ?? value
    }

    static func time(_ seconds: Int) -> String { String(format: "%d:%02d", seconds / 60, seconds % 60) }

    static func flexibleSpace() -> UIBarButtonItem { UIBarButtonItem(barButtonSystemItem: .flexibleSpace, target: nil, action: nil) }

    static func clear(_ stack: UIStackView) {
        stack.arrangedSubviews.forEach { stack.removeArrangedSubview($0); $0.removeFromSuperview() }
    }

    static func canvas(_ scroll: UIScrollView, stack: UIStackView, in view: UIView, bottom: NSLayoutYAxisAnchor) {
        scroll.translatesAutoresizingMaskIntoConstraints = false
        scroll.alwaysBounceVertical = true
        scroll.keyboardDismissMode = .interactive
        view.addSubview(scroll)
        stack.axis = .vertical
        stack.spacing = 18
        stack.translatesAutoresizingMaskIntoConstraints = false
        scroll.addSubview(stack)
        NSLayoutConstraint.activate([
            scroll.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scroll.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scroll.bottomAnchor.constraint(equalTo: bottom),
            stack.topAnchor.constraint(equalTo: scroll.contentLayoutGuide.topAnchor, constant: 20),
            stack.bottomAnchor.constraint(equalTo: scroll.contentLayoutGuide.bottomAnchor, constant: -24),
            stack.leadingAnchor.constraint(equalTo: scroll.contentLayoutGuide.leadingAnchor, constant: 16),
            stack.trailingAnchor.constraint(equalTo: scroll.contentLayoutGuide.trailingAnchor, constant: -16),
            stack.widthAnchor.constraint(equalTo: scroll.frameLayoutGuide.widthAnchor, constant: -32)
        ])
    }

    static func label(_ text: String, style: UIFont.TextStyle) -> UILabel {
        let label = UILabel()
        label.text = text
        label.font = .preferredFont(forTextStyle: style)
        label.adjustsFontForContentSizeCategory = true
        label.numberOfLines = 0
        label.textColor = style == .footnote || style == .subheadline ? .secondaryLabel : .label
        return label
    }

    static func button(_ title: String, image: String, action: @escaping () -> Void) -> UIButton {
        var config = UIButton.Configuration.tinted()
        config.title = title
        config.baseForegroundColor = AcademyTheme.accent
        config.image = UIImage(systemName: image)
        config.imagePadding = 10
        config.cornerStyle = .large
        config.contentInsets = NSDirectionalEdgeInsets(top: 14, leading: 14, bottom: 14, trailing: 14)
        config.titleLineBreakMode = .byWordWrapping
        let button = UIButton(configuration: config, primaryAction: UIAction { _ in action() })
        button.titleLabel?.adjustsFontForContentSizeCategory = true
        button.contentHorizontalAlignment = .leading
        return button
    }

    static func markdown(_ source: String, code: Bool = false) -> UITextView {
        let text = UITextView()
        text.isEditable = false
        text.isSelectable = true
        text.isScrollEnabled = false
        text.backgroundColor = code ? AcademyTheme.card : .clear
        text.textContainerInset = code ? UIEdgeInsets(top: 12, left: 12, bottom: 12, right: 12) : .zero
        text.textContainer.lineFragmentPadding = 0
        text.adjustsFontForContentSizeCategory = true
        text.layer.cornerRadius = 12
        text.font = code ? UIFontMetrics(forTextStyle: .body).scaledFont(for: .monospacedSystemFont(ofSize: 14, weight: .regular)) : .preferredFont(forTextStyle: .body)
        text.textColor = .label
        if code { text.text = source; text.accessibilityIdentifier = "academy.native.lesson.code"; return text }
        let output = NSMutableAttributedString(string: source, attributes: [.font: UIFont.preferredFont(forTextStyle: .body), .foregroundColor: UIColor.label])
        for (pattern, style) in [("\\*\\*([^*]+)\\*\\*", "bold"), ("`([^`]+)`", "code"), ("\\[([^\\]]+)\\]\\((https://[^\\s)]+)\\)", "link")] {
            guard let expression = try? NSRegularExpression(pattern: pattern) else { continue }
            let matches = expression.matches(in: output.string, range: NSRange(location: 0, length: output.length))
            for match in matches.reversed() {
                let string = output.string as NSString
                let body = string.substring(with: match.range(at: 1))
                var attributes: [NSAttributedString.Key: Any] = [.font: UIFont.preferredFont(forTextStyle: .body), .foregroundColor: UIColor.label]
                if style == "bold" { attributes[.font] = UIFont.preferredFont(forTextStyle: .headline) }
                if style == "code" {
                    attributes[.font] = UIFontMetrics(forTextStyle: .body).scaledFont(for: .monospacedSystemFont(ofSize: 15, weight: .regular))
                    attributes[.backgroundColor] = UIColorAcademyTheme.soft
                }
                if style == "link", let destination = URL(string: string.substring(with: match.range(at: 2))) { attributes[.link] = destination }
                output.replaceCharacters(in: match.range, with: NSAttributedString(string: body, attributes: attributes))
            }
        }
        text.attributedText = output
        return text
    }

    static func appendMarkdown(_ body: String, to stack: UIStackView) {
        var paragraph: [String] = []
        var code: [String] = []
        var fence: Character?
        func flush() {
            if !paragraph.isEmpty { stack.addArrangedSubview(markdown(paragraph.joined(separator: "\n"))); paragraph.removeAll() }
        }
        for line in body.replacingOccurrences(of: "\r\n", with: "\n").components(separatedBy: "\n") {
            let trimmed = line.trimmingCharacters(in: .whitespaces)
            if let marker = fence {
                if trimmed.count >= 3 && trimmed.allSatisfy({ $0 == marker }) {
                    stack.addArrangedSubview(markdown(code.joined(separator: "\n"), code: true))
                    code.removeAll(); fence = nil
                } else { code.append(line) }
                continue
            }
            if trimmed.hasPrefix("```") || trimmed.hasPrefix("~~~") { flush(); fence = trimmed.first; continue }
            if trimmed.isEmpty { flush(); continue }
            if trimmed.hasPrefix("#"), let space = trimmed.firstIndex(of: " "), trimmed[..<space].allSatisfy({ $0 == "#" }) {
                flush()
                stack.addArrangedSubview(label(String(trimmed[trimmed.index(after: space)...]), style: .headline))
            } else if trimmed.hasPrefix("- ") || trimmed.hasPrefix("* ") {
                flush(); stack.addArrangedSubview(markdown("• " + String(trimmed.dropFirst(2))))
            } else { paragraph.append(line) }
        }
        flush()
        if !code.isEmpty { stack.addArrangedSubview(markdown(code.joined(separator: "\n"), code: true)) }
    }
}
