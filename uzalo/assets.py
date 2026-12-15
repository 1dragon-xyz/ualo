"""Minimalist SVG icon definitions and PNG rendering for desktop and system tray."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

from uzalo.config import DATA_DIR, PRG_NAME, ensure_private_dir

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="uzGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F46B2A"/>
      <stop offset="55%" stop-color="#E95420"/>
      <stop offset="100%" stop-color="#77216F"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="15" fill="url(#uzGrad)"/>
  <path d="M15 19c0-3.3 2.7-6 6-6h22c3.3 0 6 2.7 6 6v17c0 3.3-2.7 6-6 6H29l-8.5 7c-.8.6-2 .1-2-1v-6.2C16.4 40.9 15 39 15 36.8V19z" fill="#FFFFFF"/>
  <path d="M20 20h3.3v9.2c0 1.8 1.1 2.9 2.7 2.9s2.7-1.1 2.7-2.9V20H32v9.4c0 3.6-2.4 5.9-6 5.9s-6-2.3-6-5.9V20z" fill="#E95420"/>
  <path d="M34.5 20h10v2.9l-6.4 9.5h6.4v2.9h-10v-2.9l6.4-9.5h-6.4V20z" fill="#5E2750"/>
</svg>
"""

ICON_UNREAD_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="uzGradU" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F46B2A"/>
      <stop offset="55%" stop-color="#E95420"/>
      <stop offset="100%" stop-color="#77216F"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="15" fill="url(#uzGradU)"/>
  <path d="M15 19c0-3.3 2.7-6 6-6h22c3.3 0 6 2.7 6 6v17c0 3.3-2.7 6-6 6H29l-8.5 7c-.8.6-2 .1-2-1v-6.2C16.4 40.9 15 39 15 36.8V19z" fill="#FFFFFF"/>
  <path d="M20 20h3.3v9.2c0 1.8 1.1 2.9 2.7 2.9s2.7-1.1 2.7-2.9V20H32v9.4c0 3.6-2.4 5.9-6 5.9s-6-2.3-6-5.9V20z" fill="#E95420"/>
  <path d="M34.5 20h10v2.9l-6.4 9.5h6.4v2.9h-10v-2.9l6.4-9.5h-6.4V20z" fill="#5E2750"/>
  <circle cx="51" cy="13" r="10.5" fill="#FF3B30" stroke="#FFFFFF" stroke-width="2.5"/>
</svg>
"""


def _render_svg_to_png(svg_text: str, out_path: Path, size: int) -> Path:
    """Render an SVG string into a square PNG file of the given size."""
    stream = Gio.MemoryInputStream.new_from_bytes(
        GLib.Bytes.new(svg_text.encode("utf-8"))
    )
    pixbuf = GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, size, size, True, None)
    pixbuf.savev(str(out_path), "png", [], [])
    return out_path


def ensure_icons(icon_dir: Path) -> dict[str, Path]:
    """Generate SVG and PNG icon assets inside icon_dir and return their paths."""
    icon_dir.mkdir(parents=True, exist_ok=True)
    svg_path = icon_dir / f"{PRG_NAME}.svg"
    svg_path.write_text(ICON_SVG, encoding="utf-8")

    png_64 = _render_svg_to_png(ICON_SVG, icon_dir / f"{PRG_NAME}.png", 64)
    png_128 = _render_svg_to_png(ICON_SVG, icon_dir / f"{PRG_NAME}-128.png", 128)
    unread_png = _render_svg_to_png(
        ICON_UNREAD_SVG, icon_dir / f"{PRG_NAME}-unread.png", 64
    )

    return {
        "svg": svg_path,
        "png_64": png_64,
        "png_128": png_128,
        "unread_png": unread_png,
    }


def ensure_all_installed_icons(data_dir: Path = DATA_DIR) -> dict[str, Path]:
    """Ensure private tray-icon assets exist under DATA_DIR / 'tray-icons'."""
    tray_dir = ensure_private_dir(data_dir) / "tray-icons"
    return ensure_icons(tray_dir)
