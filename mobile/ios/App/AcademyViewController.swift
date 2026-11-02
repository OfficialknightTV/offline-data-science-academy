import UIKit
import WebKit
import SafariServices

final class AcademyViewController: UIViewController, WKURLSchemeHandler,
                                    WKScriptMessageHandlerWithReply, WKNavigationDelegate, WKUIDelegate {
    private let engine = AcademyPythonEngine()
    private let runtimeQueue = DispatchQueue(label: "com.mbani.academy.runtime", qos: .userInitiated)
    private var webView: WKWebView!
    private let status = UILabel()
    private let spinner = UIActivityIndicatorView(style: .large)
    private var schemeTasks = Set<ObjectIdentifier>()
    private var exportPending = false
    private let home = URL(string: "academy://localhost/")!
    private let background = UIColor(red: 16/255, green: 18/255, blue: 21/255, alpha: 1)

    override func viewDidLoad() {
        super.viewDidLoad()
        overrideUserInterfaceStyle = .dark
        view.backgroundColor = background
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .default()
        configuration.setURLSchemeHandler(self, forURLScheme: "academy")
        configuration.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "academy")
        webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.isOpaque = false
        webView.backgroundColor = background
        webView.scrollView.backgroundColor = background
        webView.allowsBackForwardNavigationGestures = true
        webView.translatesAutoresizingMaskIntoConstraints = false
        webView.isHidden = true
        view.addSubview(webView)
        NSLayoutConstraint.activate([
            webView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            webView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            webView.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor)
        ])
        status.text = "Opening MBANI Academy…\nYour lessons and progress stay on this device."
        status.textColor = .lightGray
        status.textAlignment = .center
        status.numberOfLines = 0
        status.font = .preferredFont(forTextStyle: .body)
        status.adjustsFontForContentSizeCategory = true
        let stack = UIStackView(arrangedSubviews: [spinner, status])
        stack.axis = .vertical
        stack.spacing = 24
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            stack.widthAnchor.constraint(lessThanOrEqualTo: view.widthAnchor, multiplier: 0.85)
        ])
        spinner.color = .lightGray
        spinner.startAnimating()
        startRuntime()
    }

    private func startRuntime() {
        do {
            let manager = FileManager.default
            let support = try manager.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                          appropriateFor: nil, create: true)
            let dataRoot = support.appendingPathComponent("MBANIAcademy", isDirectory: true)
            try manager.createDirectory(at: dataRoot, withIntermediateDirectories: true,
                attributes: [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
            guard let resources = Bundle.main.resourceURL?.appendingPathComponent("app", isDirectory: true) else {
                throw appError("The bundled lessons could not be found.")
            }
            runtimeQueue.async { [weak self] in
                guard let self = self else { return }
                do {
                    try self.engine.prepare(resourceRoot: resources.path, dataRoot: dataRoot.path)
                    DispatchQueue.main.async { self.webView.load(URLRequest(url: self.home)) }
                } catch { DispatchQueue.main.async { self.showStartupError(error) } }
            }
        } catch { showStartupError(error) }
    }

    private func appError(_ text: String) -> NSError {
        NSError(domain: "com.mbani.academy", code: 1, userInfo: [NSLocalizedDescriptionKey: text])
    }

    private func showStartupError(_ error: Error) {
        spinner.stopAnimating()
        status.text = "MBANI Academy could not open.\n\(error.localizedDescription)\nClose and reopen the app to try again. Your saved progress is retained."
    }

    private func isLocal(_ url: URL) -> Bool {
        url.scheme == "academy" && url.host == "localhost" && url.port == nil &&
        url.user == nil && url.password == nil
    }

    private func path(_ url: URL) -> String {
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)!
        components.scheme = nil
        components.host = nil
        components.fragment = nil
        return components.string ?? "/"
    }

    private func request(_ payload: [String: Any], completion: @escaping (Result<[String: Any], Error>) -> Void) {
        runtimeQueue.async { [weak self] in
            guard let self = self else { return }
            do {
                let data = try JSONSerialization.data(withJSONObject: payload)
                guard data.count <= 24 * 1024 * 1024, let json = String(data: data, encoding: .utf8) else {
                    throw self.appError("This request is too large. Use a smaller Academy backup or evidence file.")
                }
                let result = try self.engine.dispatch(json: json)
                guard let bytes = result.data(using: .utf8),
                      let response = try JSONSerialization.jsonObject(with: bytes) as? [String: Any] else {
                    throw self.appError("The local learning engine returned an invalid response.")
                }
                DispatchQueue.main.async { completion(.success(response)) }
            } catch { DispatchQueue.main.async { completion(.failure(error)) } }
        }
    }

    func webView(_ webView: WKWebView, start urlSchemeTask: WKURLSchemeTask) {
        guard let url = urlSchemeTask.request.url, isLocal(url),
              ["GET", "HEAD"].contains(urlSchemeTask.request.httpMethod ?? "GET") else {
            urlSchemeTask.didFailWithError(appError("Only bundled Academy pages can be opened here."))
            return
        }
        let identifier = ObjectIdentifier(urlSchemeTask)
        schemeTasks.insert(identifier)
        request(["path": path(url), "method": urlSchemeTask.request.httpMethod ?? "GET", "bodyBase64": ""]) {
            [weak self] result in
            guard let self = self, self.schemeTasks.remove(identifier) != nil else { return }
            switch result {
            case .success(let envelope):
                let headers = envelope["headers"] as? [String: String] ?? [:]
                guard let bytes = Data(base64Encoded: envelope["bodyBase64"] as? String ?? ""),
                      let response = HTTPURLResponse(url: url, statusCode: envelope["status"] as? Int ?? 500,
                                                     httpVersion: "HTTP/1.1", headerFields: headers) else {
                    urlSchemeTask.didFailWithError(self.appError("Invalid bundled document response."))
                    return
                }
                urlSchemeTask.didReceive(response)
                urlSchemeTask.didReceive(bytes)
                urlSchemeTask.didFinish()
            case .failure(let error): urlSchemeTask.didFailWithError(error)
            }
        }
    }

    func webView(_ webView: WKWebView, stop urlSchemeTask: WKURLSchemeTask) {
        schemeTasks.remove(ObjectIdentifier(urlSchemeTask))
    }

    func userContentController(_ userContentController: WKUserContentController,
                               didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        let origin = message.frameInfo.securityOrigin
        guard message.frameInfo.isMainFrame, origin.protocol == "academy", origin.host == "localhost",
              let source = message.frameInfo.request.url, isLocal(source),
              let payload = message.body as? [String: Any] else {
            replyHandler(nil, "Only the bundled Academy page can use the learning engine.")
            return
        }
        switch payload["action"] as? String {
        case "request":
            request(payload) { result in
                switch result {
                case .success(let response): replyHandler(response, nil)
                case .failure(let error): replyHandler(nil, error.localizedDescription)
                }
            }
        case "download":
            guard let relative = payload["path"] as? String, relative.hasPrefix("/"), !relative.hasPrefix("//"),
                  let url = URL(string: relative, relativeTo: home)?.absoluteURL, isLocal(url) else {
                replyHandler(nil, "Choose a local Academy file.")
                return
            }
            guard !exportPending, presentedViewController == nil else {
                replyHandler(nil, "Finish the open share or document window, then export this file again.")
                return
            }
            download(url: url, suggestedName: payload["filename"] as? String)
            replyHandler(["ok": true], nil)
        case "share":
            guard let encoded = payload["dataBase64"] as? String, encoded.count <= 24 * 1024 * 1024,
                  let data = Data(base64Encoded: encoded) else {
                replyHandler(nil, "This file is invalid or too large to share.")
                return
            }
            do {
                try share(data: data, name: payload["filename"] as? String ?? "MBANI-export.txt")
                replyHandler(["ok": true], nil)
            } catch { replyHandler(nil, error.localizedDescription) }
        case "copy":
            guard let text = payload["text"] as? String, text.utf8.count <= 1_000_000 else {
                replyHandler(nil, "This text is too large to copy.")
                return
            }
            UIPasteboard.general.string = text
            replyHandler(["ok": true], nil)
        default: replyHandler(nil, "Unknown Academy action.")
        }
    }

    private func download(url: URL, suggestedName: String? = nil) {
        guard !exportPending, presentedViewController == nil else { return }
        exportPending = true
        request(["path": path(url), "method": "GET", "bodyBase64": ""]) { [weak self] result in
            guard let self = self else { return }
            defer { self.exportPending = false }
            do {
                let response = try result.get()
                guard (200..<300).contains(response["status"] as? Int ?? 500),
                      let data = Data(base64Encoded: response["bodyBase64"] as? String ?? "") else {
                    throw self.appError("The Academy file could not be exported. Return to the page and try again.")
                }
                let headers = response["headers"] as? [String: String] ?? [:]
                let disposition = headers.first { $0.key.lowercased() == "content-disposition" }?.value ?? ""
                let filename = disposition.components(separatedBy: "filename=").dropFirst().first?
                    .components(separatedBy: ";").first?.trimmingCharacters(in: CharacterSet(charactersIn: "\" "))
                try self.share(data: data, name: filename ?? suggestedName ?? url.lastPathComponent)
            } catch { self.alert(error.localizedDescription) }
        }
    }

    private func share(data: Data, name: String) throws {
        guard presentedViewController == nil else {
            throw appError("Finish the open share or document window, then export this file again.")
        }
        let filename = URL(fileURLWithPath: name).lastPathComponent
            .replacingOccurrences(of: ":", with: "-").replacingOccurrences(of: "\\", with: "-")
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("MBANI-Exports/\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let url = directory.appendingPathComponent(filename.isEmpty ? "MBANI-export" : filename)
        try data.write(to: url, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        let sheet = UIActivityViewController(activityItems: [url], applicationActivities: nil)
        sheet.popoverPresentationController?.sourceView = view
        sheet.popoverPresentationController?.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 1, height: 1)
        sheet.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: directory) }
        present(sheet, animated: true)
    }

    private func alert(_ text: String) {
        guard presentedViewController == nil else { return }
        let alert = UIAlertController(title: "MBANI Academy", message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        if isLocal(url) {
            if navigationAction.targetFrame == nil {
                decisionHandler(.cancel)
                openDocumentOrDownload(url)
            } else { decisionHandler(.allow) }
        } else if navigationAction.targetFrame?.isMainFrame == false, url.scheme == "https" {
            // Optional reference videos may use external frames; frames have no native bridge access.
            decisionHandler(.allow)
        } else if ["https", "http"].contains(url.scheme ?? "") {
            decisionHandler(.cancel)
            present(SFSafariViewController(url: url), animated: true)
        } else { decisionHandler(.cancel) }
    }

    private func openDocumentOrDownload(_ url: URL) {
        guard presentedViewController == nil, !exportPending else { return }
        exportPending = true
        request(["path": path(url), "method": "GET", "bodyBase64": ""]) { [weak self] result in
            guard let self = self else { return }
            self.exportPending = false
            do {
                let response = try result.get()
                guard (200..<300).contains(response["status"] as? Int ?? 500) else {
                    throw self.appError("This Academy document is unavailable.")
                }
                let headers = response["headers"] as? [String: String] ?? [:]
                let attachment = headers.contains { $0.key.lowercased() == "content-disposition" &&
                    $0.value.lowercased().contains("attachment") }
                if attachment { self.download(url: url); return }
                guard self.presentedViewController == nil else { return }
                let document = AcademyDocumentController(url: url, schemeHandler: self) { [weak self] destination in
                    self?.webView.load(URLRequest(url: destination))
                }
                self.present(UINavigationController(rootViewController: document), animated: true)
            } catch { self.alert(error.localizedDescription) }
        }
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if let response = navigationResponse.response as? HTTPURLResponse,
           let url = response.url, isLocal(url),
           response.allHeaderFields.contains(where: {
               String(describing: $0.key).lowercased() == "content-disposition" &&
               String(describing: $0.value).lowercased().contains("attachment")
           }) {
            decisionHandler(.cancel)
            download(url: url)
        } else { decisionHandler(.allow) }
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        spinner.stopAnimating()
        status.isHidden = true
        webView.isHidden = false
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code != NSURLErrorCancelled { alert("The page could not open. Your saved progress remains on this device.") }
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let dialog = UIAlertController(title: "MBANI Academy", message: message, preferredStyle: .alert)
        dialog.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(dialog, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let dialog = UIAlertController(title: "MBANI Academy", message: message, preferredStyle: .alert)
        dialog.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in completionHandler(false) })
        dialog.addAction(UIAlertAction(title: "Continue", style: .default) { _ in completionHandler(true) })
        present(dialog, animated: true)
    }
}

/// Certificate/print pages run in a separate viewer without a native message handler.
private final class AcademyDocumentController: UIViewController, WKNavigationDelegate {
    private let url: URL
    private let schemeHandler: WKURLSchemeHandler
    private let navigateToAcademy: (URL) -> Void
    private var webView: WKWebView!

    init(url: URL, schemeHandler: WKURLSchemeHandler, navigateToAcademy: @escaping (URL) -> Void) {
        self.url = url
        self.schemeHandler = schemeHandler
        self.navigateToAcademy = navigateToAcademy
        super.init(nibName: nil, bundle: nil)
    }
    required init?(coder: NSCoder) { fatalError("Use init(url:schemeHandler:)") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "MBANI document"
        overrideUserInterfaceStyle = .dark
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(schemeHandler, forURLScheme: "academy")
        webView = WKWebView(frame: view.bounds, configuration: config)
        webView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        webView.navigationDelegate = self
        view.addSubview(webView)
        navigationItem.leftBarButtonItem = UIBarButtonItem(barButtonSystemItem: .done, target: self, action: #selector(close))
        navigationItem.leftBarButtonItem?.accessibilityIdentifier = "academy.document.done"
        navigationItem.rightBarButtonItem = UIBarButtonItem(barButtonSystemItem: .action, target: self, action: #selector(exportPDF))
        navigationItem.rightBarButtonItem?.accessibilityIdentifier = "academy.exportPDF"
        navigationItem.rightBarButtonItem?.accessibilityLabel = "Export PDF"
        navigationItem.rightBarButtonItem?.isEnabled = false
        webView.load(URLRequest(url: url))
    }
    @objc private func close() { dismiss(animated: true) }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        navigationItem.rightBarButtonItem?.isEnabled = true
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let destination = navigationAction.request.url else { decisionHandler(.cancel); return }
        let local = destination.scheme == "academy" && destination.host == "localhost" &&
            destination.port == nil && destination.user == nil && destination.password == nil
        if local, ["/", "/index.html"].contains(destination.path) {
            decisionHandler(.cancel)
            dismiss(animated: true) { self.navigateToAcademy(destination) }
            return
        }
        decisionHandler(local ? .allow : .cancel)
    }
    @objc private func exportPDF() {
        guard presentedViewController == nil else { return }
        // Use print media and pagination rather than photographing the phone
        // viewport. The certificate template already supplies its print styles.
        let renderer = AcademyCertificateRenderer(portrait: url.path == "/api/creator-certificate")
        renderer.addPrintFormatter(webView.viewPrintFormatter(), startingAtPageAt: 0)
        let pages = renderer.numberOfPages
        guard pages > 0, pages <= 20 else { exportFailed(); return }
        renderer.prepare(forDrawingPages: NSRange(location: 0, length: pages))
        let writer = UIGraphicsPDFRenderer(bounds: renderer.paperRect)
        let data = writer.pdfData { context in
            for page in 0..<pages {
                context.beginPage()
                renderer.drawPage(at: page, in: renderer.paperRect)
            }
        }
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("MBANI-certificate-\(UUID().uuidString).pdf")
        do {
            try data.write(to: file, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
            let sheet = UIActivityViewController(activityItems: [file], applicationActivities: nil)
            sheet.view.accessibilityIdentifier = "academy.exportShareSheet"
            sheet.popoverPresentationController?.barButtonItem = navigationItem.rightBarButtonItem
            sheet.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: file) }
            present(sheet, animated: true)
        } catch { exportFailed() }
    }
    private func exportFailed() {
        let dialog = UIAlertController(title: "Export unavailable", message: "The document could not be saved. Reopen it and try again.", preferredStyle: .alert)
        dialog.addAction(UIAlertAction(title: "OK", style: .default))
        present(dialog, animated: true)
    }
}

private final class AcademyCertificateRenderer: UIPrintPageRenderer {
    private let portrait: Bool

    init(portrait: Bool) {
        self.portrait = portrait
        super.init()
    }

    // Preserve each locked template's A4 paper orientation.
    override var paperRect: CGRect {
        // WebKit rounds millimetre sheet sizes up to whole CSS pixels. Match
        // that grid (96 CSS px / 72 PDF pt) to avoid a blank overflow page.
        let shortEdge = (CGFloat(210) / 25.4 * 96).rounded(.up) * 72 / 96
        let longEdge = (CGFloat(297) / 25.4 * 96).rounded(.up) * 72 / 96
        return portrait ? CGRect(x: 0, y: 0, width: shortEdge, height: longEdge) :
            CGRect(x: 0, y: 0, width: longEdge, height: shortEdge)
    }
    override var printableRect: CGRect { paperRect }
}
