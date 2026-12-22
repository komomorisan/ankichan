#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/out/desktop}"
APP_NAME="Ankichan Desktop.app"
APP_DIR="$OUT_DIR/$APP_NAME"
CONTENTS_DIR="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS_DIR/MacOS"
RESOURCES_DIR="$CONTENTS_DIR/Resources"
BIN_PATH="$ROOT_DIR/target/release/ankichan-desktop"
SVELTE_DIR="${SVELTE_DIR:-$ROOT_DIR/out/sveltekit}"
WEB_DIR="$ROOT_DIR/qt/aqt/data/web"
ADDON_HOST_DIR="$ROOT_DIR/desktop/addon_host"
ICON_PATH="$ROOT_DIR/qt/installer/app/resources/anki.icns"

if [[ ! -x "$BIN_PATH" ]]; then
    echo "error: release binary not found at $BIN_PATH" >&2
    echo "run: cargo build --release -p ankichan-desktop --features native-webview" >&2
    exit 1
fi

if [[ ! -d "$SVELTE_DIR" ]]; then
    echo "error: SvelteKit build not found at $SVELTE_DIR" >&2
    exit 1
fi

rm -rf "$APP_DIR"
mkdir -p "$MACOS_DIR" "$RESOURCES_DIR/sveltekit" "$RESOURCES_DIR/web" "$RESOURCES_DIR/addon_host"

cp "$BIN_PATH" "$MACOS_DIR/ankichan-desktop"
chmod +x "$MACOS_DIR/ankichan-desktop"

if [[ -f "$ICON_PATH" ]]; then
    cp "$ICON_PATH" "$RESOURCES_DIR/anki.icns"
else
    echo "warning: icon not found at $ICON_PATH" >&2
fi

cp -R "$SVELTE_DIR/." "$RESOURCES_DIR/sveltekit/"
cp -R "$WEB_DIR/." "$RESOURCES_DIR/web/"
cp "$ADDON_HOST_DIR/"*.py "$RESOURCES_DIR/addon_host/"

cat > "$CONTENTS_DIR/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>ankichan-desktop</string>
    <key>CFBundleIconFile</key>
    <string>anki.icns</string>
    <key>CFBundleIdentifier</key>
    <string>com.ankichan.desktop</string>
    <key>CFBundleName</key>
    <string>Ankichan Desktop</string>
    <key>CFBundleDisplayName</key>
    <string>Ankichan Desktop</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>0.1.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

# Seal bundle resources into Contents/_CodeSignature/CodeResources so macOS arm64
# does not reject the linker's bare ad-hoc binary signature as incomplete.
codesign --force --deep --sign "${SIGN_IDENTITY:--}" "$APP_DIR"
codesign --verify --deep --strict --verbose=2 "$APP_DIR"

ARCHIVE_PATH="$OUT_DIR/ankichan-desktop-macos-arm64.zip"
rm -f "$ARCHIVE_PATH"
ditto -c -k --keepParent "$APP_DIR" "$ARCHIVE_PATH"
echo "Created $ARCHIVE_PATH"
ls -lh "$ARCHIVE_PATH"
