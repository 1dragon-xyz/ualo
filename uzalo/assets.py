"""Optical-sized SVG icon definitions (Ualo Option C) and PNG rendering for desktop and tray."""

from __future__ import annotations

import os
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

from uzalo.config import (
    DATA_DIR,
    DESKTOP_APPDIR_PATH,
    PRG_NAME,
    ensure_private_dir,
)

DESKTOP_ICON_TARGETS: tuple[tuple[str, int], ...] = (
    ("app/pc-dist/favicon-512x512.png", 512),
    ("app/pc-dist/favicon-256x256.png", 256),
    ("app/pc-dist/android-icon-192x192.png", 192),
    ("app/pc-dist/apple-icon-180x180.png", 180),
    ("app/pc-dist/favicon-144x144.png", 144),
    ("app/pc-dist/favicon-128x128.png", 128),
    ("app/pc-dist/favicon-96x96.v1.png", 96),
    ("app/pc-dist/favicon-32x32.png", 32),
    ("usr/share/icons/hicolor/512x512/apps/zalo.png", 512),
)

# Display optical variant (48-512px): G2 superellipse Luminous Teal + 2-bar acoustic wave U
ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="52%" stop-color="#0F766E"/>
      <stop offset="100%" stop-color="#115E59"/>
    </linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F8FAFC" stop-opacity="0.28"/>
      <stop offset="45%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#2DD4BF" stop-opacity="0.18"/>
    </linearGradient>
  </defs>
  <path d="M 21.88 3.00 L 42.12 3.00 C 55.64 3.00 60.49 3.51 61.00 21.88 L 61.00 42.12 C 61.00 55.64 60.49 60.49 42.12 61.00 L 21.88 61.00 C 8.36 61.00 3.51 60.49 3.00 42.12 L 3.00 21.88 C 3.00 8.36 3.51 3.51 21.88 3.00 Z" fill="url(#bg)" stroke="#2DD4BF" stroke-width="1.2"/>
  <path d="M 22.23 4.00 L 41.77 4.00 C 54.83 4.00 59.51 4.49 60.00 22.23 L 60.00 41.77 C 60.00 54.83 59.51 59.51 41.77 60.00 L 22.23 60.00 C 9.17 60.00 4.49 59.51 4.00 41.77 L 4.00 22.23 C 4.00 9.17 4.49 4.49 22.23 4.00 Z" stroke="url(#rim)" stroke-width="1"/>
  <path d="M18.0 19.5v14.8c0 8.2 6.0 14.5 13.5 14.5 5.1 0 9.6-2.8 11.9-7.1" stroke="#FFFFFF" stroke-width="6.8" stroke-linecap="round"/>
  <path d="M45.0 21.4v12.6" stroke="#F0FDFA" stroke-width="6.6" stroke-linecap="round"/>
  <path d="M34.8 24.8v7.8" stroke="#5EEAD4" stroke-width="4.4" stroke-linecap="round"/>
</svg>
"""

# Micro optical variant (16-32px): bolder strokes & luminous teal tile for dark/light clarity
ICON_MICRO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <path d="M 20.46 1.50 L 43.54 1.50 C 57.12 1.50 61.99 2.01 62.50 20.46 L 62.50 43.54 C 62.50 57.12 61.99 61.99 43.54 62.50 L 20.46 62.50 C 6.88 62.50 2.01 61.99 1.50 43.54 L 1.50 20.46 C 1.50 6.88 2.01 2.01 20.46 1.50 Z" fill="#0D9488" stroke="#2DD4BF" stroke-width="1.5"/>
  <path d="M16.2 19.2v14.8c0 8.2 6.0 14.5 13.6 14.5 5.2 0 9.6-2.8 12.0-7.1" stroke="#FFFFFF" stroke-width="7.4" stroke-linecap="round"/>
  <path d="M34.2 24.2v8.2" stroke="#5EEAD4" stroke-width="4.8" stroke-linecap="round"/>
  <path d="M46.4 20.6v13.2" stroke="#F0FDFA" stroke-width="6.8" stroke-linecap="round"/>
</svg>
"""

# Symbolic monochrome variant (GNOME top bar / panel currentColor)
ICON_SYMBOLIC_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <path d="M13.5 16.5v17.2c0 9.8 7.4 17.4 16.8 17.4 6.2 0 11.4-3.2 14.4-8.2" stroke="currentColor" stroke-width="7.8" stroke-linecap="round"/>
  <path d="M33.2 23.0v10.0" stroke="currentColor" stroke-width="5.2" stroke-linecap="round"/>
  <path d="M48.5 17.5v16.5" stroke="currentColor" stroke-width="7.0" stroke-linecap="round"/>
</svg>
"""

# Unread tray variant: cleared #FF3B30 badge with zero stroke collision
ICON_UNREAD_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="52%" stop-color="#0F766E"/>
      <stop offset="100%" stop-color="#115E59"/>
    </linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F8FAFC" stop-opacity="0.28"/>
      <stop offset="45%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#2DD4BF" stop-opacity="0.18"/>
    </linearGradient>
  </defs>
  <path d="M 21.88 3.00 L 42.12 3.00 C 55.64 3.00 60.49 3.51 61.00 21.88 L 61.00 42.12 C 61.00 55.64 60.49 60.49 42.12 61.00 L 21.88 61.00 C 8.36 61.00 3.51 60.49 3.00 42.12 L 3.00 21.88 C 3.00 8.36 3.51 3.51 21.88 3.00 Z" fill="url(#bg)" stroke="#2DD4BF" stroke-width="1.2"/>
  <path d="M 22.23 4.00 L 41.77 4.00 C 54.83 4.00 59.51 4.49 60.00 22.23 L 60.00 41.77 C 60.00 54.83 59.51 59.51 41.77 60.00 L 22.23 60.00 C 9.17 60.00 4.49 59.51 4.00 41.77 L 4.00 22.23 C 4.00 9.17 4.49 4.49 22.23 4.00 Z" stroke="url(#rim)" stroke-width="1"/>
  <path d="M18.0 19.5v14.8c0 8.2 6.0 14.5 13.5 14.5 5.1 0 9.6-2.8 11.9-7.1" stroke="#FFFFFF" stroke-width="6.8" stroke-linecap="round"/>
  <path d="M45.0 21.4v12.6" stroke="#F0FDFA" stroke-width="6.6" stroke-linecap="round"/>
  <path d="M34.8 24.8v7.8" stroke="#5EEAD4" stroke-width="4.4" stroke-linecap="round"/>
  <circle cx="54.5" cy="9.5" r="6.2" fill="#FF3B30" stroke="#0D1317" stroke-width="2.4"/>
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
    """Generate optical SVG and PNG icon assets inside icon_dir and return their paths."""
    icon_dir.mkdir(parents=True, exist_ok=True)
    svg_path = icon_dir / f"{PRG_NAME}.svg"
    svg_path.write_text(ICON_SVG, encoding="utf-8")

    symbolic_svg_path = icon_dir / f"{PRG_NAME}-symbolic.svg"
    symbolic_svg_path.write_text(ICON_SYMBOLIC_SVG, encoding="utf-8")

    png_64 = _render_svg_to_png(ICON_SVG, icon_dir / f"{PRG_NAME}.png", 64)
    png_128 = _render_svg_to_png(ICON_SVG, icon_dir / f"{PRG_NAME}-128.png", 128)
    unread_png = _render_svg_to_png(
        ICON_UNREAD_SVG, icon_dir / f"{PRG_NAME}-unread.png", 64
    )

    return {
        "svg": svg_path,
        "symbolic_svg": symbolic_svg_path,
        "png_64": png_64,
        "png_128": png_128,
        "unread_png": unread_png,
    }


def ensure_all_installed_icons(data_dir: Path = DATA_DIR) -> dict[str, Path]:
    """Ensure private tray-icon assets exist under DATA_DIR / 'tray-icons'."""
    tray_dir = ensure_private_dir(data_dir) / "tray-icons"
    return ensure_icons(tray_dir)


def apply_desktop_brand_icons(
    appdir: Path = DESKTOP_APPDIR_PATH,
) -> list[Path]:
    """Replace tray, badge, and window PNG assets inside the extracted Desktop AppDir."""
    if not appdir.is_dir():
        return []
    updated: list[Path] = []
    for rel_path, size in DESKTOP_ICON_TARGETS:
        target = appdir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            os.chmod(target, 0o644)
        svg_source = ICON_MICRO_SVG if size <= 32 else ICON_SVG
        _render_svg_to_png(svg_source, target, size)
        updated.append(target)
    return updated
