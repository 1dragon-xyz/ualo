#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_SCALABLE_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
ICON_128_DIR="$HOME/.local/share/icons/hicolor/128x128/apps"
TRAY_ICON_DIR="$HOME/.local/share/zalo-lite/tray-icons"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_SCALABLE_DIR" "$ICON_128_DIR"
chmod +x "$ROOT_DIR/bin/zalo-lite"

# Generate SVG + PNG icons in private tray-icons folder
PYTHONPATH="$ROOT_DIR" python3 -c "from zalo_lite.assets import ensure_all_installed_icons; ensure_all_installed_icons()"

# Install executable symlink
ln -sfn "$ROOT_DIR/bin/zalo-lite" "$BIN_DIR/zalo-lite"

# Install desktop theme icons
cp -f "$TRAY_ICON_DIR/zalo-lite.svg" "$ICON_SCALABLE_DIR/zalo-lite.svg"
cp -f "$TRAY_ICON_DIR/zalo-lite-128.png" "$ICON_128_DIR/zalo-lite.png"

# Install desktop launcher with Dock actions
cat > "$APPS_DIR/zalo-lite.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Zalo Lite
GenericName=Zalo Messaging
Comment=Ứng dụng Zalo tối giản, siêu nhẹ cho Ubuntu
Exec=$BIN_DIR/zalo-lite
Icon=zalo-lite
Terminal=false
Categories=Network;InstantMessaging;Chat;
Keywords=zalo;chat;message;lite;
StartupNotify=true
StartupWMClass=zalo-lite
Actions=ChromeMode;QuitApp;

[Desktop Action ChromeMode]
Name=Mở bằng Chrome (Gọi Video / Share màn)
Exec=$BIN_DIR/zalo-lite --chrome

[Desktop Action QuitApp]
Name=Thoát hẳn Zalo Lite
Exec=$BIN_DIR/zalo-lite --quit
EOF

chmod 644 "$APPS_DIR/zalo-lite.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Đã cài đặt Zalo Lite vào $BIN_DIR/zalo-lite và $APPS_DIR/zalo-lite.desktop"
