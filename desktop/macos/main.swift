// Point d'entrée de « CRM Rive.app » : une fenêtre qui affiche l'outil servi sur ce Mac.
import Cocoa

let application = NSApplication.shared
let appDelegate = AppDelegate()
application.delegate = appDelegate
application.setActivationPolicy(.regular)

// Arrêt demandé par le système (ou par une réinstallation) : on ferme proprement le serveur.
signal(SIGTERM, SIG_IGN)
let terminationSource = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
terminationSource.setEventHandler { NSApp.terminate(nil) }
terminationSource.resume()

application.run()
