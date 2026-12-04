import Foundation

/// Écran affiché pendant le démarrage (ou en cas d'erreur) : le logo et une ligne d'état.
enum LoadingPage {
    // Tracé du logo RI / VE, repris tel quel de frontend/public/favicon.svg.
    private static let logo = "M267 202H411A111 108 0 0 1 475.3 398L531 515H440.5L393.6 417H355V515H267ZM355 273V350H398.5A38.5 38.5 0 0 0 398.5 273ZM538 202H626V515H538ZM251 565H347L414.3 793.5L478 565H573L471 878H355ZM575 565H817V639H662V686H805V757H662V804H817V878H575Z"

    static func html(status: String, isError: Bool) -> String {
        let text = status
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
        return """
        <!doctype html><html lang="fr"><head><meta charset="utf-8"><style>
        html,body{margin:0;height:100%;background:#161616;color:#f2f0eb;
          font-family:-apple-system,BlinkMacSystemFont,sans-serif}
        body{display:flex;flex-direction:column;align-items:center;justify-content:center;
          gap:24px;padding:0 32px;box-sizing:border-box;-webkit-user-select:none;cursor:default}
        svg{width:120px;height:120px}
        p{margin:0;max-width:480px;font-size:15px;font-weight:700;line-height:1.5;text-align:center}
        .attente{animation:respire 1.6s ease-in-out infinite}
        .erreur{-webkit-user-select:text;cursor:text}
        @keyframes respire{50%{opacity:.45}}
        </style></head><body>
        <svg viewBox="160 120 760 840" aria-label="RIVE"><path fill="#f2f0eb" fill-rule="evenodd" d="\(logo)"/></svg>
        <p class="\(isError ? "erreur" : "attente")">\(text)</p>
        </body></html>
        """
    }
}
