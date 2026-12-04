import Cocoa
import WebKit

/// Barre de menus : sans menu Édition, copier-coller ne marcherait pas dans les champs.
enum MainMenu {
    static func make() -> NSMenu {
        let main = NSMenu()
        main.addItem(submenu("CRM Rive", [
            item("À propos de CRM Rive", #selector(NSApplication.orderFrontStandardAboutPanel(_:))),
            .separator(),
            item("Masquer CRM Rive", #selector(NSApplication.hide(_:)), "h"),
            item("Masquer les autres", #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]),
            item("Tout afficher", #selector(NSApplication.unhideAllApplications(_:))),
            .separator(),
            item("Quitter CRM Rive", #selector(NSApplication.terminate(_:)), "q"),
        ]))
        main.addItem(submenu("Édition", [
            item("Annuler", Selector(("undo:")), "z"),
            item("Rétablir", Selector(("redo:")), "z", [.command, .shift]),
            .separator(),
            item("Couper", #selector(NSText.cut(_:)), "x"),
            item("Copier", #selector(NSText.copy(_:)), "c"),
            item("Coller", #selector(NSText.paste(_:)), "v"),
            item("Tout sélectionner", #selector(NSText.selectAll(_:)), "a"),
        ]))
        main.addItem(submenu("Présentation", [
            item("Précédent", #selector(WKWebView.goBack(_:)), "["),
            item("Suivant", #selector(WKWebView.goForward(_:)), "]"),
            item("Recharger", #selector(WKWebView.reload(_:)), "r"),
            .separator(),
            item("Taille réelle", #selector(AppDelegate.actualSize(_:)), "0"),
            item("Agrandir", #selector(AppDelegate.zoomIn(_:)), "+"),
            item("Réduire", #selector(AppDelegate.zoomOut(_:)), "-"),
            .separator(),
            item("Plein écran", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]),
        ]))
        let windowMenu = submenu("Fenêtre", [
            item("Placer dans le Dock", #selector(NSWindow.performMiniaturize(_:)), "m"),
            item("Fermer", #selector(NSWindow.performClose(_:)), "w"),
        ])
        main.addItem(windowMenu)
        NSApp.windowsMenu = windowMenu.submenu
        return main
    }

    private static func item(_ title: String, _ action: Selector, _ key: String = "",
                             _ modifiers: NSEvent.ModifierFlags = .command) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: action, keyEquivalent: key)
        item.keyEquivalentModifierMask = modifiers
        return item
    }

    private static func submenu(_ title: String, _ items: [NSMenuItem]) -> NSMenuItem {
        let menu = NSMenu(title: title)
        items.forEach(menu.addItem)
        let holder = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        holder.submenu = menu
        return holder
    }
}
