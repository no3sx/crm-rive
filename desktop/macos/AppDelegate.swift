import Cocoa
import WebKit

/// Réglages écrits dans Info.plist par desktop/build_app.sh.
struct Settings {
    let root: URL
    let port: Int

    static func fromBundle() -> Settings? {
        let info = Bundle.main.infoDictionary ?? [:]
        guard let path = info["CRMRiveRoot"] as? String, !path.isEmpty,
              let port = info["CRMRivePort"] as? Int else { return nil }
        return Settings(root: URL(fileURLWithPath: path, isDirectory: true), port: port)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    private var window: NSWindow!
    private var webView: WKWebView!
    private let browser = Browser()
    private var server: Server?
    private var isReady = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.mainMenu = MainMenu.make()
        makeWindow()
        guard let settings = Settings.fromBundle() else {
            showStatus("Application mal installée : relance « make app » dans le dossier du projet.", isError: true)
            return
        }
        let server = Server(root: settings.root, port: settings.port)
        self.server = server
        server.onStep = { [weak self] step in self?.showStatus(step) }
        server.start { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let url):
                self.isReady = true
                self.webView.load(URLRequest(url: url))
            case .failure(let error):
                self.showStatus(error.message, isError: true)
            }
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func applicationWillTerminate(_ notification: Notification) { server?.stop() }

    private func makeWindow() {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .default()  // garde la connexion d'un lancement à l'autre
        webView = WKWebView(frame: .zero, configuration: configuration)
        webView.uiDelegate = browser
        webView.navigationDelegate = browser
        webView.allowsBackForwardNavigationGestures = true
        webView.setValue(false, forKey: "drawsBackground")
        showStatus("Démarrage…")

        window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 1180, height: 820),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered, defer: false)
        window.title = "CRM Rive"
        window.backgroundColor = NSColor(srgbRed: 0x16 / 255, green: 0x16 / 255, blue: 0x16 / 255, alpha: 1)
        window.minSize = NSSize(width: 380, height: 560)
        window.contentView = webView
        window.center()
        window.setFrameAutosaveName("CRMRiveFenetre")
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func showStatus(_ status: String, isError: Bool = false) {
        guard !isReady else { return }
        webView.loadHTMLString(LoadingPage.html(status: status, isError: isError), baseURL: nil)
    }

    // Menu Présentation : taille du texte.
    @objc func zoomIn(_ sender: Any?) { webView.pageZoom = min(webView.pageZoom + 0.1, 3) }
    @objc func zoomOut(_ sender: Any?) { webView.pageZoom = max(webView.pageZoom - 0.1, 0.5) }
    @objc func actualSize(_ sender: Any?) { webView.pageZoom = 1 }
}
