#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_SCALABLE_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
ICON_128_DIR="$HOME/.local/share/icons/hicolor/128x128/apps"
CONFIG_DIR="$HOME/.config/ualo"
DATA_DIR="$HOME/.local/share/ualo"
CACHE_DIR="$HOME/.cache/ualo"
TRAY_ICON_DIR="$DATA_DIR/tray-icons"
DESKTOP_DIR="$DATA_DIR/desktop"

APPIMAGE_URL="https://github.com/VN-Linux-Family/zalo-for-linux/releases/download/26.12.10/Zalo-26.12.10%2BZaDark-26.3-e4dba2b-x86_64.AppImage"
EXPECTED_SHA256="2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e"

# Non-destructive migration from legacy uzalo / zalo-lite paths without touching running descriptors
migrate_legacy_dir() {
  local legacy_dir="$1"
  local target_dir="$2"
  if [[ -d "$legacy_dir" && ! -e "$target_dir" ]]; then
    mkdir -p "$(dirname "$target_dir")"
    mv "$legacy_dir" "$target_dir"
    echo "Đã chuyển dữ liệu $legacy_dir -> $target_dir"
  fi
}

migrate_legacy_dir "$HOME/.config/uzalo" "$CONFIG_DIR"
migrate_legacy_dir "$HOME/.local/share/uzalo" "$DATA_DIR"
migrate_legacy_dir "$HOME/.cache/uzalo" "$CACHE_DIR"
migrate_legacy_dir "$HOME/.config/zalo-lite" "$CONFIG_DIR"
migrate_legacy_dir "$HOME/.local/share/zalo-lite" "$DATA_DIR"
migrate_legacy_dir "$HOME/.cache/zalo-lite" "$CACHE_DIR"

# Rewrite legacy or direct unsandboxed autostart Exec lines to launch via the ualo wrapper
AUTOSTART_FILE="$HOME/.config/autostart/zalo.desktop"
if [[ -f "$AUTOSTART_FILE" ]]; then
  sed -i -E \
    -e "s#$HOME/\.local/share/(uzalo|zalo-lite)/#$DATA_DIR/#g" \
    -e "s#^Exec=$DATA_DIR/desktop/appdir/(zalo|AppRun)([[:space:]]+--no-sandbox)?[[:space:]]+--hidden([[:space:]]+--no-sandbox)?[[:space:]]*\$#Exec=$BIN_DIR/ualo --minimized#" \
    -e "s#^Exec=$DATA_DIR/desktop/appdir/(zalo|AppRun)([[:space:]]+--no-sandbox)?[[:space:]]*\$#Exec=$BIN_DIR/ualo#" \
    "$AUTOSTART_FILE"
fi

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_SCALABLE_DIR" "$ICON_128_DIR" "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$DESKTOP_DIR"
chmod 700 "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$DESKTOP_DIR"
chmod +x "$ROOT_DIR/bin/ualo"

# Clean legacy uzalo & zalo-lite tray icons, binary, launcher, and theme icons
rm -f "$TRAY_ICON_DIR"/zalo-lite* "$TRAY_ICON_DIR"/uzalo* \
  "$BIN_DIR/zalo-lite" "$BIN_DIR/uzalo" \
  "$APPS_DIR/zalo-lite.desktop" "$APPS_DIR/uzalo.desktop" \
  "$ICON_SCALABLE_DIR/zalo-lite.svg" "$ICON_SCALABLE_DIR/uzalo.svg" \
  "$ICON_128_DIR/zalo-lite.png" "$ICON_128_DIR/uzalo.png"

# Generate optical SVG + PNG icons in private tray-icons folder
PYTHONPATH="$ROOT_DIR" python3 -c "from uzalo.assets import ensure_all_installed_icons; ensure_all_installed_icons()"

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

# Extract verified AppImage when stamp changes and apply Ualo Option C brand icons & patches
APPDIR_PATH="$DESKTOP_DIR/appdir"
STAMP_FILE="$APPDIR_PATH/.ualo-source-sha256"
APPDIR_STAMP="${EXPECTED_SHA256}:patch-v7"
if [[ ! -d "$APPDIR_PATH" || -L "$APPDIR_PATH" || ! -x "$APPDIR_PATH/AppRun" ]] || [[ "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$APPDIR_STAMP" ]]; then
  echo "Đang giải nén bộ gọi điện Desktop để áp dụng icon & bản vá Ualo..."
  STAGE_DIR="$DESKTOP_DIR/.extract-tmp"
  rm -rf "$STAGE_DIR"
  mkdir -p "$STAGE_DIR"
  (cd "$STAGE_DIR" && "$APPIMAGE_PATH" --appimage-extract >/dev/null)
  EXTRACTED_DIR=""
  if [[ -d "$STAGE_DIR/AppDir" && ! -L "$STAGE_DIR/AppDir" ]]; then
    EXTRACTED_DIR="$STAGE_DIR/AppDir"
  elif [[ -d "$STAGE_DIR/squashfs-root" ]]; then
    EXTRACTED_DIR="$(readlink -f "$STAGE_DIR/squashfs-root")"
  fi
  if [[ -z "$EXTRACTED_DIR" || ! -x "$EXTRACTED_DIR/AppRun" ]]; then
    echo "Lỗi: Không tìm thấy AppDir/AppRun sau khi giải nén Zalo.AppImage." >&2
    rm -rf "$STAGE_DIR"
    exit 1
  fi
  rm -rf "$APPDIR_PATH"
  mv "$EXTRACTED_DIR" "$APPDIR_PATH"
  rm -rf "$STAGE_DIR"
  chmod u+w "$APPDIR_PATH" 2>/dev/null || true
  chmod -R u+w "$APPDIR_PATH/app/pc-dist" "$APPDIR_PATH/app/main-dist" "$APPDIR_PATH/app/native/zcall" "$APPDIR_PATH/resources" "$APPDIR_PATH/usr/share/icons" 2>/dev/null || true
  printf '%s\n' "$APPDIR_STAMP" > "$STAMP_FILE"
fi

PYTHONPATH="$ROOT_DIR" python3 -c "from uzalo.assets import apply_desktop_brand_icons; updated = apply_desktop_brand_icons(); assert len(updated) >= 9, updated; print(f'Đã cập nhật {len(updated)} icon Ualo cho khay hệ thống & cửa sổ Desktop.')"
PYTHONPATH="$ROOT_DIR" python3 -c "from uzalo.desktop_patches import apply_desktop_runtime_patches; patched = apply_desktop_runtime_patches(); print(f'Đã áp dụng {len(patched)} bản vá Ualo Desktop (thông báo, badge, gọi điện): {\", \".join(patched)}.' if patched else 'Các bản vá Ualo Desktop (thông báo, badge, gọi điện) đã sẵn sàng.')"

# Install executable symlink
ln -sfn "$ROOT_DIR/bin/ualo" "$BIN_DIR/ualo"

# Install desktop theme icons (display + symbolic monochrome + 128px raster)
cp -f "$TRAY_ICON_DIR/ualo.svg" "$ICON_SCALABLE_DIR/ualo.svg"
cp -f "$TRAY_ICON_DIR/ualo-symbolic.svg" "$ICON_SCALABLE_DIR/ualo-symbolic.svg"
cp -f "$TRAY_ICON_DIR/ualo-128.png" "$ICON_128_DIR/ualo.png"

# Install desktop launcher with Dock actions and zalo:// scheme support
cat > "$APPS_DIR/ualo.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Ualo
GenericName=Ubuntu Messaging Client for Zalo
Comment=Ualo — Ứng dụng nhắn tin & gọi điện cho Zalo tối ưu trên Ubuntu (Dual-Mode: Desktop Gọi Điện & Web Siêu Nhẹ)
Exec=$BIN_DIR/ualo %U
Icon=ualo
Terminal=false
Categories=Network;InstantMessaging;Chat;
Keywords=ualo;zalo;ubuntu;chat;message;call;
MimeType=x-scheme-handler/zalo;
StartupNotify=true
StartupWMClass=zalo
Actions=FocusSettings;WebLiteMode;ChromeMode;QuitApp;

[Desktop Action FocusSettings]
Name=Cài đặt Tập trung & Thông báo
Exec=$BIN_DIR/ualo --settings

[Desktop Action WebLiteMode]
Name=Chế độ Web Siêu Nhẹ (Chỉ Chat)
Exec=$BIN_DIR/ualo --web

[Desktop Action ChromeMode]
Name=Mở bằng Chrome (Web Backup)
Exec=$BIN_DIR/ualo --chrome

[Desktop Action QuitApp]
Name=Thoát hẳn Ualo
Exec=$BIN_DIR/ualo --quit
EOF

chmod 644 "$APPS_DIR/ualo.desktop"

if command -v xdg-mime >/dev/null 2>&1; then
  xdg-mime default ualo.desktop x-scheme-handler/zalo || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Đã cài đặt Ualo vào $BIN_DIR/ualo và $APPS_DIR/ualo.desktop"
