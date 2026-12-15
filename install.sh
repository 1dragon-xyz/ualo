#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_SCALABLE_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
ICON_128_DIR="$HOME/.local/share/icons/hicolor/128x128/apps"
DATA_DIR="$HOME/.local/share/zalo-lite"
TRAY_ICON_DIR="$DATA_DIR/tray-icons"
DESKTOP_DIR="$DATA_DIR/desktop"

APPIMAGE_URL="https://github.com/VN-Linux-Family/zalo-for-linux/releases/download/26.12.10/Zalo-26.12.10%2BZaDark-26.3-e4dba2b-x86_64.AppImage"
EXPECTED_SHA256="2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_SCALABLE_DIR" "$ICON_128_DIR" "$DESKTOP_DIR"
chmod 700 "$DATA_DIR" "$DESKTOP_DIR"
chmod +x "$ROOT_DIR/bin/zalo-lite"

# Generate SVG + PNG icons in private tray-icons folder
PYTHONPATH="$ROOT_DIR" python3 -c "from zalo_lite.assets import ensure_all_installed_icons; ensure_all_installed_icons()"

# Download and verify call-enabled Zalo Desktop Linux AppImage (v26.12.10 + ZaDark)
APPIMAGE_PATH="$DESKTOP_DIR/Zalo.AppImage"
if [[ -f "$APPIMAGE_PATH" ]] && echo "$EXPECTED_SHA256  $APPIMAGE_PATH" | sha256sum -c - >/dev/null 2>&1; then
  chmod 755 "$APPIMAGE_PATH"
  echo "Zalo.AppImage đã có sẵn và khớp SHA-256."
else
  echo "Đang tải Zalo Desktop Linux AppImage (hỗ trợ gọi thoại/video native)..."
  curl -fL --retry 3 -o "$APPIMAGE_PATH.part" "$APPIMAGE_URL"
  echo "$EXPECTED_SHA256  $APPIMAGE_PATH.part" | sha256sum -c -
  chmod 755 "$APPIMAGE_PATH.part"
  mv -f "$APPIMAGE_PATH.part" "$APPIMAGE_PATH"
fi

# Install executable symlink
ln -sfn "$ROOT_DIR/bin/zalo-lite" "$BIN_DIR/zalo-lite"

# Install desktop theme icons
cp -f "$TRAY_ICON_DIR/zalo-lite.svg" "$ICON_SCALABLE_DIR/zalo-lite.svg"
cp -f "$TRAY_ICON_DIR/zalo-lite-128.png" "$ICON_128_DIR/zalo-lite.png"

# Install desktop launcher with Dock actions and zalo:// scheme support
cat > "$APPS_DIR/zalo-lite.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Zalo Lite
GenericName=Zalo Messaging
Comment=Ứng dụng Zalo tối giản cho Ubuntu (hỗ trợ gọi thoại, video call & chế độ web siêu nhẹ)
Exec=$BIN_DIR/zalo-lite %U
Icon=zalo-lite
Terminal=false
Categories=Network;InstantMessaging;Chat;
Keywords=zalo;chat;message;call;lite;
MimeType=x-scheme-handler/zalo;
StartupNotify=true
StartupWMClass=zalo
Actions=WebLiteMode;ChromeMode;QuitApp;

[Desktop Action WebLiteMode]
Name=Chế độ Web Siêu Nhẹ (Chỉ Chat)
Exec=$BIN_DIR/zalo-lite --web

[Desktop Action ChromeMode]
Name=Mở bằng Chrome (Web Backup)
Exec=$BIN_DIR/zalo-lite --chrome

[Desktop Action QuitApp]
Name=Thoát hẳn Zalo Lite
Exec=$BIN_DIR/zalo-lite --quit
EOF

chmod 644 "$APPS_DIR/zalo-lite.desktop"

if command -v xdg-mime >/dev/null 2>&1; then
  xdg-mime default zalo-lite.desktop x-scheme-handler/zalo || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Đã cài đặt Zalo Lite vào $BIN_DIR/zalo-lite và $APPS_DIR/zalo-lite.desktop"
