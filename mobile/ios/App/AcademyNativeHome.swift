import UIKit

/// The Learning Studio's composition and brand, rendered with native views.
final class AcademyNativeHomeController: UITableViewController {
    private var dashboard = [String: Any]()
    private var lesson = [String: Any]()
    private var courses = [[String: Any]]()
    private var generation = 0
    private var loadError: String?

    init() { super.init(style: .plain); title = "MBANI Academy" }
    required init?(coder: NSCoder) { fatalError("Use init()") }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.accessibilityIdentifier = "academy.native.home"
        tableView.backgroundColor = AcademyTheme.background
        tableView.separatorStyle = .none
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 190
        tableView.contentInset.bottom = 20
        navigationItem.largeTitleDisplayMode = .never
        let logo = UIImageView(image: UIImage(named: "AcademyMark"))
        logo.contentMode = .scaleAspectFit
        logo.widthAnchor.constraint(equalToConstant: 30).isActive = true
        logo.heightAnchor.constraint(equalToConstant: 30).isActive = true
        let wordmark = UIImageView(image: UIImage(named: "MBANIWordmark")?.withRenderingMode(.alwaysOriginal))
        wordmark.contentMode = .scaleAspectFit
        wordmark.widthAnchor.constraint(equalToConstant: 112).isActive = true
        wordmark.heightAnchor.constraint(equalToConstant: 112 * 132 / 784).isActive = true
        wordmark.isAccessibilityElement = true
        wordmark.accessibilityLabel = "MBANI Academy"
        wordmark.accessibilityIdentifier = "academy.native.wordmark"
        let brand = UIStackView(arrangedSubviews: [logo, wordmark]); brand.spacing = 12; brand.alignment = .center
        navigationItem.titleView = brand
        refreshControl = UIRefreshControl()
        refreshControl?.addTarget(self, action: #selector(load), for: .valueChanged)
        NotificationCenter.default.addObserver(self, selector: #selector(load), name: Notification.Name("academyProgressChanged"), object: nil)
        load()
    }

    override func viewWillAppear(_ animated: Bool) { super.viewWillAppear(animated); load() }
    deinit { NotificationCenter.default.removeObserver(self) }

    @objc private func load() {
        generation += 1; let requested = generation
        AcademyNativeRuntime.shared.request(path: "/api/dashboard?path=\(AcademyNativeSelection.query)") { [weak self] result in
            guard let self = self, requested == self.generation else { return }
            self.refreshControl?.endRefreshing()
            switch result {
            case .failure(let error): self.loadError = error.localizedDescription; self.tableView.reloadData()
            case .success(let value):
                self.loadError = nil; self.dashboard = value; self.lesson = [:]
                self.updateCourseMenu(); self.tableView.reloadData()
                guard let next = value["current_lesson"] as? [String: Any], let id = next["id"] as? String else { return }
                AcademyNativeRuntime.shared.request(path: "/api/lessons?path=\(AcademyNativeSelection.query)") { [weak self] result in
                    guard let self = self, requested == self.generation else { return }
                    if case .success(let data) = result {
                        self.lesson = (data["items"] as? [[String: Any]] ?? []).first { $0["id"] as? String == id } ?? [:]
                        self.tableView.reloadData()
                    }
                }
            }
        }
        AcademyNativeRuntime.shared.request(path: "/api/paths") { [weak self] result in
            guard let self = self else { return }
            if case .success(let value) = result { self.courses = value["paths"] as? [[String: Any]] ?? []; self.updateCourseMenu() }
        }
    }

    private var selectedPath: [String: Any] { dashboard["path"] as? [String: Any] ?? [:] }
    private var nextLesson: [String: Any] { dashboard["current_lesson"] as? [String: Any] ?? [:] }

    private func updateCourseMenu() {
        let actions = courses.compactMap { item -> UIAction? in
            guard let id = item["id"] as? String, let title = item["title"] as? String else { return nil }
            return UIAction(title: title, state: id == AcademyNativeSelection.course ? .on : .off) { _ in AcademyNativeSelection.course = id }
        }
        navigationItem.rightBarButtonItem = UIBarButtonItem(title: selectedPath["title"] as? String ?? "Course",
            menu: UIMenu(title: "Your course", children: actions))
        navigationItem.rightBarButtonItem?.accessibilityIdentifier = "academy.native.home.coursePicker"
    }

    private func openCourses() {
        (tabBarController?.viewControllers?[1] as? UINavigationController)?.popToRootViewController(animated: false)
        tabBarController?.selectedIndex = 1
    }
    private func continueLesson() {
        guard let id = nextLesson["id"] as? String else { openCourses(); return }
        navigationController?.pushViewController(AcademyNativeLessonController(lessonID: id), animated: true)
    }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { 4 }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = AcademyHomeCell()
        switch indexPath.row {
        case 0:
            cell.stack.spacing = 16
            cell.stack.addArrangedSubview(AcademyTheme.eyebrow("MBANI / Learning Studio"))
            let headline = AcademyTheme.label("A little further, every day.", style: .largeTitle)
            headline.font = UIFontMetrics(forTextStyle: .largeTitle).scaledFont(for: .systemFont(ofSize: 34, weight: .bold))
            headline.attributedText = NSAttributedString(string: headline.text ?? "", attributes: [.kern: -1])
            cell.stack.addArrangedSubview(headline)
            cell.stack.addArrangedSubview(AcademyTheme.label("Your work, your pace. Pick up where you left off.", muted: true))
            let explore = AcademyTheme.button("Explore courses", image: "arrow.right") { [weak self] in self?.openCourses() }
            explore.contentHorizontalAlignment = .leading
            cell.stack.addArrangedSubview(explore)
        case 1:
            let ready = nextLesson["id"] is String
            if ready { cell.accessibilityIdentifier = "academy.native.continue" }
            let card = AcademyHomeCard()
            card.stack.addArrangedSubview(AcademyTheme.eyebrow((selectedPath["title"] as? String ?? "Your course") + " / Continue learning"))
            let title = AcademyTheme.label(nextLesson["title"] as? String ?? (dashboard.isEmpty ? "Opening your Academy…" : "Your next step"), style: .title2)
            title.font = UIFontMetrics(forTextStyle: .title2).scaledFont(for: .systemFont(ofSize: 27, weight: .bold))
            card.stack.addArrangedSubview(title)
            card.stack.addArrangedSubview(AcademyTheme.label(loadError ?? lesson["summary"] as? String ?? "Continue from your saved section. Your progress stays on this device.", muted: true))
            let continueButton = AcademyTheme.button(loadError == nil ? "Continue lesson" : "Try again", image: "arrow.right", primary: true) { [weak self] in
                if self?.loadError != nil { self?.load() } else { self?.continueLesson() }
            }
            continueButton.accessibilityIdentifier = "academy.native.home.continueButton"
            continueButton.isEnabled = ready || loadError != nil || !dashboard.isEmpty
            let row = UIStackView(arrangedSubviews: [continueButton, UIView()]); row.axis = .horizontal
            card.stack.addArrangedSubview(row)
            cell.stack.addArrangedSubview(card)
        case 2:
            let rule = UIView(); rule.backgroundColor = AcademyTheme.border
            rule.heightAnchor.constraint(equalToConstant: 1).isActive = true
            cell.stack.addArrangedSubview(rule)
            let metrics = UIStackView(); metrics.axis = .horizontal; metrics.distribution = .fillEqually; metrics.spacing = 20
            metrics.addArrangedSubview(metric("Lessons completed", value: dashboard["completed_lessons"] as? Int ?? 0, total: dashboard["total_lessons"] as? Int ?? 0))
            metrics.addArrangedSubview(metric("Required exercises", value: selectedPath["exercises_completed"] as? Int ?? 0, total: selectedPath["exercises_total"] as? Int ?? 0))
            cell.stack.addArrangedSubview(metrics)
            let progress = UIProgressView(progressViewStyle: .bar)
            progress.progressTintColor = AcademyTheme.accent; progress.trackTintColor = AcademyTheme.soft
            progress.progress = Float(dashboard["progress_percent"] as? Int ?? 0) / 100
            progress.accessibilityLabel = "Course progress"
            cell.stack.addArrangedSubview(progress)
        default:
            cell.stack.addArrangedSubview(AcademyTheme.eyebrow("Learn. Practise. Build."))
            cell.stack.addArrangedSubview(AcademyTheme.label("Lessons, practice and Notes stay available offline on this iPhone. Videos open separately and need internet.", style: .footnote, muted: true))
        }
        return cell
    }
    private func metric(_ title: String, value: Int, total: Int) -> UIView {
        let stack = UIStackView(); stack.axis = .vertical; stack.spacing = 10
        stack.addArrangedSubview(AcademyTheme.label(title, style: .subheadline, muted: true))
        let count = AcademyTheme.label("\(value) / \(total)", style: .title1)
        count.font = UIFontMetrics(forTextStyle: .title1).scaledFont(for: .systemFont(ofSize: 30, weight: .semibold))
        stack.addArrangedSubview(count); return stack
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if indexPath.row == 1 { continueLesson() }
    }
}

private final class AcademyHomeCell: UITableViewCell {
    let stack = UIStackView()
    init() {
        super.init(style: .default, reuseIdentifier: nil)
        backgroundColor = .clear; contentView.backgroundColor = .clear; selectionStyle = .none
        stack.axis = .vertical; stack.spacing = 22; stack.translatesAutoresizingMaskIntoConstraints = false
        contentView.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -20),
            stack.topAnchor.constraint(equalTo: contentView.topAnchor, constant: 18),
            stack.bottomAnchor.constraint(equalTo: contentView.bottomAnchor, constant: -18)
        ])
    }
    required init?(coder: NSCoder) { fatalError("Use init()") }
}

private final class AcademyHomeCard: UIView {
    let stack = UIStackView()
    private let accent = UIView()
    init() {
        super.init(frame: .zero)
        backgroundColor = AcademyTheme.card; layer.cornerRadius = 12; layer.borderWidth = 1
        clipsToBounds = true
        stack.axis = .vertical; stack.spacing = 21; stack.translatesAutoresizingMaskIntoConstraints = false
        accent.backgroundColor = AcademyTheme.accent; accent.translatesAutoresizingMaskIntoConstraints = false
        addSubview(accent); addSubview(stack)
        NSLayoutConstraint.activate([
            accent.leadingAnchor.constraint(equalTo: leadingAnchor), accent.trailingAnchor.constraint(equalTo: trailingAnchor),
            accent.topAnchor.constraint(equalTo: topAnchor), accent.heightAnchor.constraint(equalToConstant: 3),
            stack.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 22), stack.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -22),
            stack.topAnchor.constraint(equalTo: topAnchor, constant: 26), stack.bottomAnchor.constraint(equalTo: bottomAnchor, constant: -24)
        ])
        updateBorder()
    }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func traitCollectionDidChange(_ previousTraitCollection: UITraitCollection?) { super.traitCollectionDidChange(previousTraitCollection); updateBorder() }
    private func updateBorder() { layer.borderColor = AcademyTheme.border.resolvedColor(with: traitCollection).cgColor }
}
