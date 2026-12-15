"""Minimalist SVG icon definitions and PNG rendering for desktop and system tray."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

from zalo_lite.config import DATA_DIR, ensure_private_dir

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="zlGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#007BFF"/>
      <stop offset="100%" stop-color="#0055D4"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="15" fill="url(#zlGrad)"/>
  <path d="M16 20c0-3.3 2.7-6 6-6h20c3.3 0 6 2.7 6 6v16c0 3.3-2.7 6-6 6H29l-8.5 7c-.8.6-2 .1-2-1V42c-1.5-.8-2.5-2.4-2.5-4.2V20z" fill="#FFFFFF"/>
  <path d="M24 23h16v3.4L29 36.2h11V40H23.5v-3.4l11-9.8H24V23z" fill="#0068FF"/>
</svg>
"""

ICON_UNREAD_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="zlGradU" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#007BFF"/>
      <stop offset="100%" stop-color="#0055D4"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="15" fill="url(#zlGradU)"/>
  <path d="M16 20c0-3.3 2.7-6 6-6h20c3.3 0 6 2.7 6 6v16c0 3.3-2.7 6-6 6H29l-8.5 7c-.8.6-2 .1-2-1V42c-1.5-.8-2.5-2.4-2.5-4.2V20z" fill="#FFFFFF"/>
  <path d="M24 23h16v3.4L29 36.2h11V40H23.5v-3.4l11-9.8H24V23z" fill="#0068FF"/>
  <circle cx="50" cy="14" r="11" fill="#FF3B30" stroke="#FFFFFF" stroke-width="2.5"/>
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
    svg_path = icon_dir / "zalo-lite.svg"
    svg_path.write_text(ICON_SVG, encoding="utf-8")

    png_64 = _render_svg_to_png(ICON_SVG, icon_dir / "zalo-lite.png", 64)
    png_128 = _render_svg_to_png(ICON_SVG, icon_dir / "zalo-lite-128.png", 128)
    unread_png = _render_svg_to_png(
        ICON_UNREAD_SVG, icon_dir / "zalo-lite-unread.png", 64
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
