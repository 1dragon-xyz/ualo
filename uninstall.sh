#!/usr/bin/env bash
set -euo pipefail

PURGE=0
for arg in "$@"; do
  case "$arg" in
    --purge)
      PURGE=1
      ;;
    -h|--help)
      echo "Usage: ./uninstall.sh [--purge]"
      echo "  (default)  Remove UZalo launcher, CLI, and icons while keeping user data."
      echo "  --purge    Also remove ~/.config/uzalo, ~/.local/share/uzalo, and ~/.cache/uzalo."
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      echo "Usage: ./uninstall.sh [--purge]" >&2
      exit 1
      ;;
  esac
done

BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_SCALABLE_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
ICON_128_DIR="$HOME/.local/share/icons/hicolor/128x128/apps"

if [[ -x "$BIN_DIR/uzalo" ]]; then
  "$BIN_DIR/uzalo" --quit >/dev/null 2>&1 || true
fi

rm -f \
  "$BIN_DIR/uzalo" \
  "$APPS_DIR/uzalo.desktop" \
  "$ICON_SCALABLE_DIR/uzalo.svg" \
  "$ICON_128_DIR/uzalo.png"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi

if [[ "$PURGE" -eq 1 ]]; then
  rm -rf "$HOME/.config/uzalo" "$HOME/.local/share/uzalo" "$HOME/.cache/uzalo"
  echo "Đã gỡ bỏ UZalo cùng cấu hình/cache ứng dụng."
  echo "Lưu ý: Dữ liệu đăng nhập Zalo Desktop tại $HOME/.config/ZaloData được giữ nguyên để an toàn; hãy tự xóa thủ công nếu muốn đăng xuất hoàn toàn."
else
  echo "Đã gỡ launcher và lệnh uzalo (giữ nguyên dữ liệu tại ~/.config/uzalo, ~/.local/share/uzalo, ~/.cache/uzalo và ~/.config/ZaloData)."
fi
