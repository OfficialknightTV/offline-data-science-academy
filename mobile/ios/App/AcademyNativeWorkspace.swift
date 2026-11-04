import UIKit
import UniformTypeIdentifiers

// Workspace navigation is native UIKit. The retained document workspace is
// opened explicitly only for advanced tools and protected certificate HTML.
final class AcademyNativeWorkspaceController: UITableViewController {
    private let sections: [[(String, String, String, String)]] = [
        [("projects", "Projects", "folder", "Practical work and saved submissions"),
         ("assessments", "Assessments", "checklist", "Module checkpoints and final assessments"),
         ("certificates", "Certificates", "rosette", "Completion records and certificate documents"),
         ("progress", "Progress", "chart.bar", "Recorded lessons and mastery evidence"),
         ("resources", "Resources", "tray.full", "Offline datasets and notebook exports")],
        [("notes", "Notes", "note.text", "Your saved notes, tags and lesson attachments"),
         ("search", "Search", "magnifyingglass", "Find lessons, practice and your notes"),
         ("workshop", "Prompt workshop", "text.bubble", "Advanced document workspace"),
         ("ai-library", "AI library", "books.vertical", "Advanced document workspace")],
        [("settings", "Settings", "gearshape", "Appearance, profile and backup transfer"),
         ("sync", "Progress on this device", "iphone", "Saved locally; transfer with an Academy backup")]
    ]

    init() {
        super.init(style: .insetGrouped)
        title = "Workspace"
    }
    required init?(coder: NSCoder) { fatalError("Use init()") }

    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.accessibilityIdentifier = "academy.native.workspace"
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 76
    }
    override func numberOfSections(in tableView: UITableView) -> Int { sections.count }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { sections[section].count }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        ["Learning", "Your workspace", "Your app"][section]
    }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        section == 2 ? "Lessons, notes and recorded progress are available offline on this iPhone or iPad. External videos need internet." : nil
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let entry = sections[indexPath.section][indexPath.row]
        let cell = workspaceCell(title: entry.1, detail: entry.3, symbol: entry.2)
        cell.accessibilityIdentifier = "academy.native.workspace.\(entry.0)"
        return cell
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let entry = sections[indexPath.section][indexPath.row]
        let next: UIViewController
        switch entry.0 {
        case "notes": next = AcademyNativeNotesController()
        case "progress": next = AcademyNativeProgressController()
        case "settings": next = AcademyNativeSettingsController()
        case "resources": next = AcademyNativeResourcesController()
        case "certificates": next = AcademyNativeCertificatesController()
        case "projects": next = AcademyNativeWorkListController(kind: "projects")
        case "assessments": next = AcademyNativeWorkListController(kind: "assessments")
        case "search": next = AcademyNativeSearchController()
        case "sync":
            academyMessage(title: "Your progress stays here", text: "This iPhone app saves progress in its private storage. Automatic cloud sync is not configured. Use Settings to export an Academy backup or restore one from another device. Restoring replaces the active records and keeps a recovery copy.")
            return
        default:
            next = AcademyViewController(initialRoute: "#\(entry.0)")
            next.title = entry.1
        }
        navigationController?.pushViewController(next, animated: true)
    }
}

private func workspaceText(_ value: Any?) -> String {
    if let text = value as? String { return text }
    if let number = value as? NSNumber { return number.stringValue }
    return ""
}

private func workspaceComponent(_ value: String) -> String {
    value.addingPercentEncoding(withAllowedCharacters: CharacterSet.urlPathAllowed.subtracting(CharacterSet(charactersIn: "/?#%"))) ?? ""
}

private func workspaceCell(title: String, detail: String = "", symbol: String? = nil, disclosure: Bool = true) -> UITableViewCell {
    let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
    cell.backgroundConfiguration = AcademyTheme.cardBackground()
    var content = cell.defaultContentConfiguration()
    content.text = title
    content.secondaryText = detail.isEmpty ? nil : detail
    content.textProperties.font = .preferredFont(forTextStyle: .body)
    content.textProperties.numberOfLines = 0
    content.secondaryTextProperties.font = .preferredFont(forTextStyle: .subheadline)
    content.textProperties.color = AcademyTheme.ink
    content.secondaryTextProperties.color = AcademyTheme.muted
    content.secondaryTextProperties.numberOfLines = 0
    if let symbol = symbol { content.image = UIImage(systemName: symbol); content.imageProperties.tintColor = AcademyTheme.accent }
    cell.contentConfiguration = content
    cell.accessoryType = disclosure ? .disclosureIndicator : .none
    if !disclosure { cell.selectionStyle = .none }
    return cell
}

private extension UIViewController {
    func workspaceShare(path: String, filename: String) {
        let busy = UIActivityIndicatorView(style: .medium)
        navigationItem.rightBarButtonItem = UIBarButtonItem(customView: busy)
        busy.startAnimating()
        AcademyNativeRuntime.shared.download(path: path) { [weak self] result in
            guard let self = self else { return }
            self.navigationItem.rightBarButtonItem = nil
            switch result {
            case .failure(let error): self.academyError(error)
            case .success(let document):
                do {
                    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("academy-native-\(UUID().uuidString)", isDirectory: true)
                    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
                    let target = folder.appendingPathComponent(filename)
                    try document.0.write(to: target, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
                    let share = UIActivityViewController(activityItems: [target], applicationActivities: nil)
                    share.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: folder) }
                    share.popoverPresentationController?.sourceView = self.view
                    share.popoverPresentationController?.sourceRect = CGRect(x: self.view.bounds.midX, y: self.view.bounds.midY, width: 1, height: 1)
                    self.present(share, animated: true)
                } catch { self.academyError(error) }
            }
        }
    }
}

private final class AcademyNativeNotesController: UITableViewController, UISearchResultsUpdating {
    private var notes = [[String: Any]]()
    private var visible = [[String: Any]]()
    private let search = UISearchController(searchResultsController: nil)
    init() { super.init(style: .insetGrouped); title = "Notes" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.accessibilityIdentifier = "academy.native.notes"
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 80
        let add = UIBarButtonItem(barButtonSystemItem: .add, target: self, action: #selector(addNote))
        add.accessibilityIdentifier = "academy.native.notes.add"
        add.accessibilityLabel = "New note"
        navigationItem.rightBarButtonItem = add
        search.searchResultsUpdater = self
        search.obscuresBackgroundDuringPresentation = false
        search.searchBar.placeholder = "Search notes and tags"
        navigationItem.searchController = search
        definesPresentationContext = true
        refreshControl = UIRefreshControl()
        refreshControl?.addTarget(self, action: #selector(loadNotes), for: .valueChanged)
    }
    override func viewWillAppear(_ animated: Bool) { super.viewWillAppear(animated); loadNotes() }
    @objc private func loadNotes() {
        AcademyNativeRuntime.shared.request(path: "/api/notes") { [weak self] result in
            guard let self = self else { return }
            self.refreshControl?.endRefreshing()
            switch result {
            case .failure(let error): self.academyError(error)
            case .success(let data): self.notes = data["items"] as? [[String: Any]] ?? []; self.updateSearchResults(for: self.search)
            }
        }
    }
    func updateSearchResults(for searchController: UISearchController) {
        let query = (searchController.searchBar.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        visible = query.isEmpty ? notes : notes.filter {
            (workspaceText($0["title"]) + " " + workspaceText($0["body"]) + " " + (($0["tags"] as? [String]) ?? []).joined(separator: " ")).localizedCaseInsensitiveContains(query)
        }
        tableView.reloadData()
    }
    @objc private func addNote() { navigationController?.pushViewController(AcademyNativeNoteEditor(note: nil), animated: true) }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { max(visible.count, 1) }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        "Saved on this device and included in your Academy backup. Existing lesson and project attachments are retained when editing."
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        guard !visible.isEmpty else { return workspaceCell(title: notes.isEmpty ? "No notes yet" : "No matching notes", detail: "Tap + to create a note.", disclosure: false) }
        let item = visible[indexPath.row]
        let tags = (item["tags"] as? [String] ?? []).joined(separator: ", ")
        let body = workspaceText(item["body"]).replacingOccurrences(of: "\n", with: " ")
        return workspaceCell(title: workspaceText(item["title"]), detail: String(body.prefix(140)) + (tags.isEmpty ? "" : "\n" + tags))
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        guard !visible.isEmpty else { return }
        navigationController?.pushViewController(AcademyNativeNoteEditor(note: visible[indexPath.row]), animated: true)
    }
    override func tableView(_ tableView: UITableView, trailingSwipeActionsConfigurationForRowAt indexPath: IndexPath) -> UISwipeActionsConfiguration? {
        guard !visible.isEmpty else { return nil }
        let note = visible[indexPath.row]
        let action = UIContextualAction(style: .destructive, title: "Delete") { [weak self] _, _, done in
            guard let self = self else { done(false); return }
            let alert = UIAlertController(title: "Delete this note?", message: "The note will be removed from this device. Existing exported backups are unchanged.", preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in done(false) })
            alert.addAction(UIAlertAction(title: "Delete", style: .destructive) { _ in
                AcademyNativeRuntime.shared.request(path: "/api/notes/\(workspaceText(note["id"]))", method: "DELETE") { result in
                    switch result {
                    case .failure(let error): done(false); self.academyError(error)
                    case .success: done(true); self.loadNotes()
                    }
                }
            })
            self.present(alert, animated: true)
        }
        let configuration = UISwipeActionsConfiguration(actions: [action])
        configuration.performsFirstActionWithFullSwipe = false
        return configuration
    }
}

private final class AcademyNativeNoteEditor: UIViewController {
    private let note: [String: Any]?
    private let titleField = UITextField()
    private let bodyField = UITextView()
    private let tagsField = UITextField()
    private var saving = false
    init(note: [String: Any]?) { self.note = note; super.init(nibName: nil, bundle: nil); title = note == nil ? "New note" : "Edit note"; hidesBottomBarWhenPushed = true }
    required init?(coder: NSCoder) { fatalError("Use init(note:)") }
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = AcademyTheme.background
        let scroll = UIScrollView()
        scroll.keyboardDismissMode = .interactive
        scroll.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(scroll)
        let stack = UIStackView()
        stack.axis = .vertical; stack.spacing = 12; stack.translatesAutoresizingMaskIntoConstraints = false
        scroll.addSubview(stack)
        func label(_ text: String) -> UILabel { let label = UILabel(); label.text = text; label.font = .preferredFont(forTextStyle: .headline); label.adjustsFontForContentSizeCategory = true; return label }
        titleField.placeholder = "Title"; titleField.text = workspaceText(note?["title"])
        titleField.borderStyle = .roundedRect; titleField.font = .preferredFont(forTextStyle: .body); titleField.adjustsFontForContentSizeCategory = true
        titleField.accessibilityIdentifier = "academy.native.notes.title"; titleField.accessibilityLabel = "Note title"
        bodyField.text = workspaceText(note?["body"]); bodyField.font = .preferredFont(forTextStyle: .body)
        bodyField.adjustsFontForContentSizeCategory = true; bodyField.isScrollEnabled = false
        bodyField.backgroundColor = AcademyTheme.card; bodyField.layer.cornerRadius = 12
        bodyField.textContainerInset = UIEdgeInsets(top: 14, left: 10, bottom: 14, right: 10)
        bodyField.accessibilityIdentifier = "academy.native.notes.editor"; bodyField.accessibilityLabel = "Note body"
        tagsField.placeholder = "Tags, separated by commas"; tagsField.text = (note?["tags"] as? [String] ?? []).joined(separator: ", ")
        tagsField.borderStyle = .roundedRect; tagsField.font = .preferredFont(forTextStyle: .body); tagsField.adjustsFontForContentSizeCategory = true
        tagsField.accessibilityIdentifier = "academy.native.notes.tags"; tagsField.accessibilityLabel = "Note tags"
        [label("Title"), titleField, label("Note"), bodyField, label("Tags"), tagsField].forEach(stack.addArrangedSubview)
        let keyboardToolbar = UIToolbar(); keyboardToolbar.sizeToFit()
        keyboardToolbar.items = [UIBarButtonItem(barButtonSystemItem: .flexibleSpace, target: nil, action: nil), UIBarButtonItem(barButtonSystemItem: .done, target: self, action: #selector(endEditing))]
        titleField.inputAccessoryView = keyboardToolbar; bodyField.inputAccessoryView = keyboardToolbar; tagsField.inputAccessoryView = keyboardToolbar
        NSLayoutConstraint.activate([
            scroll.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor), scroll.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor), scroll.bottomAnchor.constraint(equalTo: view.keyboardLayoutGuide.topAnchor),
            stack.topAnchor.constraint(equalTo: scroll.contentLayoutGuide.topAnchor, constant: 20), stack.leadingAnchor.constraint(equalTo: scroll.contentLayoutGuide.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: scroll.contentLayoutGuide.trailingAnchor, constant: -20), stack.bottomAnchor.constraint(equalTo: scroll.contentLayoutGuide.bottomAnchor, constant: -24),
            stack.widthAnchor.constraint(equalTo: scroll.frameLayoutGuide.widthAnchor, constant: -40), bodyField.heightAnchor.constraint(greaterThanOrEqualToConstant: 280),
            titleField.heightAnchor.constraint(greaterThanOrEqualToConstant: 44), tagsField.heightAnchor.constraint(greaterThanOrEqualToConstant: 44)
        ])
        navigationItem.leftBarButtonItem = UIBarButtonItem(barButtonSystemItem: .cancel, target: self, action: #selector(cancel))
        let save = UIBarButtonItem(barButtonSystemItem: .save, target: self, action: #selector(save))
        save.accessibilityIdentifier = "academy.native.notes.save"; navigationItem.rightBarButtonItem = save
    }
    @objc private func endEditing() { view.endEditing(true) }
    @objc private func cancel() {
        guard !saving else { return }
        let oldTags = (note?["tags"] as? [String] ?? []).joined(separator: ", ")
        if titleField.text == workspaceText(note?["title"]) && bodyField.text == workspaceText(note?["body"]) && tagsField.text == oldTags {
            navigationController?.popViewController(animated: true); return
        }
        let alert = UIAlertController(title: "Keep editing?", message: "These changes have not been saved.", preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Keep editing", style: .cancel))
        alert.addAction(UIAlertAction(title: "Discard changes", style: .destructive) { [weak self] _ in self?.navigationController?.popViewController(animated: true) })
        present(alert, animated: true)
    }
    @objc private func save() {
        guard !saving else { return }
        let title = (titleField.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        let body = (bodyField.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty, !body.isEmpty, title.count <= 200, body.count <= 20_000 else {
            academyMessage(title: "Check your note", text: "Add a title and note body. Use at most 200 characters for the title and 20,000 for the body."); return
        }
        saving = true; navigationItem.rightBarButtonItem?.isEnabled = false
        let path = note == nil ? "/api/notes" : "/api/notes/\(workspaceText(note?["id"]))"
        let payload: [String: Any] = ["title": title, "body": body,
            "tags": (tagsField.text ?? "").components(separatedBy: ","),
            "target_type": workspaceText(note?["target_type"]).isEmpty ? "general" : workspaceText(note?["target_type"]),
            "target_id": workspaceText(note?["target_id"])]
        AcademyNativeRuntime.shared.request(path: path, method: "POST", body: payload) { [weak self] result in
            guard let self = self else { return }
            self.saving = false; self.navigationItem.rightBarButtonItem?.isEnabled = true
            switch result {
            case .failure(let error): self.academyError(error)
            case .success:
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
                self.navigationController?.popViewController(animated: true)
            }
        }
    }
}

private final class AcademyNativeSettingsController: UITableViewController, UIDocumentPickerDelegate {
    private var settings = [String: Any]()
    private var storage = [String: Any]()
    private var importing = false
    init() { super.init(style: .insetGrouped); title = "Settings" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad()
        tableView.accessibilityIdentifier = "academy.native.settings"
        tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 64
        AcademyNativeRuntime.shared.request(path: "/api/settings") { [weak self] result in
            guard let self = self else { return }
            if case .success(let data) = result { self.settings = data; self.tableView.reloadData() }
            if case .failure(let error) = result { self.academyError(error) }
        }
        loadStorage()
    }
    private func loadStorage() {
        AcademyNativeRuntime.shared.request(path: "/api/storage") { [weak self] result in
            if case .success(let data) = result { self?.storage = data; self?.tableView.reloadData() }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { 4 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { [1, 3, 3, 2][section] }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { ["Profile", "Appearance", "Backup transfer", "On this device"][section] }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        if section == 1 { return "System uses your iPhone or iPad appearance. Native controls follow the available iOS design and accessibility settings." }
        if section == 2 { return "A restore replaces the active learner records, validates the backup first and retains a recovery copy. Updates retain app data; deleting the app removes its local data." }
        if section == 3 { return "Bundled lessons, practice and notes work offline. YouTube and other external references require internet. Desktop Jupyter and VS Code stay on a computer." }
        return nil
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        switch indexPath.section {
        case 0:
            let name = workspaceText(settings["profile_name"])
            return workspaceCell(title: "Display name", detail: name.isEmpty ? "Academy learner" : name, symbol: "person.crop.circle")
        case 1:
            let values = ["system", "light", "dark"]
            let cell = workspaceCell(title: ["System", "Light", "Dark"][indexPath.row], disclosure: false)
            let appearance = UserDefaults.standard.string(forKey: "nativeAppearance") ?? workspaceText(settings["theme"])
            cell.accessoryType = appearance == values[indexPath.row] ? .checkmark : .none; cell.selectionStyle = .default
            cell.accessibilityIdentifier = "academy.native.settings.appearance.\(values[indexPath.row])"
            return cell
        case 2:
            let cell = workspaceCell(title: ["Export Academy backup", "Restore from Files", "Export previous restore copy"][indexPath.row],
                                     symbol: ["square.and.arrow.up", "square.and.arrow.down", "clock.arrow.circlepath"][indexPath.row])
            cell.accessibilityIdentifier = ["academy.native.settings.backup.export", "academy.native.settings.backup.restore", "academy.native.settings.backup.recovery"][indexPath.row]
            return cell
        default:
            if indexPath.row == 1 {
                let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? ""
                let build = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? ""
                let cell = workspaceCell(title: "MBANI Academy \(version) (\(build))", detail: "Native iPhone and iPad app", symbol: "iphone", disclosure: false)
                cell.accessibilityIdentifier = "academy.native.settings.version"
                return cell
            }
            return workspaceCell(title: "Local learner storage", detail: "\(workspaceText(storage["notes"])) notes · \(workspaceText(storage["workspace_files"])) evidence files\nExport a backup to keep another copy.", symbol: "internaldrive", disclosure: false)
        }
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        switch indexPath.section {
        case 0: editName()
        case 1:
            let selected = ["system", "light", "dark"][indexPath.row]
            AcademyNativeRuntime.shared.request(path: "/api/settings", method: "POST", body: ["theme": selected]) { [weak self] result in
                switch result {
                case .failure(let error): self?.academyError(error)
                case .success(let data):
                    self?.settings = data; UserDefaults.standard.set(selected, forKey: "nativeAppearance")
                    NotificationCenter.default.post(name: Notification.Name("academyAppearanceChanged"), object: nil)
                    self?.tableView.reloadData()
                }
            }
        case 2:
            if indexPath.row == 0 { workspaceShare(path: "/api/backup", filename: "mbani-academy-backup.zip") }
            else if indexPath.row == 2 { workspaceShare(path: "/api/backup/recovery", filename: "mbani-academy-before-restore.zip") }
            else {
                guard !importing else { return }
                let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.zip, .data], asCopy: true)
                picker.delegate = self; picker.allowsMultipleSelection = false
                present(picker, animated: true)
            }
        default: break
        }
    }
    private func editName() {
        let alert = UIAlertController(title: "Your display name", message: "This name is saved in your learner profile on this device.", preferredStyle: .alert)
        alert.addTextField { field in field.text = workspaceText(self.settings["profile_name"]); field.textContentType = .name; field.autocapitalizationType = .words }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel))
        alert.addAction(UIAlertAction(title: "Save", style: .default) { [weak self, weak alert] _ in
            let name = alert?.textFields?.first?.text ?? ""
            AcademyNativeRuntime.shared.request(path: "/api/settings", method: "POST", body: ["profile_name": name]) { result in
                switch result { case .failure(let error): self?.academyError(error); case .success(let data): self?.settings = data; self?.tableView.reloadData() }
            }
        })
        present(alert, animated: true)
    }
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        guard let url = urls.first, !importing else { return }
        let access = url.startAccessingSecurityScopedResource()
        defer { if access { url.stopAccessingSecurityScopedResource() } }
        do {
            let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
            guard size > 0, size <= 12 * 1024 * 1024 else {
                academyMessage(title: "Choose a smaller backup", text: "Choose an Academy backup ZIP of 12 MiB or less. Current progress has not changed."); return
            }
            let data = try Data(contentsOf: url, options: .mappedIfSafe)
            guard data.count <= 12 * 1024 * 1024 else { return }
            let alert = UIAlertController(title: "Restore this backup?", message: "This replaces the active learner progress, notes and evidence on this device. The backup is validated first, and a recovery copy of your current records is kept. It does not merge progress.", preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Cancel", style: .cancel))
            alert.addAction(UIAlertAction(title: "Restore", style: .destructive) { [weak self] _ in self?.restore(data) })
            // Document picker dismissal is owned by UIKit before its delegate returns.
            DispatchQueue.main.async { [weak self] in self?.present(alert, animated: true) }
        } catch { academyError(error) }
    }
    private func restore(_ data: Data) {
        guard !importing else { return }
        importing = true; tableView.isUserInteractionEnabled = false
        AcademyNativeRuntime.shared.request(path: "/api/backup/restore", method: "POST", body: ["confirm": true, "data": data.base64EncodedString()]) { [weak self] result in
            guard let self = self else { return }
            self.importing = false; self.tableView.isUserInteractionEnabled = true
            switch result {
            case .failure(let error): self.academyError(error)
            case .success(let data):
                NotificationCenter.default.post(name: Notification.Name("academyProgressChanged"), object: nil)
                self.loadStorage()
                self.academyMessage(title: "Backup restored", text: workspaceText(data["message"]))
            }
        }
    }
}

private final class AcademyNativeProgressController: UITableViewController {
    private var dashboard = [String: Any]()
    private var skills = [[String: Any]]()
    init() { super.init(style: .insetGrouped); title = "Progress" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() { super.viewDidLoad(); tableView.accessibilityIdentifier = "academy.native.progress"; tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 80 }
    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        AcademyNativeRuntime.shared.request(path: "/api/dashboard") { [weak self] result in
            if case .success(let data) = result { self?.dashboard = data; self?.tableView.reloadData() }
            if case .failure(let error) = result { self?.academyError(error) }
        }
        AcademyNativeRuntime.shared.request(path: "/api/mastery") { [weak self] result in
            if case .success(let data) = result { self?.skills = data["items"] as? [[String: Any]] ?? []; self?.tableView.reloadData() }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { 2 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { section == 0 ? 1 : max(skills.count, 1) }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { section == 0 ? "Recorded learning" : "Mastery evidence" }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        section == 1 ? "Mastery uses recorded graded attempts. Strong status also requires independent tasks and a later successful review. Reading a screen alone does not establish mastery." : nil
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        if indexPath.section == 0 { return workspaceCell(title: "\(workspaceText(dashboard["completed_lessons"])) / \(workspaceText(dashboard["total_lessons"])) lessons", detail: "\(workspaceText(dashboard["progress_percent"]))% recorded complete", symbol: "checkmark.circle", disclosure: false) }
        guard !skills.isEmpty else { return workspaceCell(title: "No mastery evidence yet", detail: "Complete graded practice to build your evidence record.", disclosure: false) }
        let item = skills[indexPath.row]
        return workspaceCell(title: workspaceText(item["skill_id"]), detail: "\(workspaceText(item["band"])) · \(workspaceText(item["score"]))%\n\(workspaceText(item["evidence_count"])) evidence items · \(workspaceText(item["independent_tasks"])) independent tasks", disclosure: false)
    }
}

private final class AcademyNativeWorkListController: UITableViewController {
    private let kind: String
    private var items = [[String: Any]]()
    init(kind: String) { self.kind = kind; super.init(style: .insetGrouped); title = kind == "projects" ? "Projects" : "Assessments" }
    required init?(coder: NSCoder) { fatalError("Use init(kind:)") }
    override func viewDidLoad() { super.viewDidLoad(); tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 90; tableView.accessibilityIdentifier = "academy.native.\(kind)" }
    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        AcademyNativeRuntime.shared.request(path: "/api/\(kind)") { [weak self] result in
            guard let self = self else { return }
            switch result { case .failure(let error): self.academyError(error); case .success(let data): self.items = data["items"] as? [[String: Any]] ?? []; self.tableView.reloadData() }
        }
    }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { max(items.count, 1) }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? { "Detailed evidence submissions and checkpoint forms open in the retained document workspace. Your existing requirements, attempts and records are preserved." }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        guard !items.isEmpty else { return workspaceCell(title: "No items available", disclosure: false) }
        let item = items[indexPath.row]
        let locked = item["locked"] as? Bool ?? false
        let detail = kind == "projects" ? workspaceText(item["status"]).replacingOccurrences(of: "_", with: " ") : "Best score: \(workspaceText(item["best_score"]).isEmpty ? "No attempt" : workspaceText(item["best_score"]) + "%")"
        return workspaceCell(title: workspaceText(item["title"]), detail: locked ? "Prerequisite lessons required" : detail, symbol: locked ? "lock" : nil)
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true); guard !items.isEmpty else { return }
        let item = items[indexPath.row]
        let route = kind == "projects" ? "project" : "assessment"
        let controller = AcademyViewController(initialRoute: "#\(route)/\(workspaceComponent(workspaceText(item["id"])))")
        controller.title = kind == "projects" ? "Project workspace" : "Assessment workspace"
        navigationController?.pushViewController(controller, animated: true)
    }
}

private final class AcademyNativeResourcesController: UITableViewController {
    private var datasets = [[String: Any]]()
    init() { super.init(style: .insetGrouped); title = "Resources" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad(); tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 80
        tableView.accessibilityIdentifier = "academy.native.resources"
        AcademyNativeRuntime.shared.request(path: "/api/datasets") { [weak self] result in
            switch result { case .failure(let error): self?.academyError(error); case .success(let data): self?.datasets = data["items"] as? [[String: Any]] ?? []; self?.tableView.reloadData() }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { 2 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { section == 0 ? max(datasets.count, 1) : 2 }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { section == 0 ? "Bundled datasets" : "Notebook for a computer" }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? { section == 1 ? "The export includes a Jupyter notebook, its CSV and provenance. Jupyter runs on a computer; the Academy's built-in practice runs on this device." : nil }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        if indexPath.section == 1 { return workspaceCell(title: indexPath.row == 0 ? "Create saved starter notebook" : "Export notebook template and data", symbol: indexPath.row == 0 ? "doc.badge.plus" : "square.and.arrow.up") }
        guard !datasets.isEmpty else { return workspaceCell(title: "No bundled datasets", disclosure: false) }
        let item = datasets[indexPath.row]
        return workspaceCell(title: workspaceText(item["title"]), detail: workspaceText(item["description"]), symbol: "tablecells")
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if indexPath.section == 0 {
            guard !datasets.isEmpty else { return }
            navigationController?.pushViewController(AcademyNativeDatasetController(item: datasets[indexPath.row]), animated: true)
        } else if indexPath.row == 1 { workspaceShare(path: "/api/notebook-template", filename: "mbani-starter-notebook.zip") }
        else {
            AcademyNativeRuntime.shared.request(path: "/api/jupyter/notebooks/starter-sales-analysis", method: "POST") { [weak self] result in
                guard let self = self else { return }
                switch result {
                case .failure(let error): self.academyError(error)
                case .success(let data):
                    let path = workspaceText(data["download_url"])
                    if !path.isEmpty { self.workspaceShare(path: path, filename: "mbani-starter-notebook.zip") }
                    else { self.academyMessage(title: "Starter notebook", text: workspaceText(data["message"])) }
                }
            }
        }
    }
}

private final class AcademyNativeDatasetController: UITableViewController {
    private var item: [String: Any]
    private var schema = [[String: Any]]()
    private var preview = [[String: Any]]()
    init(item: [String: Any]) { self.item = item; super.init(style: .insetGrouped); title = workspaceText(item["title"]) }
    required init?(coder: NSCoder) { fatalError("Use init(item:)") }
    override func viewDidLoad() {
        super.viewDidLoad(); tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 90
        AcademyNativeRuntime.shared.request(path: "/api/datasets/\(workspaceComponent(workspaceText(item["id"])))") { [weak self] result in
            guard let self = self else { return }
            switch result {
            case .failure(let error): self.academyError(error)
            case .success(let data): self.item = data; self.schema = data["schema"] as? [[String: Any]] ?? []; self.preview = data["preview"] as? [[String: Any]] ?? []; self.tableView.reloadData()
            }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { 4 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { [1, schema.count, preview.count, 1][section] }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { ["Dataset", "Data dictionary", "Local preview", "Provenance and notes"][section] }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        switch indexPath.section {
        case 0: return workspaceCell(title: workspaceText(item["title"]), detail: workspaceText(item["description"]) + "\n" + workspaceText(item["license"]), disclosure: false)
        case 1:
            let column = schema[indexPath.row]
            return workspaceCell(title: workspaceText(column["name"]) + " · " + workspaceText(column["type"]), detail: workspaceText(column["description"]), disclosure: false)
        case 2:
            let row = preview[indexPath.row]
            let values = schema.map { workspaceText($0["name"]) + ": " + workspaceText(row[workspaceText($0["name"])]) }.joined(separator: "\n")
            return workspaceCell(title: "Row \(indexPath.row + 1)", detail: values, disclosure: false)
        default: return workspaceCell(title: "Dataset notes", detail: workspaceText(item["readme"]), disclosure: false)
        }
    }
}

private final class AcademyNativeCertificatesController: UITableViewController {
    private var courses = [[String: Any]]()
    private var issued = [[String: Any]]()
    private var academy = [String: Any]()
    init() { super.init(style: .insetGrouped); title = "Certificates" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() { super.viewDidLoad(); tableView.accessibilityIdentifier = "academy.native.certificates"; tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 100; load() }
    private func load() {
        AcademyNativeRuntime.shared.request(path: "/api/certificates") { [weak self] result in
            guard let self = self else { return }
            switch result {
            case .failure(let error): self.academyError(error)
            case .success(let data):
                self.courses = (data["paths"] as? [[String: Any]] ?? []) + (data["courses"] as? [[String: Any]] ?? [])
                self.issued = data["issued"] as? [[String: Any]] ?? []; self.academy = data["academy"] as? [String: Any] ?? [:]; self.tableView.reloadData()
            }
        }
    }
    override func numberOfSections(in tableView: UITableView) -> Int { 4 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { [1, max(issued.count, 1), courses.count + 1, 1][section] }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { ["Creator record", "Earned certificates", "Completion requirements", "Certificate documents"][section] }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? { section == 3 ? "Protected MBANI certificate artwork is rendered in the document viewer and exported with the native PDF share sheet. Completion requirements and recorded evidence are unchanged." : nil }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        if indexPath.section == 0 {
            let cell = workspaceCell(title: "Merveille Okouya Mbani", detail: "Open creator certificate", symbol: "doc.richtext")
            cell.accessibilityIdentifier = "academy.native.certificates.creator"; return cell
        }
        if indexPath.section == 1 {
            guard !issued.isEmpty else { return workspaceCell(title: "No completion certificates issued", detail: "Complete the recorded course requirements to earn your award.", disclosure: false) }
            let record = issued[indexPath.row]["certificate"] as? [String: Any] ?? [:]
            return workspaceCell(title: workspaceText(record["title"]), detail: workspaceText(record["learner_name"]), symbol: "rosette")
        }
        if indexPath.section == 3 { return workspaceCell(title: "All records and detailed requirements", detail: "Open the certificate document workspace", symbol: "doc.text") }
        let item = indexPath.row < courses.count ? courses[indexPath.row] : academy
        let eligible = item["eligible"] as? Bool ?? false
        let detail = workspaceText(item["kind"]) == "academy" ? "\(workspaceText(item["paths_completed"])) / \(workspaceText(item["paths_total"])) Academy courses meet their requirements" : "\(workspaceText(item["lessons_completed"])) / \(workspaceText(item["lessons_total"])) lessons · \(workspaceText(item["exercises_completed"])) / \(workspaceText(item["exercises_total"])) required exercises"
        return workspaceCell(title: workspaceText(item["title"]), detail: (eligible ? "Ready to issue\n" : "In progress\n") + detail, symbol: eligible ? "checkmark.seal" : "seal")
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if indexPath.section == 0 { openDocument("/api/creator-certificate"); return }
        if indexPath.section == 3 { openDocument("#certificates"); return }
        if indexPath.section == 1 {
            guard !issued.isEmpty else { return }
            let record = issued[indexPath.row]["certificate"] as? [String: Any] ?? [:]
            openDocument("/api/certificates/\(workspaceComponent(workspaceText(record["id"])))/print"); return
        }
        let item = indexPath.row < courses.count ? courses[indexPath.row] : academy
        let eligible = item["eligible"] as? Bool ?? false
        let alert = UIAlertController(title: workspaceText(item["title"]), message: eligible ? "The recorded completion requirements are met. Enter your name exactly as it should appear on the permanent certificate record." : "This certificate has remaining completion requirements. Your lesson and practice records are retained.", preferredStyle: .alert)
        if eligible {
            alert.addTextField { $0.placeholder = "Learner name"; $0.textContentType = .name; $0.autocapitalizationType = .words }
            alert.addAction(UIAlertAction(title: "Issue certificate", style: .default) { [weak self, weak alert] _ in
                AcademyNativeRuntime.shared.request(path: "/api/certificates", method: "POST", body: ["scope_key": workspaceText(item["scope_key"]), "learner_name": alert?.textFields?.first?.text ?? ""]) { result in
                    switch result {
                    case .failure(let error): self?.academyError(error)
                    case .success(let data):
                        self?.load()
                        let record = data["certificate"] as? [String: Any] ?? [:]
                        self?.openDocument("/api/certificates/\(workspaceComponent(workspaceText(record["id"])))/print")
                    }
                }
            })
        } else {
            alert.addAction(UIAlertAction(title: "View detailed requirements", style: .default) { [weak self] _ in self?.openDocument("#certificates") })
        }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel)); present(alert, animated: true)
    }
    private func openDocument(_ route: String) {
        let controller = AcademyViewController(initialRoute: route); controller.title = "Certificate document"
        navigationController?.pushViewController(controller, animated: true)
    }
}

private final class AcademyNativeSearchController: UITableViewController, UISearchResultsUpdating {
    private let search = UISearchController(searchResultsController: nil)
    private var items = [[String: Any]]()
    private var generation = 0
    init() { super.init(style: .insetGrouped); title = "Search" }
    required init?(coder: NSCoder) { fatalError("Use init()") }
    override func viewDidLoad() {
        super.viewDidLoad(); tableView.rowHeight = UITableView.automaticDimension; tableView.estimatedRowHeight = 90
        tableView.accessibilityIdentifier = "academy.native.search"
        search.searchResultsUpdater = self; search.obscuresBackgroundDuringPresentation = false
        search.searchBar.placeholder = "Search the offline Academy"; navigationItem.searchController = search
        navigationItem.hidesSearchBarWhenScrolling = false; definesPresentationContext = true
    }
    func updateSearchResults(for searchController: UISearchController) {
        generation += 1; let requested = generation
        let text = String((searchController.searchBar.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines).prefix(100))
        if text.isEmpty { items = []; tableView.reloadData(); return }
        let encoded = text.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed.subtracting(CharacterSet(charactersIn: "+&=#?"))) ?? ""
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self = self, self.generation == requested else { return }
            AcademyNativeRuntime.shared.request(path: "/api/search?q=\(encoded)") { [weak self] result in
                guard let self = self, self.generation == requested else { return }
                if case .success(let data) = result { self.items = data["items"] as? [[String: Any]] ?? []; self.tableView.reloadData() }
                if case .failure(let error) = result { self.academyError(error) }
            }
        }
    }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { max(items.count, 1) }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        guard !items.isEmpty else { return workspaceCell(title: "Search your Academy", detail: "Find lessons, exercises, projects, datasets and saved notes without internet.", disclosure: false) }
        let item = items[indexPath.row]
        let snippet = workspaceText(item["snippet"]).replacingOccurrences(of: "<mark>", with: "").replacingOccurrences(of: "</mark>", with: "")
        return workspaceCell(title: workspaceText(item["title"]), detail: workspaceText(item["kind"]).capitalized + "\n" + snippet)
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true); guard !items.isEmpty else { return }
        let item = items[indexPath.row], kind = workspaceText(items[indexPath.row]["kind"])
        let identifier = workspaceText(item["reference_id"])
        if kind == "lesson" { navigationController?.pushViewController(AcademyNativeLessonController(lessonID: identifier), animated: true) }
        else if kind == "note" {
            AcademyNativeRuntime.shared.request(path: "/api/notes") { [weak self] result in
                if case .success(let data) = result, let note = (data["items"] as? [[String: Any]])?.first(where: { workspaceText($0["id"]) == identifier }) {
                    self?.navigationController?.pushViewController(AcademyNativeNoteEditor(note: note), animated: true)
                } else if case .failure(let error) = result { self?.academyError(error) }
            }
        } else {
            let route = ["exercise", "project", "dataset", "assessment"].contains(kind) ? "#\(kind)/\(workspaceComponent(identifier))" : "#search"
            navigationController?.pushViewController(AcademyViewController(initialRoute: route), animated: true)
        }
    }
}
