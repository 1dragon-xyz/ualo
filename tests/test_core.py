"""Unit tests for UZalo pure helpers, security checks, settings, and icon generation."""

from __future__ import annotations

import hashlib
import json
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from uzalo import __version__

from uzalo.assets import (
    DESKTOP_ICON_TARGETS,
    ICON_SVG,
    apply_desktop_brand_icons,
    ensure_icons,
)
from uzalo.desktop_patches import patch_asar_files, patch_zcall_call_js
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

    def test_patch_zcall_call_js_suppresses_ringing_banner_and_is_idempotent(
        self,
    ) -> None:
        sample = (
            'ipcRenderer.on("zcall-ui-state", (_e, s) => {\n'
            '\tstate = s || {};\n'
            '\tif (state.phase === "ended") {\n'
            '\t\tpushToTalkHeld = false;\n'
            '\t}\n'
            '});\n'
            'function showNetworkNotice(state) {\n'
            '\tconst el = $("networkNotice");\n'
            '\tclearTimeout(networkNoticeTimer);\n'
            '\tnetworkNoticeTimer = null;\n'
            '\tif (state === "stable") {\n'
            '\t\tel.classList.add("hide");\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tif (state === "unstable") {\n'
            '\t\tel.textContent = tr("unstableConnection");\n'
            '\t\tel.classList.remove("hide");\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tif (state === "switching") {\n'
            '\t\tel.textContent = tr("switchingConnection");\n'
            '\t}\n'
            '}\n'
        )
        patched, changed = patch_zcall_call_js(sample)
        self.assertTrue(changed)
        self.assertIn('netState === "stable" || state.phase !== "connected"', patched)
        self.assertIn('showNetworkNotice("stable");\n\t\tpushToTalkHeld = false;', patched)

        patched_again, changed_again = patch_zcall_call_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        with self.assertRaises(ValueError):
            patch_zcall_call_js("function broken() {}")

    def test_patch_asar_files_roundtrip_and_idempotency(self) -> None:
        call_orig = (
            '\tif (state.phase === "ended") {\n'
            '\t\tpushToTalkHeld = false;\n'
            '\t}\n'
            'function showNetworkNotice(state) {\n'
            '\tconst el = $("networkNotice");\n'
            '\tclearTimeout(networkNoticeTimer);\n'
            '\tnetworkNoticeTimer = null;\n'
            '\tif (state === "stable") {\n'
            '\t\tel.classList.add("hide");\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tif (state === "unstable") {\n'
            '\t\tel.textContent = tr("unstableConnection");\n'
            '\t\tel.classList.remove("hide");\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tif (state === "switching") {}\n'
        ).encode("utf-8")
        sibling_bytes = b"sibling-content-unchanged"

        def _entry(rel_offset: int, payload: bytes) -> dict[str, object]:
            digest = hashlib.sha256(payload).hexdigest()
            return {
                "size": len(payload),
                "offset": str(rel_offset),
                "integrity": {
                    "algorithm": "SHA256",
                    "hash": digest,
                    "blockSize": 4194304,
                    "blocks": [digest],
                },
            }

        header = {
            "files": {
                "build": {
                    "files": {
                        "plugins": {
                            "files": {
                                "zcall": {
                                    "files": {
                                        "ui": {
                                            "files": {
                                                "call.js": _entry(0, call_orig),
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "other.txt": _entry(len(call_orig), sibling_bytes),
            }
        }
        header_json = json.dumps(header, separators=(",", ":")).encode("utf-8")
        pad = b"\x00" * ((-len(header_json)) % 4)
        padded = header_json + pad
        pickle_size = 4 + len(padded)
        container_size = pickle_size + 4
        prefix = struct.pack("<IIII", 4, container_size, pickle_size, len(header_json))

        with tempfile.TemporaryDirectory() as tmp:
            asar_path = Path(tmp) / "app.asar"
            asar_path.write_bytes(prefix + padded + call_orig + sibling_bytes)

            def _tx(raw_bytes: bytes) -> tuple[bytes, bool]:
                updated, ch = patch_zcall_call_js(raw_bytes.decode("utf-8"))
                return updated.encode("utf-8"), ch

            changed = patch_asar_files(
                asar_path, {"build/plugins/zcall/ui/call.js": _tx}
            )
            self.assertEqual(changed, ["build/plugins/zcall/ui/call.js"])

            raw_out = asar_path.read_bytes()
            flag, c_sz, p_sz, j_len = struct.unpack("<IIII", raw_out[:16])
            self.assertEqual(flag, 4)
            self.assertEqual(c_sz, p_sz + 4)
            data_off = 8 + c_sz
            out_hdr = json.loads(raw_out[16 : 16 + j_len].decode("utf-8"))

            call_entry = out_hdr["files"]["build"]["files"]["plugins"]["files"][
                "zcall"
            ]["files"]["ui"]["files"]["call.js"]
            call_start = data_off + int(call_entry["offset"])
            call_payload = raw_out[call_start : call_start + call_entry["size"]]
            self.assertIn(b'state.phase !== "connected"', call_payload)
            expected_digest = hashlib.sha256(call_payload).hexdigest()
            self.assertEqual(call_entry["integrity"]["hash"], expected_digest)
            self.assertEqual(call_entry["integrity"]["blocks"], [expected_digest])

            other_entry = out_hdr["files"]["other.txt"]
            other_start = data_off + int(other_entry["offset"])
            other_payload = raw_out[other_start : other_start + other_entry["size"]]
            self.assertEqual(other_payload, sibling_bytes)

            # Second invocation is strictly idempotent
            changed_again = patch_asar_files(
                asar_path, {"build/plugins/zcall/ui/call.js": _tx}
            )
            self.assertEqual(changed_again, [])
            self.assertEqual(asar_path.read_bytes(), raw_out)

    def test_cli_version_flag(self) -> None:
        cli_path = Path(__file__).resolve().parent.parent / "bin" / "uzalo"
        proc = subprocess.run(
            [sys.executable, str(cli_path), "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), f"{APP_NAME} {__version__}")


if __name__ == "__main__":
    unittest.main()
