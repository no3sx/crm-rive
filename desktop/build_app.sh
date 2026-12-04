#!/bin/bash
# Construit « CRM Rive.app » et l'installe dans Applications. Usage : make app
#
# L'application ne contient pas l'outil : elle lance celui de ce dossier (desktop/start.sh).
# Si le dossier du projet est déplacé, relancer make app.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
PORT="${DESKTOP_PORT:-5180}"
NAME="CRM Rive"
BUILD="desktop/build/$NAME.app"

echo "Compilation de l'application…"
rm -rf desktop/build
mkdir -p "$BUILD/Contents/MacOS" "$BUILD/Contents/Resources"
swiftc -O -target "$(uname -m)-apple-macos13.0" -o "$BUILD/Contents/MacOS/CRMRive" \
  desktop/macos/*.swift -framework Cocoa -framework WebKit
cp desktop/macos/Info.plist "$BUILD/Contents/Info.plist"
plutil -replace CRMRiveRoot -string "$ROOT" "$BUILD/Contents/Info.plist"
plutil -replace CRMRivePort -integer "$PORT" "$BUILD/Contents/Info.plist"
cp desktop/macos/AppIcon.icns "$BUILD/Contents/Resources/"
codesign --force --sign - "$BUILD"

echo "Préparation de l'interface…"
(cd frontend && npm run build >/dev/null)

# /Applications si on peut y écrire, sinon le dossier Applications personnel.
DEST=/Applications
[ -w "$DEST" ] || DEST="$HOME/Applications"
mkdir -p "$DEST"
# Une version ouverte est fermée d'abord (elle arrête son serveur).
if pkill -TERM -x CRMRive; then sleep 3; fi
rm -rf "${DEST:?}/$NAME.app"
ditto "$BUILD" "$DEST/$NAME.app"
rm -rf desktop/build
echo "Installé : $DEST/$NAME.app"
