import UIKit

enum AcademyNativeSelection {
    static var course: String {
        get { UserDefaults.standard.string(forKey: "nativeCourse") ?? "data-science" }
        set {
            UserDefaults.standard.set(newValue, forKey: "nativeCourse")
            NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
        }
    }
    static var query: String { course.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? "data-science" }
}

final class AcademyNativeRootController: UITabBarController {
    override func viewDidLoad() {
        super.viewDidLoad()
        view.accessibilityIdentifier = "academy.native.tabs"
        view.tintColor = .label
        tabBar.tintColor = .label
        let screens: [(UIViewController, String, String)] = [
            (AcademyNativeHomeController(), "Home", "house"),
            (AcademyNativeCoursesController(), "Courses", "books.vertical"),
            (AcademyNativePracticeController(), "Practice", "chevron.left.forwardslash.chevron.right"),
            (AcademyNativeWorkspaceController(), "Workspace", "square.grid.2x2")
        ]
        viewControllers = screens.enumerated().map { index, item in
            let navigation = UINavigationController(rootViewController: item.0)
            navigation.navigationBar.prefersLargeTitles = true
            navigation.navigationBar.tintColor = .label
            navigation.tabBarItem = UITabBarItem(title: item.1, image: UIImage(systemName: item.2), tag: index)
            navigation.tabBarItem.accessibilityIdentifier = "academy.native.tab.\(item.1.lowercased())"
            return navigation
        }
        NotificationCenter.default.addObserver(self, selector: #selector(applyAppearance),
            name: Notification.Name("academyAppearanceChanged"), object: nil)
        applyAppearance()
        AcademyNativeRuntime.shared.request(path: "/api/settings") { [weak self] result in
            guard case .success(let settings) = result else { return }
            let defaults = UserDefaults.standard
            if defaults.string(forKey: "nativeAppearance") == nil {
                defaults.set(settings["theme"] as? String ?? "system", forKey: "nativeAppearance")
            }
            if defaults.string(forKey: "nativeCourse") == nil {
                defaults.set(settings["learning_path"] as? String ?? "data-science", forKey: "nativeCourse")
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
            }
            self?.applyAppearance()
        }
    }
    @objc private func applyAppearance() {
        switch UserDefaults.standard.string(forKey: "nativeAppearance") ?? "system" {
        case "light": overrideUserInterfaceStyle = .light
        case "system": overrideUserInterfaceStyle = .unspecified
        default: overrideUserInterfaceStyle = .dark
        }
    }
    deinit { NotificationCenter.default.removeObserver(self) }
}

private struct NativeRow {
    var title: String
    var detail: String = ""
    var symbol: String = ""
    var identifier: String = ""
    var action: (() -> Void)? = nil
}
private struct NativeSection {
    var title: String
    var rows: [NativeRow]
    var footer: String = ""
}

private class NativeListController: UITableViewController {
    var sections = [NativeSection]()
    init(title: String, identifier: String) {
        super.init(style: .insetGrouped)
        self.title = title
        tableView.accessibilityIdentifier = identifier
    }
    required init?(coder: NSCoder) { fatalError("Use init(title:identifier:)") }
    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 85
        tableView.keyboardDismissMode = .onDrag
        refreshControl = UIRefreshControl()
        refreshControl?.addTarget(self, action: #selector(reloadContent), for: .valueChanged)
        NotificationCenter.default.addObserver(self, selector: #selector(reloadContent),
            name: Notification.Name("academyProgressChanged"), object: nil)
        sections = [NativeSection(title: "", rows: [NativeRow(title: "Opening your Academy…")])]
        reloadContent()
    }
    override func viewWillAppear(_ animated: Bool) { super.viewWillAppear(animated); reloadContent() }
    @objc func reloadContent() {}
    func loaded(_ sections: [NativeSection]) {
        self.sections = sections; refreshControl?.endRefreshing(); tableView.reloadData()
    }
    func failed(_ error: Error) {
        loaded([NativeSection(title: "Could not load", rows: [NativeRow(title: error.localizedDescription,
            detail: "Pull down to retry. Your saved progress is retained.", symbol: "exclamationmark.circle")])])
    }
    func push(_ controller: UIViewController) { navigationController?.pushViewController(controller, animated: true) }
    override func numberOfSections(in tableView: UITableView) -> Int { sections.count }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { sections[section].rows.count }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { sections[section].title }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? { sections[section].footer }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let row = sections[indexPath.section].rows[indexPath.row]
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        var content = cell.defaultContentConfiguration()
        content.text = row.title; content.secondaryText = row.detail.isEmpty ? nil : row.detail
        content.textProperties.numberOfLines = 0; content.secondaryTextProperties.numberOfLines = 0
        content.textProperties.font = .preferredFont(forTextStyle: .headline)
        content.secondaryTextProperties.font = .preferredFont(forTextStyle: .subheadline)
        content.secondaryTextProperties.color = .secondaryLabel
        content.image = row.symbol == "mbani" ? UIImage(named: "AcademyMark") : UIImage(systemName: row.symbol)
        content.imageProperties.maximumSize = CGSize(width: 42, height: 42)
        content.imageProperties.tintColor = .label
        cell.contentConfiguration = content
        cell.accessoryType = row.action == nil ? .none : .disclosureIndicator
        cell.selectionStyle = row.action == nil ? .none : .default
        cell.accessibilityIdentifier = row.identifier
        return cell
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true); sections[indexPath.section].rows[indexPath.row].action?()
    }
    deinit { NotificationCenter.default.removeObserver(self) }
}

private final class AcademyNativeHomeController: NativeListController {
    init() { super.init(title: "Today", identifier: "academy.native.home") }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func reloadContent() {
        AcademyNativeRuntime.shared.request(path: "/api/dashboard?path=\(AcademyNativeSelection.query)") { [weak self] result in
            guard let self = self else { return }
            do {
                let data = try result.get(), path = data["path"] as? [String: Any] ?? [:]
                let next = data["current_lesson"] as? [String: Any]
                var continueRow = NativeRow(title: "Choose your next lesson", detail: "Browse courses to begin.", symbol: "book")
                if let next = next, let id = next["id"] as? String {
                    continueRow = NativeRow(title: "Continue lesson", detail: next["title"] as? String ?? "Open lesson",
                        symbol: "arrow.right.circle", identifier: "academy.native.continue", action: { [weak self] in
                            self?.push(AcademyNativeLessonController(lessonID: id))
                        })
                }
                let course = path["title"] as? String ?? "Your course"
                self.loaded([
                    NativeSection(title: "MBANI ACADEMY", rows: [NativeRow(title: "A little further, every day.",
                        detail: "Your work, your pace. Pick up where you left off.", symbol: "mbani")]),
                    NativeSection(title: course, rows: [continueRow]),
                    NativeSection(title: "Your recorded progress", rows: [
                        NativeRow(title: "\(data["completed_lessons"] as? Int ?? 0) / \(data["total_lessons"] as? Int ?? 0) lessons", symbol: "checkmark.circle"),
                        NativeRow(title: "\(path["exercises_completed"] as? Int ?? 0) / \(path["exercises_total"] as? Int ?? 0) required exercises", symbol: "chevron.left.forwardslash.chevron.right")
                    ], footer: "Reading, exercise results and module checkpoints are recorded separately."),
                    NativeSection(title: "On this device", rows: [NativeRow(title: "Ready offline", detail: "Bundled lessons, practice and Notes work without internet. Videos open separately on YouTube and need a connection.", symbol: "iphone")])
                ])
            } catch { self.failed(error) }
        }
    }
}

private final class AcademyNativeCoursesController: NativeListController, UISearchResultsUpdating {
    private var courses = [[String: Any]]()
    private let search = UISearchController(searchResultsController: nil)
    init() { super.init(title: "Courses", identifier: "academy.native.courses") }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad()
        search.searchResultsUpdater = self; search.obscuresBackgroundDuringPresentation = false
        search.searchBar.placeholder = "Find a course"; navigationItem.searchController = search
        definesPresentationContext = true
    }
    override func reloadContent() {
        AcademyNativeRuntime.shared.request(path: "/api/paths") { [weak self] result in
            guard let self = self else { return }
            do { self.courses = try result.get()["paths"] as? [[String: Any]] ?? []; self.showCourses() }
            catch { self.failed(error) }
        }
    }
    func updateSearchResults(for searchController: UISearchController) { showCourses() }
    private func showCourses() {
        let query = search.searchBar.text ?? ""
        let rows = courses.filter { query.isEmpty || ($0["title"] as? String ?? "").localizedCaseInsensitiveContains(query) }.map { course -> NativeRow in
            let id = course["id"] as? String ?? "", title = course["title"] as? String ?? "Course"
            return NativeRow(title: title, detail: "\(course["lessons_completed"] as? Int ?? 0) / \(course["lessons_total"] as? Int ?? 0) lessons\n\(course["summary"] as? String ?? "")",
                symbol: "books.vertical", identifier: "academy.native.course.\(id)", action: { [weak self] in
                    AcademyNativeSelection.course = id
                    self?.push(AcademyNativeCourseController(courseID: id, courseTitle: title))
                })
        }
        loaded([NativeSection(title: "Your learning paths", rows: rows, footer: "Each course keeps its existing lessons, prerequisites and recorded progress.")])
    }
}

final class AcademyNativeCourseController: UITableViewController {
    private let courseID: String
    private var modules = [[String: Any]]()
    init(courseID: String, courseTitle: String) {
        self.courseID = courseID; super.init(style: .insetGrouped); title = courseTitle
    }
    required init?(coder: NSCoder) { fatalError("Use init(courseID:courseTitle:)") }
    override func viewDidLoad() {
        super.viewDidLoad(); tableView.accessibilityIdentifier = "academy.native.course.detail"
        tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 80
        NotificationCenter.default.addObserver(self, selector: #selector(load), name: Notification.Name("academyProgressChanged"), object: nil)
        load()
    }
    @objc private func load() {
        AcademyNativeRuntime.shared.request(path: "/api/paths/\(courseID)") { [weak self] result in
            guard let self = self else { return }
            do { self.modules = try result.get()["modules"] as? [[String: Any]] ?? []; self.tableView.reloadData() }
            catch { self.academyError(error) }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { modules.count }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { modules[section]["title"] as? String }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        ((modules[section]["lessons"] as? [[String: Any]]) ?? []).count + (modules[section]["assessment_id"] is String ? 1 : 0)
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let lessons = modules[indexPath.section]["lessons"] as? [[String: Any]] ?? []
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        var content = cell.defaultContentConfiguration()
        if indexPath.row < lessons.count {
            let lesson = lessons[indexPath.row], id = lesson["id"] as? String ?? ""
            let locked = !(lesson["missing_prerequisites"] as? [String] ?? []).isEmpty
            content.text = lesson["title"] as? String
            content.secondaryText = lesson["completed"] as? Bool == true ? "Completed" : locked ? "Prerequisites required" : "Ready to read"
            content.image = UIImage(systemName: lesson["completed"] as? Bool == true ? "checkmark.circle.fill" : locked ? "lock" : "book")
            cell.accessibilityIdentifier = "academy.native.lesson.\(id)"
        } else {
            content.text = "Module checkpoint"; content.secondaryText = "Open the independent assessment tool"
            content.image = UIImage(systemName: "checklist")
        }
        content.textProperties.numberOfLines = 0; content.secondaryTextProperties.numberOfLines = 0
        content.imageProperties.tintColor = .label
        cell.contentConfiguration = content; cell.accessoryType = .disclosureIndicator
        return cell
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let lessons = modules[indexPath.section]["lessons"] as? [[String: Any]] ?? []
        if indexPath.row < lessons.count, let id = lessons[indexPath.row]["id"] as? String {
            navigationController?.pushViewController(AcademyNativeLessonController(lessonID: id), animated: true)
        } else if let id = modules[indexPath.section]["assessment_id"] as? String {
            let controller = AcademyViewController(initialRoute: "#assessment/\(id)"); controller.title = "Assessment tool"
            navigationController?.pushViewController(controller, animated: true)
        }
    }
    deinit { NotificationCenter.default.removeObserver(self) }
}

private final class AcademyNativePracticeController: NativeListController, UISearchResultsUpdating {
    private var exercises = [[String: Any]]()
    private let search = UISearchController(searchResultsController: nil)
    private var readyOnly = true
    init() { super.init(title: "Practice", identifier: "academy.native.practice") }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad(); search.searchResultsUpdater = self; search.obscuresBackgroundDuringPresentation = false
        search.searchBar.placeholder = "Find a task"; navigationItem.searchController = search
        navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Ready", style: .plain, target: self, action: #selector(filterChanged))
        definesPresentationContext = true
    }
    @objc private func filterChanged() {
        readyOnly.toggle(); navigationItem.rightBarButtonItem?.title = readyOnly ? "Ready" : "All"; showExercises()
    }
    override func reloadContent() {
        AcademyNativeRuntime.shared.request(path: "/api/exercises?path=\(AcademyNativeSelection.query)") { [weak self] result in
            guard let self = self else { return }
            do { self.exercises = try result.get()["items"] as? [[String: Any]] ?? []; self.showExercises() }
            catch { self.failed(error) }
        }
    }
    func updateSearchResults(for searchController: UISearchController) { showExercises() }
    private func showExercises() {
        let query = search.searchBar.text ?? ""
        let rows = exercises.filter { (!readyOnly || $0["locked"] as? Bool != true) && (query.isEmpty || ($0["title"] as? String ?? "").localizedCaseInsensitiveContains(query)) }.map { exercise -> NativeRow in
            let id = exercise["id"] as? String ?? ""
            return NativeRow(title: exercise["title"] as? String ?? "Practice", detail: "\(exercise["type"] as? String ?? "Task") · \(exercise["difficulty"] as? String ?? "")",
                symbol: exercise["locked"] as? Bool == true ? "lock" : exercise["ever_correct"] as? Bool == true ? "checkmark.circle" : "chevron.left.forwardslash.chevron.right",
                identifier: "academy.native.exercise.\(id)", action: { [weak self] in self?.push(AcademyNativeExerciseController(exerciseID: id)) })
        }
        loaded([NativeSection(title: "\(rows.count) tasks", rows: rows.isEmpty ? [NativeRow(title: "No matching tasks", detail: "Try All, another search or another course.")] : rows,
            footer: "Python and SQL practice run locally in the Academy's bounded learning engine. Desktop lab instructions remain available in Workspace.")])
    }
}

final class AcademyNativeExerciseController: UIViewController, UITextViewDelegate {
    private let exerciseID: String
    private let scroll = UIScrollView()
    private let stack = UIStackView()
    private let answer = UITextView()
    private let submit = UIButton(type: .system)
    private let feedback = UILabel()
    private var hintIndex = 0
    private var hints = [String]()
    init(exerciseID: String) {
        self.exerciseID = exerciseID; super.init(nibName: nil, bundle: nil)
        hidesBottomBarWhenPushed = true
    }
    required init?(coder: NSCoder) { fatalError("Use init(exerciseID:)") }
    override func viewDidLoad() {
        super.viewDidLoad(); title = "Practice"; view.backgroundColor = .systemGroupedBackground
        view.accessibilityIdentifier = "academy.native.exercise.detail"
        navigationItem.largeTitleDisplayMode = .never
        scroll.translatesAutoresizingMaskIntoConstraints = false; stack.translatesAutoresizingMaskIntoConstraints = false
        scroll.keyboardDismissMode = .interactive; stack.axis = .vertical; stack.spacing = 20
        scroll.accessibilityIdentifier = "academy.native.exercise.scroll"
        view.addSubview(scroll); scroll.addSubview(stack)
        NSLayoutConstraint.activate([
            scroll.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scroll.leadingAnchor.constraint(equalTo: view.leadingAnchor), scroll.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scroll.bottomAnchor.constraint(equalTo: view.keyboardLayoutGuide.topAnchor),
            stack.topAnchor.constraint(equalTo: scroll.contentLayoutGuide.topAnchor, constant: 20),
            stack.leadingAnchor.constraint(equalTo: scroll.contentLayoutGuide.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: scroll.contentLayoutGuide.trailingAnchor, constant: -20),
            stack.bottomAnchor.constraint(equalTo: scroll.contentLayoutGuide.bottomAnchor, constant: -24),
            stack.widthAnchor.constraint(equalTo: scroll.frameLayoutGuide.widthAnchor, constant: -40)
        ])
        AcademyNativeRuntime.shared.request(path: "/api/exercises/\(exerciseID)") { [weak self] result in
            guard let self = self else { return }
            do { self.render(try result.get()) } catch { self.academyError(error) }
        }
    }
    private func label(_ text: String, style: UIFont.TextStyle = .body) -> UILabel {
        let label = UILabel(); label.text = text; label.font = .preferredFont(forTextStyle: style)
        label.adjustsFontForContentSizeCategory = true; label.numberOfLines = 0; return label
    }
    private func render(_ exercise: [String: Any]) {
        for child in stack.arrangedSubviews { child.removeFromSuperview() }
        stack.addArrangedSubview(label(exercise["title"] as? String ?? "Practice", style: .title2))
        if exercise["locked"] as? Bool == true {
            stack.addArrangedSubview(label(exercise["message"] as? String ?? "Complete the prerequisites before this task.")); return
        }
        stack.addArrangedSubview(label(exercise["prompt"] as? String ?? ""))
        let metadata = exercise["metadata"] as? [String: Any] ?? [:]
        let type = exercise["type"] as? String ?? ""
        let options = metadata["options"] as? [[String: Any]] ?? []
        let usesChoices = !options.isEmpty || type == "true_false"
        answer.text = UserDefaults.standard.string(forKey: "nativeDraft.\(exerciseID)") ?? metadata["starter_code"] as? String ?? ""
        if usesChoices {
            let choices = options.isEmpty ? [["id": "true", "text": "True"], ["id": "false", "text": "False"]] : options
            for choice in choices {
                let value = choice["id"] as? String ?? "", text = choice["text"] as? String ?? value
                let button = UIButton(type: .system); var configuration = UIButton.Configuration.tinted()
                configuration.title = text; configuration.baseForegroundColor = .label
                configuration.titleLineBreakMode = .byWordWrapping; configuration.contentInsets = NSDirectionalEdgeInsets(top: 14, leading: 14, bottom: 14, trailing: 14)
                button.configuration = configuration
                button.accessibilityIdentifier = "academy.native.option.\(value)"
                button.tag = 518
                button.configurationUpdateHandler = { button in
                    var updated = button.configuration
                    updated?.baseForegroundColor = button.isSelected ? .systemBackground : .label
                    updated?.background.backgroundColor = button.isSelected ? .label : .tertiarySystemFill
                    updated?.image = UIImage(systemName: button.isSelected ? "checkmark.circle.fill" : "circle")
                    updated?.imagePadding = 10
                    button.configuration = updated
                }
                button.isSelected = answer.text == value
                button.addAction(UIAction { [weak self, weak button] _ in
                    guard let self = self else { return }
                    self.answer.text = value; self.textViewDidChange(self.answer)
                    self.stack.arrangedSubviews.compactMap { $0 as? UIButton }.filter { $0.tag == 518 }.forEach { $0.isSelected = false }
                    button?.isSelected = true
                }, for: .touchUpInside)
                stack.addArrangedSubview(button)
            }
        }
        if !usesChoices { stack.addArrangedSubview(label("Your answer", style: .headline)) }
        answer.accessibilityIdentifier = "academy.native.answer"; answer.accessibilityLabel = "Your answer"
        answer.backgroundColor = .secondarySystemGroupedBackground; answer.layer.cornerRadius = 12
        answer.font = UIFontMetrics.default.scaledFont(for: .monospacedSystemFont(ofSize: 16, weight: .regular))
        answer.adjustsFontForContentSizeCategory = true; answer.autocorrectionType = .no; answer.autocapitalizationType = .none
        answer.smartQuotesType = .no; answer.smartDashesType = .no
        answer.textContainerInset = UIEdgeInsets(top: 14, left: 12, bottom: 14, right: 12)
        answer.delegate = self; answer.heightAnchor.constraint(equalToConstant: type == "code" || type == "sql" ? 230 : 100).isActive = true
        if !usesChoices { stack.addArrangedSubview(answer) }
        var config = UIButton.Configuration.filled(); config.title = "Check answer"
        config.baseBackgroundColor = .label; config.baseForegroundColor = .systemBackground
        config.contentInsets = NSDirectionalEdgeInsets(top: 15, leading: 20, bottom: 15, trailing: 20)
        submit.configuration = config; submit.accessibilityIdentifier = "academy.native.submit"
        submit.addTarget(self, action: #selector(checkAnswer), for: .touchUpInside); stack.addArrangedSubview(submit)
        feedback.numberOfLines = 0; feedback.font = .preferredFont(forTextStyle: .body); feedback.adjustsFontForContentSizeCategory = true
        feedback.accessibilityIdentifier = "academy.native.feedback"; stack.addArrangedSubview(feedback)
        hints = exercise["hints"] as? [String] ?? []
        if !hints.isEmpty {
            let hint = UIButton(type: .system); hint.setTitle("Show a hint", for: .normal)
            hint.addAction(UIAction { [weak self] _ in
                guard let self = self else { return }
                self.academyMessage(title: "Hint \(self.hintIndex + 1)", text: self.hints[self.hintIndex])
                self.hintIndex = min(self.hintIndex + 1, self.hints.count - 1)
            }, for: .touchUpInside); stack.addArrangedSubview(hint)
        }
    }
    func textViewDidChange(_ textView: UITextView) { UserDefaults.standard.set(textView.text, forKey: "nativeDraft.\(exerciseID)") }
    @objc private func checkAnswer() {
        view.endEditing(true); submit.isEnabled = false; feedback.text = "Checking locally…"
        AcademyNativeRuntime.shared.request(path: "/api/exercises/\(exerciseID)/submit", method: "POST", body: ["answer": answer.text ?? ""]) { [weak self] result in
            guard let self = self else { return }; self.submit.isEnabled = true
            do {
                let value = try result.get()
                self.feedback.text = (value["correct"] as? Bool == true ? "Correct\n" : "Review needed\n") + (value["feedback"] as? String ?? "Your attempt has been recorded.")
                if let output = value["output"] as? String, !output.isEmpty { self.feedback.text?.append("\n\n" + output) }
                UIAccessibility.post(notification: .announcement, argument: self.feedback.text)
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
            } catch { self.feedback.text = error.localizedDescription }
        }
    }
}
