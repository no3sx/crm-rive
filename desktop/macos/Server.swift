import Foundation

struct ServerError: Error {
    let message: String
}

/// Lance desktop/start.sh (Docker, base, migrations, interface, serveur) et attend que l'outil
/// réponde. Le serveur s'arrête avec l'application.
final class Server {
    let root: URL
    let port: Int
    var onStep: ((String) -> Void)?

    private var process: Process?
    private var completion: ((Result<URL, ServerError>) -> Void)?
    private var buffer = Data()
    private let logURL: URL

    init(root: URL, port: Int) {
        self.root = root
        self.port = port
        let logs = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Logs/CRM Rive", isDirectory: true)
        try? FileManager.default.createDirectory(at: logs, withIntermediateDirectories: true)
        logURL = logs.appendingPathComponent("serveur.log")
    }

    private var address: URL { URL(string: "http://127.0.0.1:\(port)/")! }
    private var healthURL: URL { URL(string: "http://127.0.0.1:\(port)/api/health")! }

    func start(completion: @escaping (Result<URL, ServerError>) -> Void) {
        self.completion = completion
        checkHealth { healthy in
            // Déjà en marche (lancement précédent) : rien à démarrer.
            if healthy { self.finish(.success(self.address)) } else { self.launch() }
        }
    }

    func stop() {
        guard let process, process.isRunning else { return }
        process.terminate()
        let deadline = Date().addingTimeInterval(5)
        while process.isRunning && Date() < deadline { usleep(100_000) }
    }

    private func launch() {
        FileManager.default.createFile(atPath: logURL.path, contents: nil)
        let log = try? FileHandle(forWritingTo: logURL)
        let pipe = Pipe()
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/bin/bash")
        process.arguments = [root.appendingPathComponent("desktop/start.sh").path]
        process.currentDirectoryURL = root
        var environment = ProcessInfo.processInfo.environment
        environment["DESKTOP_PORT"] = String(port)
        environment["PYTHONUNBUFFERED"] = "1"
        process.environment = environment
        process.standardOutput = pipe
        process.standardError = pipe
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            if data.isEmpty {
                handle.readabilityHandler = nil
                return
            }
            log?.write(data)
            self?.readSteps(data)
        }
        process.terminationHandler = { [weak self] ended in
            DispatchQueue.main.async {
                guard let self else { return }
                self.finish(.failure(ServerError(message:
                    "L'outil n'a pas pu démarrer (code \(ended.terminationStatus)). "
                    + "Ferme l'application et relance-la. Détails : \(self.logURL.path)")))
            }
        }
        do {
            try process.run()
        } catch {
            finish(.failure(ServerError(message: "Lancement impossible : \(error.localizedDescription)")))
            return
        }
        self.process = process
        poll(remaining: 600)  // 600 × 0,5 s : 5 minutes (premier démarrage de Docker compris)
    }

    /// Les lignes « ÉTAPE … » du script décrivent l'avancement.
    private func readSteps(_ data: Data) {
        buffer.append(data)
        while let newline = buffer.firstIndex(of: 0x0A) {
            let line = String(decoding: buffer[buffer.startIndex..<newline], as: UTF8.self)
            buffer.removeSubrange(buffer.startIndex...newline)
            let prefix = "ÉTAPE "
            if line.hasPrefix(prefix) {
                let step = String(line.dropFirst(prefix.count))
                DispatchQueue.main.async { self.onStep?(step) }
            }
        }
    }

    private func poll(remaining: Int) {
        guard completion != nil else { return }
        guard remaining > 0 else {
            finish(.failure(ServerError(message:
                "L'outil met trop de temps à démarrer. Détails : \(logURL.path)")))
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            self.checkHealth { healthy in
                if healthy { self.finish(.success(self.address)) } else { self.poll(remaining: remaining - 1) }
            }
        }
    }

    private func checkHealth(_ done: @escaping (Bool) -> Void) {
        let request = URLRequest(url: healthURL, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 2)
        URLSession.shared.dataTask(with: request) { _, response, _ in
            let healthy = (response as? HTTPURLResponse)?.statusCode == 200
            DispatchQueue.main.async { done(healthy) }
        }.resume()
    }

    private func finish(_ result: Result<URL, ServerError>) {
        guard let completion else { return }
        self.completion = nil
        completion(result)
    }
}
