import Foundation
import UIKit

/// One interpreter and one serial queue for native screens and document tools.
/// The bundle identifier and Application Support path match the previous IPA.
final class AcademyNativeRuntime {
    static let shared = AcademyNativeRuntime()
    private let engine = AcademyPythonEngine()
    private let queue = DispatchQueue(label: "com.mbani.academy.runtime", qos: .userInitiated)
    private var prepared = false
    private init() {}

    private func prepare() throws {
        if prepared { return }
        let manager = FileManager.default
        let support = try manager.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                      appropriateFor: nil, create: true)
        let data = support.appendingPathComponent("MBANIAcademy", isDirectory: true)
        try manager.createDirectory(at: data, withIntermediateDirectories: true,
            attributes: [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
        guard let resources = Bundle.main.resourceURL?.appendingPathComponent("app", isDirectory: true) else {
            throw failure("The bundled lessons could not be found.")
        }
        try engine.prepare(resourceRoot: resources.path, dataRoot: data.path)
        prepared = true
    }

    func start(completion: @escaping (Result<Void, Error>) -> Void) {
        queue.async {
            do { try self.prepare(); DispatchQueue.main.async { completion(.success(())) } }
            catch { DispatchQueue.main.async { completion(.failure(error)) } }
        }
    }

    func dispatch(_ payload: [String: Any], completion: @escaping (Result<[String: Any], Error>) -> Void) {
        queue.async {
            do {
                try self.prepare()
                let encoded = try JSONSerialization.data(withJSONObject: payload)
                guard encoded.count <= 24 * 1024 * 1024, let input = String(data: encoded, encoding: .utf8) else {
                    throw self.failure("This request is too large. Your saved work is unchanged.")
                }
                let output = try self.engine.dispatch(json: input)
                guard let bytes = output.data(using: .utf8),
                      let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any] else {
                    throw self.failure("The local learning engine returned an invalid response.")
                }
                DispatchQueue.main.async { completion(.success(value)) }
            } catch { DispatchQueue.main.async { completion(.failure(error)) } }
        }
    }

    func request(path: String, method: String = "GET", body: [String: Any]? = nil,
                 completion: @escaping (Result<[String: Any], Error>) -> Void) {
        do {
            let data = try body.map { try JSONSerialization.data(withJSONObject: $0) } ?? Data()
            dispatch(["path": path, "method": method, "bodyBase64": data.base64EncodedString()]) { result in
                completion(Result {
                    let envelope = try result.get()
                    let bytes = Data(base64Encoded: envelope["bodyBase64"] as? String ?? "") ?? Data()
                    let value = try JSONSerialization.jsonObject(with: bytes)
                    let object = value as? [String: Any] ?? ["items": value]
                    guard (200..<300).contains(envelope["status"] as? Int ?? 500) else {
                        throw self.failure(object["error"] as? String ?? object["message"] as? String ?? "The request could not be completed.")
                    }
                    return object
                })
            }
        } catch { completion(.failure(error)) }
    }

    func download(path: String, completion: @escaping (Result<(Data, [String: String]), Error>) -> Void) {
        dispatch(["path": path, "method": "GET", "bodyBase64": ""]) { result in
            completion(Result {
                let envelope = try result.get()
                guard let data = Data(base64Encoded: envelope["bodyBase64"] as? String ?? "") else {
                    throw self.failure("The local file could not be read.")
                }
                guard (200..<300).contains(envelope["status"] as? Int ?? 500) else {
                    let message = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any]
                    throw self.failure(message?["error"] as? String ?? "The local file is unavailable.")
                }
                return (data, envelope["headers"] as? [String: String] ?? [:])
            })
        }
    }

    private func failure(_ message: String) -> NSError {
        NSError(domain: "com.mbani.academy", code: 1, userInfo: [NSLocalizedDescriptionKey: message])
    }
}

extension UIViewController {
    func academyError(_ error: Error) { academyMessage(title: "MBANI Academy", text: error.localizedDescription) }
    func academyMessage(title: String, text: String) {
        guard presentedViewController == nil else { return }
        let alert = UIAlertController(title: title, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }
}
