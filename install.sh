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

APPIMAGE_URL="https://github.com/VN-Linux-Family/zalo-for-linux/releases/download/26.12.10/Zalo-26.12.10%2BZaDark-26.3-f8717dd-x86_64.AppImage"
EXPECTED_SHA256="fe0197dc6686411abf6ff6d92c661e1a866048f10c11f56f4190d860056a276d"

preflight_check() {
  local os_name
  os_name="$(uname -s)"
  if [[ "$os_name" != "Linux" ]]; then
    echo "Lỗi: Ualo hiện chỉ hỗ trợ Linux (hệ điều hành hiện tại: $os_name)." >&2
    return 1
  fi

  local arch
  arch="$(uname -m)"
  if [[ "$arch" != "x86_64" ]]; then
    echo "Lỗi: Bộ gọi điện Ualo Desktop (AppImage) chỉ hỗ trợ kiến trúc x86_64 (máy hiện tại: $arch)." >&2
    echo "Hãy chạy trên Ubuntu x86_64 hoặc dùng chế độ chat web nhẹ: ualo --web" >&2
    return 1
  fi

  local missing_cmds=()
  local cmd
  for cmd in curl sha256sum python3 sed find readlink; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
      missing_cmds+=("$cmd")
    fi
  done
  if ((${#missing_cmds[@]} > 0)); then
    echo "Lỗi: Thiếu công cụ bắt buộc để cài đặt Ualo: ${missing_cmds[*]}" >&2
    echo "Hãy cài đặt trên Ubuntu: sudo apt update && sudo apt install -y curl coreutils python3 sed findutils" >&2
    return 1
  fi

  if ! python3 -c '
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib
stream = Gio.MemoryInputStream.new_from_bytes(
    GLib.Bytes.new(b"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 8 8\"/>")
)
GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, 8, 8, True, None)
' >/dev/null 2>&1; then
    echo "Lỗi: Thiếu thư viện Python GTK/GdkPixbuf SVG để tạo biểu tượng Ualo." >&2
    echo "Hãy cài đặt trên Ubuntu: sudo apt update && sudo apt install -y python3-gi gir1.2-gdkpixbuf-2.0 librsvg2-common" >&2
    return 1
  fi
}

_merge_legacy_tree() {
  local src_dir="$1"
  local dst_dir="$2"
  local src_entry base dst_entry
  while IFS= read -r -d '' src_entry; do
    base="$(basename -- "$src_entry")"
    dst_entry="$dst_dir/$base"
    if [[ ! -e "$dst_entry" && ! -L "$dst_entry" ]]; then
      mv -- "$src_entry" "$dst_entry"
      MIGRATED_COUNT=$((MIGRATED_COUNT + 1))
    elif [[ -d "$src_entry" && ! -L "$src_entry" && -d "$dst_entry" && ! -L "$dst_entry" ]]; then
      _merge_legacy_tree "$src_entry" "$dst_entry"
      rmdir -- "$src_entry" 2>/dev/null || true
    else
      CONFLICT_COUNT=$((CONFLICT_COUNT + 1))
    fi
  done < <(find "$src_dir" -mindepth 1 -maxdepth 1 -print0)
}

# Non-destructive migration from legacy uzalo / zalo-lite paths without touching running descriptors
migrate_legacy_dir() {
  local legacy_dir="$1"
  local target_dir="$2"
  if [[ ! -d "$legacy_dir" || -L "$legacy_dir" ]]; then
    return 0
  fi
  if [[ ! -e "$target_dir" && ! -L "$target_dir" ]]; then
    mkdir -p "$(dirname "$target_dir")"
    mv -- "$legacy_dir" "$target_dir"
    echo "Đã chuyển dữ liệu $legacy_dir -> $target_dir"
    return 0
  fi
  if [[ ! -d "$target_dir" || -L "$target_dir" ]]; then
    echo "Cảnh báo: Không thể gộp $legacy_dir vì $target_dir không phải thư mục hợp lệ." >&2
    return 0
  fi

  MIGRATED_COUNT=0
  CONFLICT_COUNT=0
  _merge_legacy_tree "$legacy_dir" "$target_dir"
  rmdir -- "$legacy_dir" 2>/dev/null || true

  if ((MIGRATED_COUNT > 0 && CONFLICT_COUNT == 0)); then
    echo "Đã gộp $MIGRATED_COUNT mục dữ liệu từ $legacy_dir -> $target_dir"
  elif ((MIGRATED_COUNT > 0 && CONFLICT_COUNT > 0)); then
    echo "Cảnh báo: Đã gộp $MIGRATED_COUNT mục từ $legacy_dir -> $target_dir; giữ nguyên $CONFLICT_COUNT mục trùng tên tại $legacy_dir (không ghi đè dữ liệu hiện có)." >&2
  elif ((MIGRATED_COUNT == 0 && CONFLICT_COUNT > 0)); then
    echo "Cảnh báo: $target_dir đã tồn tại nên giữ nguyên $CONFLICT_COUNT mục trùng tên tại $legacy_dir (không ghi đè). Hãy kiểm tra hoặc xóa thủ công nếu không còn cần." >&2
  fi
}

cleanup_legacy_artifacts() {
  rm -f "$TRAY_ICON_DIR"/zalo-lite* "$TRAY_ICON_DIR"/uzalo* \
    "$BIN_DIR/zalo-lite" "$BIN_DIR/uzalo" \
    "$APPS_DIR/zalo-lite.desktop" "$APPS_DIR/uzalo.desktop" \
    "$ICON_SCALABLE_DIR/zalo-lite.svg" "$ICON_SCALABLE_DIR/uzalo.svg" \
    "$ICON_128_DIR/zalo-lite.png" "$ICON_128_DIR/uzalo.png"
}

if [[ -n "${BASH_SOURCE[0]:-}" && "${BASH_SOURCE[0]}" != "$0" ]]; then
  return 0
fi

STAGE_DIR=""
DESKTOP_TMP=""
APPIMAGE_PART=""
_cleanup_install_tmp() {
  if [[ -n "$STAGE_DIR" && -d "$STAGE_DIR" ]]; then
    rm -rf -- "$STAGE_DIR"
  fi
  if [[ -n "$DESKTOP_TMP" && -e "$DESKTOP_TMP" ]]; then
    rm -f -- "$DESKTOP_TMP"
  fi
  if [[ -n "$APPIMAGE_PART" && -e "$APPIMAGE_PART" ]]; then
    rm -f -- "$APPIMAGE_PART"
  fi
}
trap _cleanup_install_tmp EXIT

preflight_check

migrate_legacy_dir "$HOME/.config/uzalo" "$CONFIG_DIR"
migrate_legacy_dir "$HOME/.local/share/uzalo" "$DATA_DIR"
migrate_legacy_dir "$HOME/.cache/uzalo" "$CACHE_DIR"
migrate_legacy_dir "$HOME/.config/zalo-lite" "$CONFIG_DIR"
migrate_legacy_dir "$HOME/.local/share/zalo-lite" "$DATA_DIR"
migrate_legacy_dir "$HOME/.cache/zalo-lite" "$CACHE_DIR"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_SCALABLE_DIR" "$ICON_128_DIR" "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$DESKTOP_DIR"
chmod 700 "$CONFIG_DIR" "$DATA_DIR" "$CACHE_DIR" "$DESKTOP_DIR"
chmod +x "$ROOT_DIR/bin/ualo"

# Generate optical SVG + PNG icons in private tray-icons folder
PYTHONPATH="$ROOT_DIR" python3 -c "from uzalo.assets import ensure_all_installed_icons; ensure_all_installed_icons()"

# Download and verify call-enabled Zalo Desktop Linux AppImage (v26.12.10 + ZaDark)
APPIMAGE_PATH="$DESKTOP_DIR/Zalo.AppImage"
if [[ -f "$APPIMAGE_PATH" ]] && echo "$EXPECTED_SHA256  $APPIMAGE_PATH" | sha256sum -c - >/dev/null 2>&1; then
  chmod 755 "$APPIMAGE_PATH"
  echo "Zalo.AppImage đã có sẵn và khớp SHA-256."
else
  echo "Đang tải Zalo Desktop Linux AppImage (hỗ trợ gọi thoại/video native)..."
  APPIMAGE_PART="$APPIMAGE_PATH.part"
  curl -fL --retry 3 -o "$APPIMAGE_PART" "$APPIMAGE_URL"
  echo "$EXPECTED_SHA256  $APPIMAGE_PART" | sha256sum -c -
  chmod 755 "$APPIMAGE_PART"
  mv -f -- "$APPIMAGE_PART" "$APPIMAGE_PATH"
  APPIMAGE_PART=""
fi

# Extract verified AppImage when stamp changes and apply Ualo Option C brand icons & patches
APPDIR_PATH="$DESKTOP_DIR/appdir"
STAMP_FILE="$APPDIR_PATH/.ualo-source-sha256"
APPDIR_STAMP="${EXPECTED_SHA256}:patch-v11"
if [[ ! -d "$APPDIR_PATH" || -L "$APPDIR_PATH" || ! -x "$APPDIR_PATH/AppRun" ]] || [[ "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$APPDIR_STAMP" ]]; then
  echo "Đang giải nén bộ gọi điện Desktop để áp dụng icon & bản vá Ualo..."
  STAGE_DIR="$DESKTOP_DIR/.extract-tmp"
  rm -rf -- "$STAGE_DIR"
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
    exit 1
  fi
  rm -rf -- "$APPDIR_PATH"
  mv -- "$EXTRACTED_DIR" "$APPDIR_PATH"
  rm -rf -- "$STAGE_DIR"
  STAGE_DIR=""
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

# Install desktop launcher atomically with Dock actions and zalo:// scheme support
DESKTOP_TMP="$(mktemp "$APPS_DIR/.ualo.desktop.XXXXXX")"
cat > "$DESKTOP_TMP" <<EOF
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

chmod 644 "$DESKTOP_TMP"
mv -f -- "$DESKTOP_TMP" "$APPS_DIR/ualo.desktop"
DESKTOP_TMP=""

# Rewrite legacy or direct appdir autostart Exec lines to launch via the ualo wrapper
AUTOSTART_FILE="$HOME/.config/autostart/zalo.desktop"
if [[ -f "$AUTOSTART_FILE" ]]; then
  sed -i -E \
    -e "s#$HOME/\.local/share/(uzalo|zalo-lite)/#$DATA_DIR/#g" \
    -e "s#^Exec=$DATA_DIR/desktop/appdir/(zalo|AppRun)([[:space:]]+--no-sandbox)?[[:space:]]+--hidden([[:space:]]+--no-sandbox)?[[:space:]]*\$#Exec=$BIN_DIR/ualo --minimized#" \
    -e "s#^Exec=$DATA_DIR/desktop/appdir/(zalo|AppRun)([[:space:]]+--no-sandbox)?[[:space:]]*\$#Exec=$BIN_DIR/ualo#" \
    "$AUTOSTART_FILE"
fi

# Clean legacy uzalo & zalo-lite artifacts only after the new ualo install succeeds
cleanup_legacy_artifacts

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
