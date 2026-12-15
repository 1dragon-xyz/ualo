"""Unit tests for UZalo pure helpers, security checks, settings, and icon generation."""

from __future__ import annotations

import stat
import struct
import tempfile
import unittest
from pathlib import Path

from uzalo.assets import (
    DESKTOP_ICON_TARGETS,
    ICON_SVG,
    apply_desktop_brand_icons,
    ensure_icons,
)
from uzalo.config import (
    APP_NAME,
    PRG_NAME,
    SettingsStore,
    is_allowed_zalo_host,
    is_safe_external_url,
    parse_unread_count,
    resolve_unique_download_path,
)


class CoreHelpersTest(unittest.TestCase):
    def test_brand_constants(self) -> None:
        self.assertEqual(APP_NAME, "UZalo")
        self.assertEqual(PRG_NAME, "uzalo")

    def test_allowed_zalo_hosts(self) -> None:
        allowed = [
            "https://chat.zalo.me/",
            "https://id.zalo.me/account/login?continue=https%3A%2F%2Fchat.zalo.me%2F",
            "https://stc-zlogin.zdn.vn/images/qr.png",
            "https://zaloapp.com/some/path",
            "https://f1.zadn.vn/media/file",
            "about:blank",
            "blob:https://chat.zalo.me/550e8400-e29b-41d4-a716-446655440000",
        ]
        for uri in allowed:
            with self.subTest(uri=uri):
                self.assertTrue(is_allowed_zalo_host(uri))

        rejected = [
            "",
            "https://evilzalo.me/",
            "https://zalo.me.evil.com/",
            "https://google.com/",
            "https://zalo.me/pc",
            "https://www.zalo.me/pc/",
            "https://zalo.me/download/zalo-pc",
            "zalo://call",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "data:text/html,<script>alert(1)</script>",
            "blob:https://evil.com/550e8400",
        ]
        for uri in rejected:
            with self.subTest(uri=uri):
                self.assertFalse(is_allowed_zalo_host(uri))

    def test_safe_external_urls(self) -> None:
        self.assertTrue(is_safe_external_url("https://github.com/"))
        self.assertTrue(is_safe_external_url("http://localhost:3000/test"))
        self.assertFalse(is_safe_external_url("javascript:alert(1)"))
        self.assertFalse(is_safe_external_url("file:///home/user/.ssh/id_rsa"))
        self.assertFalse(is_safe_external_url("data:text/plain,hi"))
        self.assertFalse(is_safe_external_url(""))

    def test_resolve_unique_download_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dl_dir = Path(tmp)

            # Sanitizes traversal and backslashes
            p1 = resolve_unique_download_path(dl_dir, "../../etc/passwd")
            self.assertEqual(p1, dl_dir / "passwd")

            p2 = resolve_unique_download_path(dl_dir, r"C:\fakepath\report.pdf")
            self.assertEqual(p2, dl_dir / "report.pdf")

            # Strips leading dots & handles empty
            self.assertEqual(
                resolve_unique_download_path(dl_dir, "...secret"), dl_dir / "secret"
            )
            self.assertEqual(
                resolve_unique_download_path(dl_dir, ""), dl_dir / "uzalo-download"
            )

            # Collision numbering
            (dl_dir / "photo.png").write_bytes(b"1")
            next1 = resolve_unique_download_path(dl_dir, "photo.png")
            self.assertEqual(next1, dl_dir / "photo (1).png")
            next1.write_bytes(b"2")
            next2 = resolve_unique_download_path(dl_dir, "photo.png")
            self.assertEqual(next2, dl_dir / "photo (2).png")

    def test_parse_unread_count(self) -> None:
        self.assertEqual(parse_unread_count("(3) Zalo"), 3)
        self.assertEqual(parse_unread_count("(99+) Zalo Web"), 99)
        self.assertEqual(parse_unread_count("Zalo - Đăng nhập"), 0)
        self.assertEqual(parse_unread_count(""), 0)

    def test_settings_store_permissions_and_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp) / "cfg"
            store = SettingsStore(config_dir=cfg_dir)
            dir_mode = stat.S_IMODE(cfg_dir.stat().st_mode)
            self.assertEqual(dir_mode, 0o700)

            store.settings.focus_mode = True
            store.settings.dark_mode = False
            store.settings.zoom_level = 1.25
            store.save()

            file_mode = stat.S_IMODE(store.path.stat().st_mode)
            self.assertEqual(file_mode, 0o600)

            reloaded = SettingsStore(config_dir=cfg_dir)
            self.assertTrue(reloaded.settings.focus_mode)
            self.assertFalse(reloaded.settings.dark_mode)
            self.assertEqual(reloaded.settings.zoom_level, 1.25)

            # Corrupt JSON falls back cleanly to defaults
            store.path.write_text("{bad json", encoding="utf-8")
            recovered = SettingsStore(config_dir=cfg_dir)
            self.assertTrue(recovered.settings.lite_mode)
            self.assertTrue(recovered.settings.dark_mode)

    def test_ensure_icons_outputs_valid_png_and_ubuntu_brand(self) -> None:
        self.assertIn("#E95420", ICON_SVG)
        self.assertIn("#77216F", ICON_SVG)
        with tempfile.TemporaryDirectory() as tmp:
            out = ensure_icons(Path(tmp))
            self.assertEqual(out["svg"].name, "uzalo.svg")
            self.assertEqual(out["png_64"].name, "uzalo.png")
            self.assertEqual(out["png_128"].name, "uzalo-128.png")
            self.assertEqual(out["unread_png"].name, "uzalo-unread.png")
            self.assertTrue(out["svg"].is_file())
            for key in ("png_64", "png_128", "unread_png"):
                data = out[key].read_bytes()
                self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_apply_desktop_brand_icons_produces_badge_compatible_pngs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            appdir = Path(tmp)
            updated = apply_desktop_brand_icons(appdir)
            self.assertEqual(len(updated), len(DESKTOP_ICON_TARGETS))
            for rel_path, expected_size in DESKTOP_ICON_TARGETS:
                target = appdir / rel_path
                self.assertTrue(target.is_file(), f"Missing {target}")
                data = target.read_bytes()
                self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertEqual(data[12:16], b"IHDR")
                width, height, bit_depth, color_type, _comp, _filt, interlace = (
                    struct.unpack(">IIBBBBB", data[16:29])
                )
                self.assertEqual(width, expected_size)
                self.assertEqual(height, expected_size)
                self.assertEqual(bit_depth, 8)
                self.assertIn(color_type, (2, 6))
                self.assertEqual(interlace, 0)


if __name__ == "__main__":
    unittest.main()
