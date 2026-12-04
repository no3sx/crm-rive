import Cocoa
import UniformTypeIdentifiers
import WebKit

/// Ce qu'un navigateur fait tout seul et qu'une vue web doit fournir : boîtes de dialogue,
/// choix de photos, téléchargements (CSV, PDF), liens ouverts dans le navigateur.
final class Browser: NSObject, WKUIDelegate, WKNavigationDelegate, WKDownloadDelegate {
    // MARK: Boîtes de dialogue (alert, confirm, prompt)

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let alert = dialog(message, buttons: ["OK"])
        alert.runModal()
        completionHandler()
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let alert = dialog(message, buttons: ["OK", "Annuler"])
        completionHandler(alert.runModal() == .alertFirstButtonReturn)
    }

    func webView(_ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String,
                 defaultText: String?, initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping (String?) -> Void) {
        let alert = dialog(prompt, buttons: ["OK", "Annuler"])
        let field = NSTextField(frame: NSRect(x: 0, y: 0, width: 320, height: 24))
        field.stringValue = defaultText ?? ""
        alert.accessoryView = field
        alert.window.initialFirstResponder = field
        completionHandler(alert.runModal() == .alertFirstButtonReturn ? field.stringValue : nil)
    }

    private func dialog(_ message: String, buttons: [String]) -> NSAlert {
        let alert = NSAlert()
        // Première ligne en titre, le reste en texte (ex. : « Annuler cette vente ? … Motif »).
        let parts = message.split(separator: "\n", maxSplits: 1, omittingEmptySubsequences: false)
        alert.messageText = String(parts[0])
        if parts.count > 1 {
            alert.informativeText = parts[1].trimmingCharacters(in: .whitespacesAndNewlines)
        }
        for title in buttons { alert.addButton(withTitle: title) }
        if buttons.count > 1 { alert.buttons[1].keyEquivalent = "\u{1b}" }  // Échap = Annuler
        return alert
    }

    // MARK: Choix de photos

    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = parameters.allowsMultipleSelection
        panel.allowedContentTypes = [.image]
        panel.begin { response in completionHandler(response == .OK ? panel.urls : nil) }
    }

    // MARK: Liens et téléchargements

    /// Photo ouverte « dans un nouvel onglet » : dans le navigateur par défaut.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url { NSWorkspace.shared.open(url) }
        return nil
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if navigationAction.shouldPerformDownload {
            decisionHandler(.download)
            return
        }
        if let url = navigationAction.request.url, navigationAction.navigationType == .linkActivated,
           let host = url.host, !["127.0.0.1", "localhost"].contains(host) {
            NSWorkspace.shared.open(url)  // site extérieur : navigateur par défaut
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(navigationResponse.canShowMIMEType ? .allow : .download)
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = suggestedFilename
        panel.directoryURL = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        panel.begin { response in
            guard response == .OK, let url = panel.url else { return completionHandler(nil) }
            // Remplacement déjà confirmé dans la fenêtre d'enregistrement.
            try? FileManager.default.removeItem(at: url)
            completionHandler(url)
        }
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        let alert = dialog("Le téléchargement a échoué.\n\(error.localizedDescription)", buttons: ["OK"])
        alert.runModal()
    }

    /// La vue web s'est arrêtée (manque de mémoire…) : on recharge plutôt qu'une page blanche.
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        webView.reload()
    }
}
