"""Unit tests for Ualo pure helpers, security checks, settings, and optical icon generation."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from uzalo import __version__
from uzalo.app import (
    LaunchError,
    _WebCrashBackoff,
    _apply_mode_cli,
    _apply_snooze_cli,
    _build_chrome_platform_flags,
    _build_recovery_command,
    _decide_web_navigation_action,
    _detect_display_server,
    _format_recovery_message,
    _handle_desktop_call_launch_result,
    _launch_chrome_checked,
    _launch_chrome_mode,
    _launch_desktop_checked,
    _launch_desktop_mode,
    _quit_running_instance,
    _resolve_desktop_launch,
    _resolve_install_script_path,
    _spawn_detached,
    main as app_main,
)
from uzalo.assets import (
    DESKTOP_ICON_TARGETS,
    ICON_MICRO_SVG,
    ICON_SVG,
    ICON_SYMBOLIC_SVG,
    ICON_UNREAD_SVG,
    apply_desktop_brand_icons,
    ensure_icons,
)
from uzalo.attention import (
    AttentionEngine,
    InboxStore,
    list_recent_vip_candidates,
    next_checkin_epoch,
    normalize_match_text,
    parse_checkin_times,
    parse_csv_terms,
)
from uzalo.config import (
    APP_NAME,
    PRG_NAME,
    AttentionSettings,
    SettingsStore,
    is_allowed_zalo_host,
    is_safe_external_url,
    parse_unread_count,
    resolve_unique_download_path,
)
from uzalo.desktop_patches import (
    _ZCALL_SETUP_TIMEOUT_NEW,
    _ZCALL_SETUP_TIMEOUT_OLD,
    patch_asar_files,
    patch_build_main_js,
    patch_compact_app_js,
    patch_launcher_badge_js,
    patch_main_dist_js,
    patch_preload_render_js,
    patch_tray_badge_js,
    patch_tray_host_js,
    patch_tray_menu_js,
    patch_tray_menu_locale_json,
    patch_zcall_binary_setup_timeout,
    patch_zcall_call_js,
    patch_zcall_incoming_js,
    patch_zcall_window_js,
)
from uzalo.injected import build_bridge_js
from uzalo.telemetry import record_feature_event
from uzalo.ui_attention import run_attention_ui_smoke_test


class CoreHelpersTest(unittest.TestCase):
    def test_brand_constants(self) -> None:
        self.assertEqual(APP_NAME, "Ualo")
        self.assertEqual(PRG_NAME, "ualo")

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
                resolve_unique_download_path(dl_dir, ""), dl_dir / "ualo-download"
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
        self.assertIn("#14B8A6", ICON_SVG)
        self.assertIn("#0F766E", ICON_SVG)
        self.assertIn("#115E59", ICON_SVG)
        self.assertIn("#2DD4BF", ICON_SVG)
        self.assertIn("#0D9488", ICON_MICRO_SVG)
        self.assertIn("#2DD4BF", ICON_MICRO_SVG)
        self.assertIn("currentColor", ICON_SYMBOLIC_SVG)
        self.assertIn("#FF3B30", ICON_UNREAD_SVG)
        self.assertNotIn("#0068FF", ICON_SVG.upper())
        with tempfile.TemporaryDirectory() as tmp:
            out = ensure_icons(Path(tmp))
            self.assertEqual(out["svg"].name, "ualo.svg")
            self.assertEqual(out["symbolic_svg"].name, "ualo-symbolic.svg")
            self.assertEqual(out["png_64"].name, "ualo.png")
            self.assertEqual(out["png_128"].name, "ualo-128.png")
            self.assertEqual(out["unread_png"].name, "ualo-unread.png")
            self.assertTrue(out["svg"].is_file())
            self.assertTrue(out["symbolic_svg"].is_file())
            for key in ("png_64", "png_128", "unread_png"):
                data = out[key].read_bytes()
                self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

            # Guard against dark-on-dark dock invisibility (WCAG 1.4.11 >= 3:1 vs Yaru #262626)
            import re
            import gi

            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import GdkPixbuf

            def _rel_lum(rgb: tuple[float, float, float]) -> float:
                def _ch(v: float) -> float:
                    s = v / 255.0
                    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

                return 0.2126 * _ch(rgb[0]) + 0.7152 * _ch(rgb[1]) + 0.0722 * _ch(rgb[2])

            def _tile_contrast_vs_yaru(png_path: Path) -> float:
                pb = GdkPixbuf.Pixbuf.new_from_file(str(png_path))
                w, h = pb.get_width(), pb.get_height()
                raw = pb.get_pixels()
                rs = pb.get_rowstride()
                nc = pb.get_n_channels()
                samples = []
                x0, x1 = max(2, w // 8), max(3, w - w // 8)
                ys = (max(2, h // 8), max(2, h // 8 + 1), max(2, h - h // 8 - 1))
                for x in range(x0, x1):
                    for y in ys:
                        off = y * rs + x * nc
                        if nc == 4 and raw[off + 3] <= 200:
                            continue
                        samples.append((raw[off], raw[off + 1], raw[off + 2]))
                self.assertGreater(len(samples), 0)
                mean_rgb = tuple(sum(c[i] for c in samples) / len(samples) for i in range(3))
                lum_tile = _rel_lum(mean_rgb)
                lum_yaru = _rel_lum((38.0, 38.0, 38.0))
                return (max(lum_tile, lum_yaru) + 0.05) / (min(lum_tile, lum_yaru) + 0.05)

            display_contrast = _tile_contrast_vs_yaru(out["png_64"])
            self.assertGreaterEqual(
                display_contrast,
                3.0,
                f"Display icon tile too dark against Ubuntu Yaru #262626: {display_contrast:.2f}:1",
            )

            # Verify micro (32px) tile contrast too
            appdir_tmp = Path(tmp) / "appdir"
            appdir_tmp.mkdir()
            apply_desktop_brand_icons(appdir_tmp)
            micro_contrast = _tile_contrast_vs_yaru(appdir_tmp / "app/pc-dist/favicon-32x32.png")
            self.assertGreaterEqual(
                micro_contrast,
                3.0,
                f"Micro icon tile too dark against Ubuntu Yaru #262626: {micro_contrast:.2f}:1",
            )

            # Enforce SVG parity between assets/brand/*.svg and uzalo/assets.py
            brand_dir = Path(__file__).resolve().parent.parent / "assets" / "brand"
            norm = lambda s: re.sub(r">\s+<", "><", s.strip())
            for fn, expected_svg in (
                ("mark-display.svg", ICON_SVG),
                ("mark.svg", ICON_SVG),
                ("mark-micro.svg", ICON_MICRO_SVG),
                ("mark-symbolic.svg", ICON_SYMBOLIC_SVG),
                ("mark-unread.svg", ICON_UNREAD_SVG),
            ):
                disk_svg = (brand_dir / fn).read_text(encoding="utf-8")
                self.assertEqual(norm(disk_svg), norm(expected_svg), f"SVG drift in {fn}")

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
        cli_path = Path(__file__).resolve().parent.parent / "bin" / "ualo"
        proc = subprocess.run(
            [sys.executable, str(cli_path), "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), f"{APP_NAME} {__version__}")

    def test_resolve_desktop_launch_exports_chrome_desktop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_apprun = Path(tmp) / "AppRun"
            fake_apprun.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake_apprun.chmod(0o755)
            fake_appdir = Path(tmp)
            with (
                mock.patch("uzalo.app.DESKTOP_APPRUN_PATH", fake_apprun),
                mock.patch("uzalo.app.DESKTOP_APPDIR_PATH", fake_appdir),
            ):
                resolved = _resolve_desktop_launch()
            self.assertIsNotNone(resolved)
            exe, env = resolved  # type: ignore[misc]
            self.assertEqual(exe, fake_apprun)
            self.assertEqual(env["ZALO_DESKTOP_FILE"], "ualo.desktop")
            self.assertEqual(env["CHROME_DESKTOP"], "ualo.desktop")
            self.assertEqual(env["UALO_VERSION"], f"v{__version__}")

    def test_patch_build_main_js_preserves_app_name_and_is_idempotent(self) -> None:
        sample = (
            'const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, screen, dialog, shell } = require("electron");\n'
            'const path = require("path");\n'
            'const fs = require("fs");\n'
            'const appDir = fs.existsSync(path.join(__dirname, "..", "app")) ? path.join(__dirname, "..", "app") : path.join(path.dirname(process.execPath), "app");\n'
            'app.setName("Zalo");\n'
            'if (!process.env.CHROME_DESKTOP) {\n'
            '\t\tprocess.env.CHROME_DESKTOP = isFlatpak ? `${process.env.FLATPAK_ID || "net.vietnamlinuxfamily.zalo_for_linux"}.desktop` : "zalo.desktop";\n'
            '}\n'
            'function updateTrayVisibilityMenu() {\n'
            '\tconst contextMenu = Menu.buildFromTemplate(buildTrayMenuTemplate({\n'
            '\t\tlocale: trayLocale,\n'
            '\t}));\n'
            '}\n'
            'app.on("second-instance", () => {\n'
            '\tstartHidden.release();\n'
            '});\n'
            'app.on("browser-window-created", () => {});\n'
            'app.once("ready", () => {\n'
            '\tif (fs.existsSync(iconPath)) {\n'
            '\t\ttry {\n'
            '\t\t\ttray = new Tray(iconPath);\n'
            '\t\t\ttray.setToolTip("Zalo");\n'
            '\t\t\ttray.on("click", showMainWindow);\n'
            '\t\t\ttray.on("double-click", showMainWindow);\n'
            '\t\t\tupdateTrayVisibilityMenu();\n'
            '\t\t} catch (e) {\n'
            '\t\t\tconsole.error("Tray init failed:", e);\n'
            '\t\t}\n'
            '\t}\n'
            '\tupdateTrayVisibilityMenu();\n'
            '\tzcall.start({});\n'
            '});\n'
        )
        patched, changed = patch_build_main_js(sample)
        self.assertTrue(changed)
        self.assertIn('shell, powerMonitor } = require("electron");', patched)
        self.assertIn('app.setName("Zalo");', patched)
        self.assertIn('app.setMaxListeners(30);', patched)
        self.assertIn('(process.env.ZALO_DESKTOP_FILE || "ualo.desktop")', patched)
        self.assertIn('function createOrRebuildTray(reason)', patched)
        self.assertIn('tray.setToolTip("Ualo");', patched)
        self.assertIn('rebuildTray: createOrRebuildTray', patched)
        self.assertIn('powerMonitor,', patched)
        self.assertIn('uzalo-attention.js', patched)
        self.assertIn('uzaloAttention.getTrayMenuItems', patched)
        self.assertIn('getMainWindow: () => mainWindow', patched)
        self.assertIn('showMainWindow();', patched)

        patched_again, changed_again = patch_build_main_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        with self.assertRaises(ValueError):
            patch_build_main_js('app.setName("Zalo");')

    def test_patch_tray_menu_and_preload_are_idempotent(self) -> None:
        menu_sample = (
            "function buildTrayMenuTemplate({ locale, visible, devModeItems = [], onToggleVisibility, onQuit } = {}) {\n"
            "\treturn [\n"
            "\t\t{ label: visible ? t('hide') : t('show') },\n"
            "\t\t...devModeItems,\n"
            "\t\t{ label: t('quit') }\n"
            "\t];\n"
            "}\n"
        )
        patched_menu, ch_m = patch_tray_menu_js(menu_sample)
        self.assertTrue(ch_m)
        self.assertIn("attentionItems = []", patched_menu)
        self.assertFalse(patch_tray_menu_js(patched_menu)[1])

        locale_sample = '{"tray-menu.show":{"vi":"Mở Zalo","en":"Open Zalo"},"tray-menu.hide":{"vi":"Ẩn Zalo","en":"Hide Zalo"}}'
        patched_loc, ch_l = patch_tray_menu_locale_json(locale_sample)
        self.assertTrue(ch_l)
        self.assertIn('"Mở Ualo"', patched_loc)
        self.assertIn('"Hide Ualo"', patched_loc)
        self.assertFalse(patch_tray_menu_locale_json(patched_loc)[1])

        preload_sample = "/* zalo-language-main-transport */\nconsole.log('ok');\n"
        patched_pre, ch_p = patch_preload_render_js(preload_sample)
        self.assertTrue(ch_p)
        self.assertIn("__uzaloAttentionBridge", patched_pre)
        self.assertIn("uzalo-attention:v1-notify", patched_pre)
        self.assertFalse(patch_preload_render_js(patched_pre)[1])

    def test_patch_launcher_badge_js_and_no_recursion_via_node(self) -> None:
        sample = (
            '"use strict";\n'
            'const { execFile } = require("child_process");\n'
            'const DBUS_OBJECT_PATH = "/com/canonical/Unity/LauncherEntry";\n'
            'const DBUS_SIGNAL = "com.canonical.Unity.LauncherEntry.Update";\n'
            'let _app = null;\n'
            'let _lastCount = 0;\n'
            'let _gdbusAvailable = null;\n'
            'let _desktopFiles = null;\n'
            'function register({ app, ipcMain }) {\n'
            '\t_app = app;\n'
            '\tif (process.platform !== "linux") return;\n'
            '\t_desktopFiles = getDesktopFiles(app);\n'
            '\ttry {\n'
            '\t\tif (app.setDesktopName) {\n'
            '\t\t\tapp.setDesktopName("zalo");\n'
            '\t\t}\n'
            '\t} catch (_) {}\n'
            '\tipcMain.on("zalo-notification-badge-count", (_event, rawCount) => {\n'
            '\t\tsetCount(rawCount);\n'
            '\t});\n'
            '}\n'
            'function setCount(rawCount) {\n'
            '\tconst count = normalizeCount(rawCount);\n'
            '\tif (count === _lastCount) return;\n'
            '\t_lastCount = count;\n'
            '\ttry {\n'
            '\t\tif (_app && _app.setBadgeCount) {\n'
            '\t\t\t_app.setBadgeCount(count);\n'
            '\t\t}\n'
            '\t} catch (_) {}\n'
            '\tpublishUnityBadge(count);\n'
            '}\n'
            'function publishUnityBadge(count) {\n'
            '\tconst payload = `{ \'count\': <int64 ${count}> }`;\n'
            '\tgetDesktopFiles(_app).forEach((d) => execFile("gdbus", [d, payload], {}, () => {}));\n'
            '}\n'
            'function normalizeCount(n) { return Math.max(0, Number.parseInt(n, 10) || 0); }\n'
            'function getDesktopFiles() { return [process.env.ZALO_DESKTOP_FILE || "ualo.desktop"]; }\n'
            'module.exports = { register };\n'
        )
        patched, changed = patch_launcher_badge_js(sample)
        self.assertTrue(changed)
        self.assertIn(
            'app.setDesktopName(process.env.ZALO_DESKTOP_FILE || "ualo.desktop");',
            patched,
        )
        patched_again, changed_again = patch_launcher_badge_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        node_bin = shutil.which("node")
        if node_bin:
            driver = (
                "const vm = require('vm'), assert = require('assert');\n"
                "const execCalls = [], badgeCalls = []; let ipcCb = null; let desktopName = null;\n"
                "const app = {\n"
                "  setDesktopName: (n) => { desktopName = n; },\n"
                "  setBadgeCount: (c) => { badgeCalls.push(c); return true; }\n"
                "};\n"
                "const ipcMain = { on: (ch, cb) => { if (ch === 'zalo-notification-badge-count') ipcCb = cb; } };\n"
                "const mod = { exports: {} };\n"
                "const req = (name) => name === 'child_process' ? { execFile: (_c, args, _o, cb) => { execCalls.push(args); cb && cb(null); } } : require(name);\n"
                "vm.runInNewContext("
                + json.dumps(patched)
                + ", { module: mod, exports: mod.exports, require: req, process: { ...process, platform: 'linux', env: { ...process.env, ZALO_DESKTOP_FILE: 'ualo.desktop' } } });\n"
                "mod.exports.register({ app, ipcMain });\n"
                "assert.strictEqual(desktopName, 'ualo.desktop');\n"
                "app.setBadgeCount(4);\n"
                "assert.deepStrictEqual(badgeCalls, [4]);\n"
                "assert.strictEqual(execCalls.length, 1);\n"
                "ipcCb(null, 2);\n"
                "assert.deepStrictEqual(badgeCalls, [4, 2]);\n"
                "assert.strictEqual(execCalls.length, 2);\n"
            )
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_patch_tray_badge_js_updates_tooltip_and_is_idempotent(self) -> None:
        sample = (
            'let _tray = null, _nativeImage = null, _iconPath = null, _baseBuffer = null, _lastCount = 0;\n'
            'const renderTrayBadge = (_buf, c) => Buffer.from("badge-" + c);\n'
            'function register({ app, tray, nativeImage, iconPath }) {\n'
            '\t_tray = tray; _nativeImage = nativeImage; _iconPath = iconPath; _baseBuffer = Buffer.from("base");\n'
            '\tapp.setBadgeCount = (c) => { setCount(c); return true; };\n'
            '}\n'
            'function setCount(rawCount) {\n'
            '\tconst count = Number.parseInt(rawCount, 10) || 0;\n'
            '\tif (count === _lastCount) return;\n'
            '\t_lastCount = count;\n'
            '\t_tray.setImage(count > 0 ? _nativeImage.createFromBuffer(renderTrayBadge(_baseBuffer, count)) : _iconPath);\n'
            '}\n'
            'module.exports = { register };\n'
        )
        patched, changed = patch_tray_badge_js(sample)
        self.assertTrue(changed)
        self.assertIn('_tray.setToolTip(count > 0 ? `Ualo (${count} chưa đọc)` : "Ualo");', patched)
        self.assertIn('function rebindTray(nextTray)', patched)
        self.assertIn('module.exports = { register, rebindTray };', patched)
        patched_again, changed_again = patch_tray_badge_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        node_bin = shutil.which("node")
        if node_bin:
            driver = (
                "const vm = require('vm'), assert = require('assert');\n"
                "const makeTray = () => ({ imgs: [], tips: [], isDestroyed: () => false, setImage(i){ this.imgs.push(i); }, setToolTip(t){ this.tips.push(t); } });\n"
                "const t1 = makeTray(), t2 = makeTray();\n"
                "const app = {};\n"
                "const nativeImage = { createFromBuffer: (b) => b.toString() };\n"
                "const mod = { exports: {} }, g = {};\n"
                "vm.runInNewContext("
                + json.dumps(patched)
                + ", { module: mod, exports: mod.exports, Buffer, global: g });\n"
                "mod.exports.register({ app, tray: t1, nativeImage, iconPath: '/tmp/icon.png' });\n"
                "app.setBadgeCount(4);\n"
                "assert.deepStrictEqual(t1.imgs, ['badge-4']);\n"
                "assert.deepStrictEqual(t1.tips, ['Ualo (4 chưa đọc)']);\n"
                "mod.exports.rebindTray(t2);\n"
                "assert.deepStrictEqual(t2.imgs, ['badge-4']);\n"
                "assert.deepStrictEqual(t2.tips, ['Ualo (4 chưa đọc)']);\n"
                "assert.strictEqual(g.__uzaloRebindTrayBadge, mod.exports.rebindTray);\n"
            )
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_patch_zcall_incoming_and_window_js(self) -> None:
        incoming_sample = (
            '"use strict";\n'
            'const path = require("path");\n'
            'const translate = (k) => k;\n'
            'let win = null;\n'
            'let ready = false, pending = null, onUserClose = null, locale = "vi";\n'
            'function show(state, assetsDir) {\n'
            '\tconst { BrowserWindow } = require("electron");\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setBounds(place(state));\n'
            '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tready = false;\n'
            '\tconst notice = win = new BrowserWindow({\n'
            '\t\tshow: false,\n'
            '\t\ttitle: "Zalo: " + translate("incoming"),\n'
            '\t});\n'
            '\tnotice.webContents.on("did-finish-load", () => {\n'
            '\t\tnotice.showInactive();\n'
            "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
            "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
            '\t\tnotice.setAlwaysOnTop(true);\n'
            '\t\tnotice.moveTop();\n'
            '\t\tnotice.flashFrame(true);\n'
            '\t});\n'
            '\tnotice.on("close", () => {\n'
            '\t\t// The engine-driven close() clears `win` first; reaching here with the\n'
            '\t\t// notice still current means the user closed it, which declines the call.\n'
            '\t\tif (win !== notice) return;\n'
            '\t});\n'
            '\tnotice.on("closed", () => {\n'
            '\t\tif (win !== notice) return;\n'
            '\t});\n'
            '}\n'
            'function close() {\n'
            '}\n'
            'function setLocale(nextLocale) {\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setTitle("Zalo: " + translate("incoming"));\n'
            '\t}\n'
            '}\n'
            'function isOpen() {\n'
            '\treturn !!(win && !win.isDestroyed());\n'
            '}\n'
            'module.exports = {\n'
            '\tshow,\n'
            '\tclose,\n'
            '\tisOpen,\n'
            '\tsetLocale,\n'
            '\tsetOnUserClose\n'
            '};\n'
        )
        patched_inc, ch_inc = patch_zcall_incoming_js(incoming_sample)
        self.assertTrue(ch_inc)
        self.assertIn("evaluateIncomingCall", patched_inc)
        self.assertIn("silentIncoming", patched_inc)
        self.assertIn("silentCallerSig", patched_inc)
        self.assertIn("notice.showInactive();", patched_inc)
        self.assertIn("notice.show();", patched_inc)
        self.assertIn("notice.focus();", patched_inc)
        self.assertIn('urgency: "critical"', patched_inc)
        self.assertIn("function notifyMissed(state, assetsDir)", patched_inc)
        self.assertIn("function notifyOutgoingFailure(state, statusCode, assetsDir)", patched_inc)
        self.assertIn('"Ualo: " + translate("incoming")', patched_inc)
        self.assertFalse(patch_zcall_incoming_js(patched_inc)[1])

        window_sample = (
            'const CLOSE_DELAY_MS = 1500;\n'
            'const incoming = require("./incoming");\n'
            '// Closing the incoming notice without answering declines the call.\n'
            'incoming.setOnUserClose(() => send({ action: "reject" }));\n'
            'let closeTimer = null;\n'
            'async function onEngineMessage(m) {\n'
            '\tif (m.type === "state") {\n'
            '\t\tif (m.phase === "incoming") {\n'
            '\t\t\t// The Rust engine has already applied the missing-device policy.\n'
            '\t\t\tlastState = m;\n'
            '\t\t\tif (!incoming.isOpen()) camStartOff = false;\n'
            '\t\t\tincoming.show(m, ASSETS_DIR);\n'
            '\t\t\treturn;\n'
            '\t\t}\n'
            '\t\tif (incoming.isOpen()) {\n'
            '\t\t\tincoming.close();\n'
            '\t\t\t// Missed or declined before answering: nothing else to show.\n'
            '\t\t\tif (m.phase === "ended") {\n'
            '\t\t\t\tlastState = null;\n'
            '\t\t\t\tcamStartOff = false;\n'
            '\t\t\t\treturn;\n'
            '\t\t\t}\n'
            '\t\t}\n'
            '\t\tw.setTitle("Zalo Call - " + (m.name || "Zalo"));\n'
            '\t} else if (m.type === "close") {\n'
            '\t\tcamStartOff = false;\n'
            '\t\tif (incoming.isOpen()) incoming.close();\n'
            '\t\tpushState({\n'
            '\t\t\t...lastState,\n'
            '\t\t\tphase: "ended",\n'
            '\t\t\tstatusCode: m.statusCode || "ended",\n'
            '\t\t\tstatusParams: m.statusParams || {}\n'
            '\t\t});\n'
            '\t\tcloseTimer = setTimeout(() => {\n'
            '\t\t\tlastState = null;\n'
            '\t\t\tif (win && !win.isDestroyed()) win.destroy();\n'
            '\t\t}, CLOSE_DELAY_MS);\n'
            '\t}\n'
            '}\n'
            'function registerHandlers() {\n'
            '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n'
            '\t\tif (!isIncomingPage(event)) return;\n'
            '\t});\n'
            '\tipcMain.on("zcall-ui-action", (event, action) => {\n'
            '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {}\n'
            '\t});\n'
            '}\n'
        )
        patched_win, ch_win = patch_zcall_window_js(window_sample)
        self.assertTrue(ch_win)
        self.assertIn("incoming.notifyMissed(missed, ASSETS_DIR)", patched_win)
        self.assertIn("incoming.notifyOutgoingFailure(prevState, closeCode, ASSETS_DIR)", patched_win)
        self.assertIn("FAILURE_CLOSE_DELAY_MS = 4500", patched_win)
        self.assertIn("incomingDismissedByUser = true;", patched_win)
        self.assertIn('w.setTitle("Ualo Call - " + (m.name || "Ualo"));', patched_win)
        self.assertFalse(patch_zcall_window_js(patched_win)[1])

        node_bin = shutil.which("node")
        if node_bin:
            # Verify via VM that remote hangup triggers notifyMissed once, while accept/reject does not
            vm_driver = (
                "const vm = require('vm'), assert = require('assert');\n"
                "const missed = []; let isOpen = false; let closeCb = null;\n"
                "const ipcListeners = {};\n"
                "const ctx = {\n"
                "  ASSETS_DIR: '/tmp/assets', lastState: null, camStartOff: false,\n"
                "  win: { isDestroyed: () => false, setTitle: () => {}, destroy: () => {} },\n"
                "  setTimeout: () => 1, clearTimeout: () => {},\n"
                "  ensureWindow: () => ctx.win, pushState: () => {}, enterVideoMode: () => {}, send: () => {},\n"
                "  isIncomingPage: () => true,\n"
                "  ipcMain: { on: (c, fn) => { ipcListeners[c] = fn; } },\n"
                "  require: (m) => m === './incoming' ? {\n"
                "    setOnUserClose: (fn) => { closeCb = fn; },\n"
                "    isOpen: () => isOpen,\n"
                "    show: () => { isOpen = true; },\n"
                "    close: () => { isOpen = false; },\n"
                "    notifyMissed: (st) => { missed.push(st); },\n"
                "    notifyOutgoingFailure: () => {},\n"
                "  } : { createStore: () => ({}) }\n"
                "};\n"
                "vm.runInNewContext("
                + json.dumps(patched_win)
                + ", ctx);\n"
                "(async () => {\n"
                "  ctx.registerHandlers();\n"
                "  await ctx.onEngineMessage({ type: 'state', phase: 'incoming', name: 'Caller A', video: false });\n"
                "  await ctx.onEngineMessage({ type: 'state', phase: 'ended' });\n"
                "  assert.strictEqual(missed.length, 1);\n"
                "  assert.strictEqual(missed[0].name, 'Caller A');\n"
                "  await ctx.onEngineMessage({ type: 'state', phase: 'incoming', name: 'Caller B', video: true });\n"
                "  ipcListeners['zcall-ui-action']({}, { action: 'reject' });\n"
                "  await ctx.onEngineMessage({ type: 'close' });\n"
                "  assert.strictEqual(missed.length, 1);\n"
                "  await ctx.onEngineMessage({ type: 'state', phase: 'incoming', name: 'Caller C', video: true });\n"
                "  ipcListeners['zcall-incoming-answer']({}, { camStartOff: false });\n"
                "  await ctx.onEngineMessage({ type: 'state', phase: 'ended' });\n"
                "  assert.strictEqual(missed.length, 1);\n"
                "})().catch((e) => { console.error(e); process.exit(1); });\n"
            )
            proc = subprocess.run(
                [node_bin, "-e", vm_driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_patch_main_dist_js_preserves_markers_and_is_idempotent(self) -> None:
        sample = (
            "// ZALO LINUX MAIN BADGE IPC START\n"
            "  const { execFile } = require('child_process');\n"
            "  let _desktopFiles = null;\n"
            "  if (app.setDesktopName) { app.setDesktopName('zalo'); }\n"
            "// ZALO LINUX MAIN BADGE IPC END\n"
            'const req1 = \'if("darwin"!==process.platform){this.isAppSigned=!1;return!1;}\';\n'
            "const req2 = 'process.env.TMPDIR';\n"
            'const ki={createNotification:async(e,t,n={})=>{'
            'const{body:r,icon:i,tag:a,silent:s}=n;if(a){const e=Ci.get(a);e&&Mi(e)}'
            'const c=Oi.createNotiId(),l=await Oi.resolveIcon(i)||"",'
            'u=new o.Notification({title:t,body:r,icon:l,silent:s});'
            'return u.on("click",()=>{Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}),'
            'u.on("show",()=>{Oi.sendIpcToRenderer(wi.ON_SHOW,Pi(c,a))}),'
            'u.on("failed",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a,!0)),Li(Ci,Di,Ni,c))}),'
            'u.on("close",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a)),Li(Ci,Di,Ni,c))}),'
            '((e,t,n,r,i,o)=>{n.set(r,i),o&&(e.set(o,r),t.set(r,o))})(Ci,Di,Ni,c,u,a),u.show(),c}};\n'
            "function en(e,t=!1){if(e){e.show();}}\n"
            'if("darwin"===process.platform)e.path="x";else if("linux"===process.platform)e.name="zalo",e.path=process.env.APPIMAGE||i.getPath("exe"),e.isHidden=!0;\n'
            'function w(){return c.zsymb(15,"0aaJYS",["create notiWin","olRJAQ"]),_}\n'
            "const exp={onSuccessUpdate:function(){_.isVisible()||_.showInactive()}};\n"
            'switch(e.type){case"sendSignal":N.webContents.send("call-send-signal",e.command,e.data);break;}\n'
            'e.on("call-send-to-native",(e,t)=>{t._optional?delete t._optional:Z(),C(t)})\n'
        )
        patched, changed = patch_main_dist_js(sample)
        self.assertTrue(changed)
        self.assertIn('if("darwin"!==process.platform){this.isAppSigned=!1;return!1;}', patched)
        self.assertIn("process.env.TMPDIR", patched)
        self.assertIn("app.setDesktopName(process.env.ZALO_DESKTOP_FILE || 'ualo.desktop');", patched)
        self.assertIn("global.__uzaloPlayNotifySound", patched)
        self.assertIn("global.__uzaloFocusMainWindow", patched)
        self.assertIn("global.__uzaloAttention", patched)
        self.assertIn("handleV2Notification", patched)
        self.assertIn('"linux"===process.platform', patched)
        self.assertIn('if("linux"===process.platform)return null;', patched)
        self.assertIn("_&&!_.isDestroyed()&&(_.isVisible()||_.showInactive())", patched)
        self.assertIn("[uzalo-call] recvSignal", patched)
        self.assertIn("r.port=Number(r.port)", patched)

        patched_again, changed_again = patch_main_dist_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        compact_sample = (
            'function A(){return c.zsymb(15,"0aaJYS",["create notiWin","olRJAQ"]),_}\n'
            "const exp={onSuccessUpdate:function(){_.isVisible()||_.showInactive()}};\n"
            'switch(e.type){case"sendSignal":C.webContents.send("call-send-signal",e.command,e.data);break;}\n'
            'e.on("call-send-to-native",(e,t)=>{t._optional?delete t._optional:Q(),w(t)})\n'
        )
        compact_patched, compact_changed = patch_compact_app_js(compact_sample)
        self.assertTrue(compact_changed)
        self.assertIn('if("linux"===process.platform)return null;', compact_patched)
        self.assertIn("_&&!_.isDestroyed()&&(_.isVisible()||_.showInactive())", compact_patched)
        self.assertIn("[uzalo-call] recvSignal", compact_patched)
        self.assertIn("r.port=Number(r.port)", compact_patched)
        self.assertFalse(patch_compact_app_js(compact_patched)[1])

        with self.assertRaises(ValueError):
            patch_main_dist_js("function broken() {}")

    def test_attention_settings_upgrade_and_normalization(self) -> None:
        self.assertEqual(normalize_match_text("  Sếp Đặng   Thuỳ  "), "sep dang thuy")
        self.assertEqual(parse_csv_terms("Sếp An, , sếp an, Mẹ\nAnh"), ["Sếp An", "Mẹ", "Anh"])
        self.assertEqual(parse_checkin_times("17:30, bad, 09:05, 11:30, 17:30"), ["09:05", "11:30", "17:30"])

        att = AttentionSettings.from_dict({"mode": "invalid", "active_coalesce_sec": 999, "vip_contacts": ["VIP A", "vip a"]})
        self.assertEqual(att.mode, "calm")
        self.assertEqual(att.active_coalesce_sec, 120)
        self.assertEqual(att.vip_contacts, ["VIP A"])

        now = datetime(2026, 12, 15, 14, 0, 0)
        self.assertEqual(
            datetime.fromtimestamp(next_checkin_epoch(["11:30", "15:00"], now)).strftime("%Y-%m-%d %H:%M"),
            "2026-12-15 15:00",
        )

    def test_attention_engine_profiles_coalescing_breakthrough_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            store = SettingsStore(config_dir=tmp_path / "cfg")
            inbox = InboxStore(path=tmp_path / "inbox.json")
            engine = AttentionEngine(store, inbox)

            # Active mode coalesces bursts cleanly and honors 8s sound cooldown
            store.settings.attention.mode = "active"
            store.settings.attention.vip_contacts = ["Sếp An"]
            store.save()

            d1 = engine.evaluate_message("Lan", "Tin 1", now_ts=1000)
            self.assertTrue(d1.allow_visual and d1.allow_sound and d1.allow_flash)
            self.assertEqual(d1.urgency, "normal")
            self.assertEqual(d1.item_id, "msg:lan")
            d2 = engine.evaluate_message("Lan", "Tin 2", now_ts=1002)
            self.assertFalse(d2.allow_visual or d2.allow_sound)
            self.assertEqual(d2.urgency, "low")
            self.assertEqual(d2.coalesced_count, 2)
            d_other = engine.evaluate_message("Minh", "Chào", now_ts=1004)
            self.assertTrue(d_other.allow_visual and d_other.allow_flash)
            self.assertFalse(d_other.allow_sound)  # global 8s cooldown
            d3 = engine.evaluate_message("Lan", "Tin 3", now_ts=1012)
            self.assertTrue(d3.allow_visual and d3.allow_sound)
            self.assertEqual(d3.urgency, "normal")
            self.assertIn("(3 tin)", d3.display_title)

            # Calm mode keeps calls non-focus-stealing and suppresses flash for normal chat
            store.settings.attention.mode = "calm"
            store.save()
            self.assertEqual(engine.evaluate_incoming_call("Minh", now_ts=1020).action, "calm")
            d_calm = engine.evaluate_message("Hoa", "Hello", now_ts=1030)
            self.assertTrue(d_calm.allow_visual)
            self.assertEqual(d_calm.urgency, "normal")
            self.assertFalse(d_calm.allow_flash)

            # Deep focus holds routine chat/1st call silently (urgency=low), passes VIP, urgent keywords & 2nd repeat call
            store.settings.attention.mode = "deep_focus"
            store.save()
            d_quiet = engine.evaluate_message("Bình", "Tối đi ăn nhé", now_ts=2000)
            self.assertFalse(d_quiet.allow_visual or d_quiet.allow_sound)
            self.assertTrue(d_quiet.queued_for_digest)
            self.assertEqual(d_quiet.urgency, "low")
            d_quiet_2 = engine.evaluate_message("Bình", "Nhắn thêm", now_ts=2000.5)
            self.assertEqual(d_quiet_2.urgency, "low")
            self.assertIn("(2 tin)", d_quiet_2.display_title)

            d_vip = engine.evaluate_message("sếp an", "Xem giúp file", now_ts=2001)
            self.assertTrue(d_vip.allow_visual and d_vip.allow_sound and d_vip.allow_flash)
            self.assertEqual(d_vip.priority, "vip")
            self.assertEqual(d_vip.urgency, "normal")

            d_urgent = engine.evaluate_message("Bình", "Việc GẤP cần ký ngay", now_ts=2002)
            self.assertTrue(d_urgent.allow_visual and d_urgent.allow_sound and d_urgent.urgent)
            self.assertEqual(d_urgent.priority, "critical")
            self.assertEqual(d_urgent.urgency, "critical")

            c1 = engine.evaluate_incoming_call("Nam", now_ts=2010)
            self.assertEqual(c1.action, "silent")
            m1 = engine.evaluate_missed_call("Nam", video=True, now_ts=2015)
            self.assertFalse(m1.allow_visual)
            self.assertEqual(m1.urgency, "low")
            self.assertEqual(m1.item_id, "call:nam")
            c2 = engine.evaluate_incoming_call("Nam", now_ts=2060)  # 2nd call within 180s
            self.assertEqual(c2.action, "calm")
            self.assertTrue(c2.is_repeat_breakthrough)

            # Priority ordering: critical -> missed_call -> vip -> normal
            items = inbox.list_items()
            self.assertGreaterEqual(len(items), 4)
            self.assertEqual(items[0]["priority"], "critical")
            inbox_mode = stat.S_IMODE(inbox.path.stat().st_mode)
            self.assertEqual(inbox_mode, 0o600)

            # Digest fires once at matching HH:MM and skips duplicates in same slot
            slot_dt = datetime(2026, 12, 15, 11, 30, 5)
            dig1 = engine.check_due_digest(slot_dt)
            self.assertIsNotNone(dig1)
            self.assertIn("11:30", dig1.title)  # type: ignore[union-attr]
            self.assertIn("Nhấn để mở Ualo.", dig1.body)  # type: ignore[union-attr]
            self.assertIsNone(engine.check_due_digest(slot_dt))

            # Snooze mode forces deep_focus even when configured mode is active
            store.settings.attention.mode = "active"
            store.settings.attention.snooze_until = 5000
            store.save()
            self.assertEqual(engine.effective_mode(4900), ("deep_focus", True))

    def test_attention_cli_and_gtk_ui_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp) / "cfg"
            inbox_path = Path(tmp) / "inbox.json"
            self.assertEqual(_apply_mode_cli("deep_focus", config_dir=cfg_dir), 0)
            self.assertEqual(SettingsStore(config_dir=cfg_dir).settings.attention.mode, "deep_focus")
            self.assertEqual(_apply_snooze_cli(30, config_dir=cfg_dir), 0)
            self.assertGreater(SettingsStore(config_dir=cfg_dir).settings.attention.snooze_until, 0)
            self.assertEqual(_apply_snooze_cli(0, config_dir=cfg_dir), 0)
            self.assertEqual(SettingsStore(config_dir=cfg_dir).settings.attention.snooze_until, 0)
            self.assertTrue(
                run_attention_ui_smoke_test(config_dir=cfg_dir, inbox_path=inbox_path)
            )

    def test_runtime_uzalo_attention_js_node_behavior(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        js_path = Path(__file__).resolve().parent.parent / "uzalo" / "runtime" / "uzalo_attention.js"
        with tempfile.TemporaryDirectory() as tmp:
            driver = f"""
            const assert = require('assert');
            const path = require('path');
            const {{ createAttentionController }} = require({json.dumps(str(js_path))});
            let clock = 1000;
            const sounds = [];
            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
              inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
              nowFn: () => clock,
              allowSoundOnNonLinux: true,
              execFileFn: (file, args, _o, cb) => {{ sounds.push([file, args]); cb && cb(null); }}
            }});
            // Default calm: coalesces 15s, no flash on normal
            const r1 = ctrl.evaluateMessage({{ title: 'An', body: 'Hello 1' }});
            assert.strictEqual(r1.allowVisual, true);
            assert.strictEqual(r1.allowSound, true);
            assert.strictEqual(r1.allowFlash, false);
            assert.strictEqual(r1.urgency, 'normal');
            clock += 3;
            const r2 = ctrl.evaluateMessage({{ title: 'An', body: 'Hello 2' }});
            assert.strictEqual(r2.allowVisual, false);
            assert.strictEqual(r2.allowSound, false);
            assert.strictEqual(r2.urgency, 'low');
            assert.strictEqual(r2.coalescedCount, 2);

            // Switch to deep_focus, normal call silent, 2nd repeat call breaks through as calm
            ctrl.setMode('deep_focus');
            const q1 = ctrl.evaluateMessage({{ title: 'Bình', body: 'Ngủ chưa' }});
            assert.strictEqual(q1.allowVisual, false);
            assert.strictEqual(q1.urgency, 'low');
            const u1 = ctrl.evaluateMessage({{ title: 'Bình', body: 'Gửi GẤP hộ anh' }});
            assert.strictEqual(u1.urgent, true);
            assert.strictEqual(u1.urgency, 'critical');
            assert.strictEqual(ctrl.evaluateIncomingCall({{ name: 'Khách' }}).action, 'silent');
            const mc = ctrl.evaluateMissedCall({{ name: 'Khách', video: false }});
            assert.strictEqual(mc.allowVisual, false);
            assert.strictEqual(mc.urgency, 'low');
            clock += 45;
            const c2 = ctrl.evaluateIncomingCall({{ name: 'Khách' }});
            assert.strictEqual(c2.action, 'calm');
            assert.strictEqual(c2.isRepeatBreakthrough, true);

            const menu = ctrl.getTrayMenuItems({{}});
            assert.ok(menu.every((it) => !(it.label || '').includes('Quick Glance')));
            assert.ok(menu.some((it) => (it.label || '').includes('Cài đặt Tập trung')));
            ctrl.playNotifySound();
            assert.strictEqual(sounds.length, 1);

            const digestDt = new Date(2026, 11, 15, 11, 30, 0);
            const dig = ctrl.checkDueDigest(digestDt);
            assert.ok(dig && dig.title.includes('11:30'));
            assert.ok(dig.body.includes('Nhấn để mở Ualo.'));
            assert.strictEqual(ctrl.checkDueDigest(digestDt), null);
            """
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_runtime_tray_dbus_watchdog_and_power_recovery_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        js_path = Path(__file__).resolve().parent.parent / "uzalo" / "runtime" / "uzalo_attention.js"
        with tempfile.TemporaryDirectory() as tmp:
            driver = f"""
            const assert = require('assert');
            const {{ EventEmitter }} = require('events');
            const {{
              parseRegisteredStatusNotifierItems,
              checkProcessTrayRegistered,
              createAttentionController
            }} = require({json.dumps(str(js_path))});

            const parsed = parseRegisteredStatusNotifierItems(
              "(<[':1.54@/org/ayatana/NotificationItem/software_update_available', ':1.2818@/StatusNotifierItem']>,)"
            );
            assert.deepStrictEqual(parsed, [
              {{ raw: ':1.54@/org/ayatana/NotificationItem/software_update_available', busName: ':1.54' }},
              {{ raw: ':1.2818@/StatusNotifierItem', busName: ':1.2818' }}
            ]);

            const makeExecMock = (pidMap, watcherUp = true) => (_cmd, args, _opts, cb) => {{
              const method = args[args.indexOf('--method') + 1];
              if (method === 'org.freedesktop.DBus.Properties.Get') {{
                if (!watcherUp) return cb(new Error('ServiceUnknown'));
                const list = Object.keys(pidMap).map((b) => `'${{b}}@/StatusNotifierItem'`).join(', ');
                return cb(null, `(<[${{list}}]>,)`);
              }}
              if (method === 'org.freedesktop.DBus.GetConnectionUnixProcessID') {{
                const bus = args[args.length - 1];
                if (Object.prototype.hasOwnProperty.call(pidMap, bus)) {{
                  return cb(null, `(uint32 ${{pidMap[bus]}},)`);
                }}
                return cb(new Error('NameHasNoOwner'));
              }}
              cb(new Error('unexpected method'));
            }};

            let checks = 0;
            checkProcessTrayRegistered({{
              pid: 281340,
              platform: 'linux',
              execFileFn: makeExecMock({{ ':1.1094': 219521, ':1.2818': 281340 }}, true)
            }}, (res) => {{
              checks += 1;
              assert.deepStrictEqual(res, {{ watcherAvailable: true, registered: true }});
            }});
            checkProcessTrayRegistered({{
              pid: 281340,
              platform: 'linux',
              execFileFn: makeExecMock({{ ':1.1094': 219521, ':1.2818': 214979 }}, true)
            }}, (res) => {{
              checks += 1;
              assert.deepStrictEqual(res, {{ watcherAvailable: true, registered: false }});
            }});
            checkProcessTrayRegistered({{
              pid: 281340,
              platform: 'linux',
              execFileFn: makeExecMock({{}}, false)
            }}, (res) => {{
              checks += 1;
              assert.deepStrictEqual(res, {{ watcherAvailable: false, registered: false }});
            }});
            assert.strictEqual(checks, 3);

            const pm = new EventEmitter();
            const rebuildReasons = [];
            let watcherUp = true;
            let transientFail = false;
            let pidMap = {{ ':1.1094': 219521, ':1.2818': 281340 }};
            const dynamicExecMock = (cmd, args, opts, cb) => {{
              if (transientFail) return cb(new Error('Command timed out'), '', '');
              return makeExecMock(pidMap, watcherUp)(cmd, args, opts, cb);
            }};
            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
              inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
              platform: 'linux',
              pid: 281340,
              powerUnlockDelayMs: 20,
              execFileFn: dynamicExecMock
            }});
            const reg = ctrl.register({{
              powerMonitor: pm,
              rebuildTray: (reason) => {{
                rebuildReasons.push(reason);
                return true;
              }}
            }});
            // Transient gdbus timeout must NOT falsely mark watcher gone or trigger rebuild
            reg.verifyAndHealTray('dbus-missing', false);
            assert.deepStrictEqual(rebuildReasons, []);
            transientFail = true;
            reg.verifyAndHealTray('dbus-missing', false);
            transientFail = false;
            reg.verifyAndHealTray('dbus-missing', false);
            assert.deepStrictEqual(rebuildReasons, []);
            // Simulate Linux screen lock (definite ServiceUnknown) then unlock (returns)
            watcherUp = false;
            reg.verifyAndHealTray('dbus-missing', false);
            assert.deepStrictEqual(rebuildReasons, []);
            watcherUp = true;
            reg.verifyAndHealTray('dbus-missing', false);
            assert.deepStrictEqual(rebuildReasons, ['watcher-restored']);
            // Subsequent healthy poll must not loop rebuilds
            reg.verifyAndHealTray('dbus-missing', false);
            assert.deepStrictEqual(rebuildReasons, ['watcher-restored']);

            pm.emit('unlock-screen');
            setTimeout(() => {{
              assert.deepStrictEqual(rebuildReasons, ['watcher-restored', 'unlock-screen']);
              const labels = ctrl.getTrayMenuItems({{}}).map((it) => it.label || '');
              assert.ok(labels.every((lbl) => !lbl.includes('&')), 'Tray labels must avoid bare & mnemonics');
              process.exit(0);
            }}, 80);
            """
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_patch_tray_host_js_reprobes_stale_false_and_is_idempotent(self) -> None:
        sample = (
            '"use strict";\n'
            'const { execFile, execFileSync } = require("child_process");\n'
            'const WATCHER = "org.kde.StatusNotifierWatcher";\n'
            'const DBUS_ARGS = ["call", "--session", WATCHER];\n'
            'const TIMEOUT_MS = 3e3;\n'
            'const RECHECK_MS = 6e4;\n'
            'let available = false;\n'
            'let timer = null;\n'
            'function parse(out) {\n'
            '\treturn /\\btrue\\b/.test(String(out));\n'
            '}\n'
            'function init() {\n'
            '\tif (process.platform !== "linux") {\n'
            '\t\tavailable = true;\n'
            '\t\treturn available;\n'
            '\t}\n'
            '\ttry {\n'
            '\t\tavailable = parse(execFileSync("gdbus", DBUS_ARGS, { timeout: TIMEOUT_MS }));\n'
            '\t} catch (_) {\n'
            '\t\tavailable = false;\n'
            '\t}\n'
            '\tif (!timer) {\n'
            '\t\ttimer = setInterval(() => {\n'
            '\t\t\texecFile("gdbus", DBUS_ARGS, { timeout: TIMEOUT_MS }, (err, out) => {\n'
            '\t\t\t\tavailable = !err && parse(out);\n'
            '\t\t\t});\n'
            '\t\t}, RECHECK_MS);\n'
            '\t\ttimer.unref();\n'
            '\t}\n'
            '\treturn available;\n'
            '}\n'
            'function isAvailable() {\n'
            '\treturn available;\n'
            '}\n'
            'module.exports = {\n'
            '\tinit,\n'
            '\tisAvailable\n'
            '};\n'
        )
        patched, changed = patch_tray_host_js(sample)
        self.assertTrue(changed)
        self.assertIn("LIVE_REPROBE_TIMEOUT_MS", patched)
        self.assertFalse(patch_tray_host_js(patched)[1])

        node_bin = shutil.which("node")
        if not node_bin:
            return
        driver = f"""
        const assert = require('assert');
        const vm = require('vm');
        let intervalFn = null;
        let syncResult = '(true,)';
        let asyncResult = '(false,)';
        let syncCalls = 0;
        let fakeNow = 10000;
        const origNow = Date.now;
        Date.now = () => fakeNow;
        const mod = {{ exports: {{}} }};
        const sandbox = {{
          module: mod,
          exports: mod.exports,
          process: {{ platform: 'linux' }},
          Date,
          setInterval: (fn) => {{
            intervalFn = fn;
            return {{ unref() {{}} }};
          }},
          require: (name) => {{
            if (name === 'child_process') {{
              return {{
                execFileSync: () => {{
                  syncCalls += 1;
                  return syncResult;
                }},
                execFile: (_cmd, _args, _opts, cb) => cb(null, asyncResult)
              }};
            }}
            throw new Error('unexpected require: ' + name);
          }}
        }};
        vm.runInNewContext({json.dumps(patched)}, sandbox);
        const host = mod.exports;

        // Startup: watcher present -> available=true, no extra sync re-probes
        assert.strictEqual(host.init(), true);
        assert.strictEqual(syncCalls, 1);
        assert.strictEqual(host.isAvailable(), true);
        assert.strictEqual(syncCalls, 1);

        // Screen locked: 60s poll caches available=false
        intervalFn();
        // Screen unlocked: isAvailable() re-probes synchronously and flips back to true
        syncResult = '(true,)';
        assert.strictEqual(host.isAvailable(), true);
        assert.strictEqual(syncCalls, 2);

        // Stock GNOME (no tray host): stays false and respects 500ms cooldown
        intervalFn();
        syncResult = '(false,)';
        fakeNow += 1000;
        assert.strictEqual(host.isAvailable(), false);
        assert.strictEqual(syncCalls, 3);
        assert.strictEqual(host.isAvailable(), false);
        assert.strictEqual(syncCalls, 3);

        // Timed-out probe (takes 500ms and throws): cooldown starts AFTER completion
        fakeNow += 1000;
        const origExec = sandbox.require;
        let throwTimeout = true;
        sandbox.require = (name) => {{
          if (name === 'child_process') {{
            return {{
              execFileSync: () => {{
                syncCalls += 1;
                if (throwTimeout) {{
                  fakeNow += 500;
                  throw new Error('ETIMEDOUT');
                }}
                return syncResult;
              }},
              execFile: (_cmd, _args, _opts, cb) => cb(null, asyncResult)
            }};
          }}
          return origExec(name);
        }};
        const mod2 = {{ exports: {{}} }};
        const sb2 = {{ ...sandbox, module: mod2, exports: mod2.exports }};
        vm.runInNewContext({json.dumps(patched)}, sb2);
        const host2 = mod2.exports;
        const beforeCalls = syncCalls;
        assert.strictEqual(host2.isAvailable(), false);
        assert.strictEqual(syncCalls, beforeCalls + 1);
        // Immediate re-call right after a 500ms timeout MUST hit cooldown
        assert.strictEqual(host2.isAvailable(), false);
        assert.strictEqual(syncCalls, beforeCalls + 1);
        Date.now = origNow;
        """
        proc = subprocess.run(
            [node_bin, "-e", driver], capture_output=True, text=True, check=False
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_quit_running_instance_queries_uzalo_and_zalo_scopes(self) -> None:
        recorded_cmds: list[list[str]] = []

        def _fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
            recorded_cmds.append(list(cmd))
            if "list-units" in cmd:
                return subprocess.CompletedProcess(
                    cmd, 0, stdout="app-uzalo-123.scope loaded active running\n", stderr=""
                )
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with (
            mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/systemctl"),
            mock.patch("uzalo.app.subprocess.run", side_effect=_fake_run),
            mock.patch("gi.repository.Gio.Application", side_effect=RuntimeError("skip dbus")),
        ):
            rc = _quit_running_instance()

        self.assertEqual(rc, 0)
        list_cmds = [c for c in recorded_cmds if "list-units" in c]
        self.assertEqual(len(list_cmds), 1)
        self.assertIn("app-ualo-*.scope", list_cmds[0])
        self.assertIn("app-uzalo-*.scope", list_cmds[0])
        self.assertIn("app-zalo-*.scope", list_cmds[0])
        stop_cmds = [c for c in recorded_cmds if "stop" in c and "app-uzalo-123.scope" in c]
        self.assertEqual(len(stop_cmds), 1)
        pkill_cmds = [c for c in recorded_cmds if c and c[0] == "pkill"]
        self.assertEqual(len(pkill_cmds), 3)
        import re as _re
        shell_line = (
            "bash -c pgrep -f ~/.local/share/ualo/desktop/appdir/zalo --no-sandbox"
        )
        other_zalo = "/opt/zalo/zalo --no-sandbox"
        appimage_mount = "/tmp/.mount_ZaloABC/zalo --no-sandbox --hidden"
        for cmd in pkill_cmds:
            pattern = cmd[-1]
            self.assertIsNone(_re.search(pattern, shell_line), msg=f"unsafe pkill pattern: {pattern}")
            self.assertIsNone(_re.search(pattern, other_zalo), msg=f"overbroad pkill pattern: {pattern}")
        self.assertTrue(any(_re.search(cmd[-1], appimage_mount) for cmd in pkill_cmds))

    def test_runtime_persistent_notifications_and_thread_routing_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        js_path = Path(__file__).resolve().parent.parent / "uzalo" / "runtime" / "uzalo_attention.js"
        with tempfile.TemporaryDirectory() as tmp:
            driver = f"""
            const assert = require('assert');
            const vm = require('vm');
            const {{ EventEmitter }} = require('events');
            const {{ createAttentionController }} = require({json.dumps(str(js_path))});

            let clock = 1000;
            const spawnedNotifs = [];
            class MockNotification extends EventEmitter {{
              constructor(opts) {{
                super();
                this.opts = opts;
                this.closed = false;
                this.shown = false;
                spawnedNotifs.push(this);
              }}
              show() {{ this.shown = true; }}
              close() {{
                if (!this.closed) {{
                  this.closed = true;
                  this.emit('close');
                }}
              }}
              static isSupported() {{ return true; }}
            }}

            const sentIpcs = [];
            let shownCount = 0;
            const wcEmitter = new EventEmitter();
            let capturedGuard = '';
            const mockMainWin = {{
              zcallWindow: false,
              isDestroyed: () => false,
              getTitle: () => 'Ualo',
              isMinimized: () => true,
              restore: () => {{}},
              isVisible: () => false,
              show: () => {{}},
              focus: () => {{}},
              moveTop: () => {{}},
              webContents: {{
                send: (ch, payload) => sentIpcs.push([ch, payload]),
                on: (ev, fn) => wcEmitter.on(ev, fn),
                getURL: () => 'file:///tmp/app/pc-dist/compact-app.html',
                executeJavaScript: (code) => {{ capturedGuard = code; return Promise.resolve(); }}
              }}
            }};
            const appEmitter = new EventEmitter();
            const BrowserWindow = {{ getAllWindows: () => [mockMainWin] }};
            const ipcListeners = {{}};
            const ipcMain = {{ on: (ch, fn) => {{ ipcListeners[ch] = fn; }} }};

            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
              inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
              nowFn: () => clock,
              allowSoundOnNonLinux: true,
              execFileFn: (_f, _a, _o, cb) => cb && cb(null)
            }});
            ctrl.register({{
              app: appEmitter,
              ipcMain,
              BrowserWindow,
              Notification: MockNotification,
              showMainWindow: () => {{ shownCount += 1; }}
            }});
            appEmitter.emit('browser-window-created', null, mockMainWin);
            wcEmitter.emit('dom-ready');
            assert.ok(capturedGuard.includes('__uzaloAttentionGuardInstalled'));

            // 1. V2 DM notification -> normal urgency; coalesced follow-up replaces card WITHOUT dismissing itemId
            const r1 = ctrl.handleV2Notification({{ title: 'WheyShopvn', body: 'Ưu đãi 1', tag: '2197089468845811792' }});
            assert.strictEqual(r1.handledInMain, true);
            assert.strictEqual(spawnedNotifs.length, 1);
            assert.strictEqual(spawnedNotifs[0].opts.urgency, 'normal');

            clock += 3;
            const r2 = ctrl.handleV2Notification({{ title: 'WheyShopvn', body: 'Ưu đãi 2', tag: '2197089468845811792' }});
            assert.strictEqual(r2.urgency, 'low');
            assert.strictEqual(spawnedNotifs.length, 2);
            assert.strictEqual(spawnedNotifs[0].closed, true);
            assert.strictEqual(spawnedNotifs[1].opts.title, 'WheyShopvn (2 tin)');
            assert.strictEqual(ctrl.getPendingItems().length, 1);
            assert.strictEqual(ctrl.getPendingItems()[0].count, 2);

            // 2. Clicking card jumps straight to thread & dismisses item
            spawnedNotifs[1].emit('click');
            assert.strictEqual(shownCount, 1);
            assert.deepStrictEqual(sentIpcs[0], ['noti-click', {{ tag: '2197089468845811792', isGroup: false }}]);
            assert.strictEqual(ctrl.getPendingItems().length, 0);

            // 3. Group notification in deep_focus posts urgency: 'low' and opens with isGroup: true
            ctrl.setMode('deep_focus');
            const g1 = ctrl.handleV2Notification({{ title: 'Nhóm Dev', body: 'Ping', tag: 'g6463610203487363486' }});
            assert.strictEqual(g1.urgency, 'low');
            assert.strictEqual(spawnedNotifs.length, 3);
            assert.strictEqual(spawnedNotifs[2].opts.urgency, 'low');
            spawnedNotifs[2].emit('click');
            assert.deepStrictEqual(sentIpcs[1], ['noti-click', {{ tag: 'g6463610203487363486', isGroup: true }}]);

            // 4. User closing notification in Ubuntu Notification Center dismisses inbox item
            ctrl.handleV2Notification({{ title: 'Lan', body: 'Xin chào', tag: '112233' }});
            assert.strictEqual(ctrl.getPendingItems().length, 1);
            spawnedNotifs[3].close();
            assert.strictEqual(ctrl.getPendingItems().length, 0);

            // 5. V1 guard returns StubNotif when handledInMain=true so 10s auto-close cannot erase OS card
            const nativeCreated = [];
            class NativeNotif {{
              constructor(t, o) {{ nativeCreated.push([t, o]); }}
              static requestPermission() {{ return Promise.resolve('granted'); }}
            }}
            NativeNotif.permission = 'granted';
            const guardWin = {{
              Notification: NativeNotif,
              __uzaloAttentionBridge: {{
                evaluateV1Notification: (payload) => {{
                  const ev = {{ returnValue: null }};
                  ipcListeners['uzalo-attention:v1-notify'](ev, payload);
                  return ev.returnValue;
                }}
              }}
            }};
            guardWin.window = guardWin;
            vm.runInNewContext(capturedGuard, guardWin);
            const v1Inst = new guardWin.Notification('Bạn B', {{ body: 'GẤP xem ngay', tag: '998877' }});
            assert.strictEqual(nativeCreated.length, 0);
            assert.strictEqual(spawnedNotifs.length, 5);
            assert.strictEqual(spawnedNotifs[4].opts.urgency, 'critical');
            v1Inst.addEventListener('click', () => {{}});
            v1Inst.close();
            assert.strictEqual(spawnedNotifs[4].closed, false);
            assert.strictEqual(ctrl.getPendingItems().length, 1);
            spawnedNotifs[4].emit('click');
            assert.deepStrictEqual(sentIpcs[2], ['noti-click', {{ tag: '998877', isGroup: false }}]);

            // 6. Missed call in deep_focus non-VIP posts urgency: 'low' persistent notification
            const mcRes = ctrl.handleMissedCallNotification({{ state: {{ name: 'Khách Lạ', video: true }} }});
            assert.strictEqual(mcRes.handledInMain, true);
            assert.strictEqual(mcRes.urgency, 'low');
            assert.strictEqual(spawnedNotifs.length, 6);
            assert.strictEqual(spawnedNotifs[5].opts.urgency, 'low');
            assert.ok(spawnedNotifs[5].opts.title.includes('Khách Lạ'));
            """
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_web_bridge_js_notification_click_dispatch_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        bridge_js = build_bridge_js(True, False, True)
        driver = f"""
        const assert = require('assert');
        const vm = require('vm');
        const posted = [];
        class NativeNotif {{
          static requestPermission() {{ return Promise.resolve('granted'); }}
        }}
        NativeNotif.permission = 'granted';
        const sandbox = {{
          document: {{
            readyState: 'complete',
            documentElement: {{ classList: {{ toggle: () => {{}} }} }},
            querySelector: () => null,
            addEventListener: () => {{}},
            body: null
          }},
          localStorage: {{ getItem: () => null, setItem: () => {{}} }},
          webkit: {{ messageHandlers: {{ uzalo: {{ postMessage: (m) => posted.push(JSON.parse(m)) }} }} }},
          Notification: NativeNotif,
          setInterval: () => 0,
        }};
        sandbox.window = sandbox;
        vm.runInNewContext({json.dumps(bridge_js)}, sandbox);

        let onclickCalls = 0;
        let listenerCalls = 0;
        const notif = new sandbox.Notification('WheyShopvn', {{ body: 'ƯU ĐÃI', tag: '2197089468845811792' }});
        notif.onclick = () => {{ onclickCalls += 1; }};
        notif.addEventListener('click', () => {{ listenerCalls += 1; }});

        assert.strictEqual(posted.length, 1);
        assert.strictEqual(posted[0].type, 'notify');
        assert.strictEqual(posted[0].key, '2197089468845811792');

        assert.strictEqual(sandbox.__uzaloOpenThread('2197089468845811792'), true);
        assert.strictEqual(onclickCalls, 1);
        assert.strictEqual(listenerCalls, 1);
        assert.strictEqual(sandbox.__uzaloOpenThread('missing-key'), false);
        """
        proc = subprocess.run(
            [node_bin, "-e", driver], capture_output=True, text=True, check=False
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_phantom_znotification_and_auxiliary_windows_ignored_and_suppressed_node(
        self,
    ) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        js_path = (
            Path(__file__).resolve().parent.parent
            / "uzalo"
            / "runtime"
            / "uzalo_attention.js"
        )
        incoming_sample = (
            '"use strict";\n'
            'const path = require("path");\n'
            'const translate = (k) => k;\n'
            "let win = null;\n"
            'let ready = false, pending = null, onUserClose = null, locale = "vi";\n'
            "function show(state, assetsDir) {\n"
            '\tconst { BrowserWindow } = require("electron");\n'
            "\tif (win && !win.isDestroyed()) {\n"
            "\t\twin.setBounds(place(state));\n"
            '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
            "\t\treturn;\n"
            "\t}\n"
            "\tready = false;\n"
            "\tconst notice = win = new BrowserWindow({\n"
            "\t\tshow: false,\n"
            '\t\ttitle: "Zalo: " + translate("incoming"),\n'
            "\t});\n"
            '\tnotice.webContents.on("did-finish-load", () => {\n'
            "\t\tnotice.showInactive();\n"
            "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
            "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
            "\t\tnotice.setAlwaysOnTop(true);\n"
            "\t\tnotice.moveTop();\n"
            "\t\tnotice.flashFrame(true);\n"
            "\t});\n"
            '\tnotice.on("close", () => {\n'
            "\t\t// The engine-driven close() clears `win` first; reaching here with the\n"
            "\t\t// notice still current means the user closed it, which declines the call.\n"
            "\t\tif (win !== notice) return;\n"
            "\t});\n"
            '\tnotice.on("closed", () => {\n'
            "\t\tif (win !== notice) return;\n"
            "\t});\n"
            "}\n"
            "function close() {\n"
            "}\n"
            "function setLocale(nextLocale) {\n"
            "\tif (win && !win.isDestroyed()) {\n"
            '\t\twin.setTitle("Zalo: " + translate("incoming"));\n'
            "\t}\n"
            "}\n"
            "function isOpen() {\n"
            "\treturn !!(win && !win.isDestroyed());\n"
            "}\n"
            "module.exports = {\n"
            "\tshow,\n"
            "\tclose,\n"
            "\tisOpen,\n"
            "\tsetLocale,\n"
            "\tsetOnUserClose\n"
            "};\n"
        )
        patched_inc, _ = patch_zcall_incoming_js(incoming_sample)
        with tempfile.TemporaryDirectory() as tmp:
            driver = f"""
            const assert = require('assert');
            const vm = require('vm');
            const {{ EventEmitter }} = require('events');
            const {{ createAttentionController }} = require({json.dumps(str(js_path))});

            function makeMockWin(title, url, {{ visible = false }} = {{}}) {{
              const wc = new EventEmitter();
              wc.getURL = () => url;
              const sent = [];
              wc.send = (ch, payload) => sent.push([ch, payload]);
              wc.executeJavaScript = () => Promise.resolve();
              return {{
                zcallWindow: false,
                title,
                url,
                visible,
                shown: 0,
                shownInactive: 0,
                focused: 0,
                hidden: 0,
                flashed: 0,
                sent,
                wc,
                isDestroyed: () => false,
                getTitle: () => title,
                isMinimized: () => false,
                restore: () => {{}},
                isVisible() {{ return this.visible; }},
                isFocused: () => false,
                show() {{ this.shown += 1; this.visible = true; }},
                showInactive() {{ this.shownInactive += 1; this.visible = true; }},
                focus() {{ this.focused += 1; }},
                hide() {{ this.hidden += 1; this.visible = false; }},
                moveTop: () => {{}},
                flashFrame() {{ this.flashed += 1; }},
                webContents: wc
              }};
            }}

            const mockZNoti = makeMockWin('', 'file:///app/pc-dist/znotification.html', {{ visible: true }});
            const mockPopup = makeMockWin('', 'file:///app/pc-dist/popup-viewer.html');
            const mockChild = makeMockWin('', 'file:///app/pc-dist/child.html');
            const mockWorker = makeMockWin('Shared Worker', 'file:///app/pc-dist/shared-worker.html');
            const mockAppUsage = makeMockWin('Zalo App Usage', 'data:text/html,ok');
            const mockMain = makeMockWin('Zalo', 'file:///app/pc-dist/index.html');
            const allWins = [mockZNoti, mockPopup, mockChild, mockWorker, mockAppUsage, mockMain];

            const spawnedNotifs = [];
            class MockNotification extends EventEmitter {{
              constructor(opts) {{ super(); this.opts = opts; spawnedNotifs.push(this); }}
              show() {{}}
              close() {{ this.emit('close'); }}
              static isSupported() {{ return true; }}
            }}

            const appEmitter = new EventEmitter();
            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
              inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
              platform: 'linux',
              allowSoundOnNonLinux: true,
              execFileFn: (_f, _a, _o, cb) => cb && cb(null)
            }});
            ctrl.register({{
              app: appEmitter,
              BrowserWindow: {{ getAllWindows: () => allWins }},
              Notification: MockNotification,
              showMainWindow: () => mockMain.show()
            }});

            // 1. Suppress znotification.html on creation + dom-ready and hide if visible
            appEmitter.emit('browser-window-created', null, mockZNoti);
            assert.strictEqual(mockZNoti.__uzaloSuppressedNotiWin, true);
            assert.strictEqual(mockZNoti.hidden, 1);
            assert.strictEqual(mockZNoti.visible, false);
            mockZNoti.show();
            mockZNoti.showInactive();
            mockZNoti.focus();
            assert.strictEqual(mockZNoti.shown, 0);
            assert.strictEqual(mockZNoti.shownInactive, 0);
            assert.strictEqual(mockZNoti.focused, 0);
            mockZNoti.wc.emit('dom-ready');

            // 2. Notification click & focusAndOpenThread skip all auxiliary windows and target mockMain
            ctrl.handleV2Notification({{ title: 'Tuan Tony Abaki', body: 'Ping', tag: '7705878483674599901' }});
            assert.strictEqual(spawnedNotifs.length, 1);
            spawnedNotifs[0].emit('click');
            assert.strictEqual(mockMain.shown, 1);
            assert.strictEqual(mockMain.visible, true);
            assert.strictEqual(mockMain.focused, 1);
            assert.deepStrictEqual(mockMain.sent, [['noti-click', {{ tag: '7705878483674599901', isGroup: false }}]]);
            for (const aux of [mockZNoti, mockPopup, mockChild, mockWorker, mockAppUsage]) {{
              assert.strictEqual(aux.shown, 0);
              assert.strictEqual(aux.focused, 0);
              assert.deepStrictEqual(aux.sent, []);
            }}

            // 3. patch_zcall_incoming_js fallback resolveMainWindow() also skips auxiliary windows
            const mockZNoti2 = makeMockWin('', 'file:///app/pc-dist/znotification.html');
            const mockMain2 = makeMockWin('Zalo', 'file:///app/pc-dist/index.html');
            const incNotifs = [];
            class IncNotif extends EventEmitter {{
              constructor(opts) {{ super(); this.opts = opts; incNotifs.push(this); }}
              show() {{}}
              close() {{ this.emit('close'); }}
              static isSupported() {{ return true; }}
            }}
            const incMod = {{ exports: {{}} }};
            const incCtx = {{
              module: incMod,
              exports: incMod.exports,
              global: {{}},
              process: {{ ...process, platform: 'linux', env: {{ ...process.env }} }},
              setOnUserClose: () => {{}},
              require: (id) => {{
                if (id === 'electron') return {{ BrowserWindow: {{ getAllWindows: () => [mockZNoti2, mockPopup, mockWorker, mockMain2] }}, Notification: IncNotif }};
                if (id === 'fs') return {{ existsSync: () => false }};
                if (id === 'child_process') return {{ execFile: () => {{}} }};
                return require(id);
              }}
            }};
            vm.runInNewContext({json.dumps(patched_inc)}, incCtx);
            incMod.exports.notifyMissed({{ name: 'Khách', video: false }}, '/tmp/assets');
            assert.strictEqual(mockZNoti2.flashed, 0);
            assert.strictEqual(mockMain2.flashed, 1);
            assert.strictEqual(incNotifs.length, 1);
            incNotifs[0].emit('click');
            assert.strictEqual(mockZNoti2.shown, 0);
            assert.strictEqual(mockZNoti2.focused, 0);
            assert.strictEqual(mockMain2.shown, 1);
            assert.strictEqual(mockMain2.focused, 1);
            assert.deepStrictEqual(mockMain2.sent, [['show-from-tray', undefined]]);
            """
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_patch_zcall_binary_setup_timeout_is_idempotent_and_strict(self) -> None:
        raw = b"\x90" * 16 + _ZCALL_SETUP_TIMEOUT_OLD + b"\x90" * 16
        patched, changed = patch_zcall_binary_setup_timeout(raw)
        self.assertTrue(changed)
        self.assertIn(_ZCALL_SETUP_TIMEOUT_NEW, patched)
        self.assertNotIn(_ZCALL_SETUP_TIMEOUT_OLD, patched)
        self.assertEqual(len(patched), len(raw))

        patched_again, changed_again = patch_zcall_binary_setup_timeout(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        with self.assertRaises(ValueError):
            patch_zcall_binary_setup_timeout(b"\x90" * 64)
        with self.assertRaises(ValueError):
            patch_zcall_binary_setup_timeout(
                _ZCALL_SETUP_TIMEOUT_OLD + b"\x00" + _ZCALL_SETUP_TIMEOUT_OLD
            )

    def test_patch_zcall_incoming_upgrade_from_previous_patch(self) -> None:
        incoming_sample = (
            '"use strict";\n'
            'const path = require("path");\n'
            'const translate = (k) => k;\n'
            'let win = null;\n'
            'let ready = false, pending = null, onUserClose = null, locale = "vi";\n'
            'function show(state, assetsDir) {\n'
            '\tconst { BrowserWindow } = require("electron");\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setBounds(place(state));\n'
            '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tready = false;\n'
            '\tconst notice = win = new BrowserWindow({\n'
            '\t\tshow: false,\n'
            '\t\ttitle: "Zalo: " + translate("incoming"),\n'
            '\t});\n'
            '\tnotice.webContents.on("did-finish-load", () => {\n'
            '\t\tnotice.showInactive();\n'
            "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
            "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
            '\t\tnotice.setAlwaysOnTop(true);\n'
            '\t\tnotice.moveTop();\n'
            '\t\tnotice.flashFrame(true);\n'
            '\t});\n'
            '\tnotice.on("close", () => {\n'
            '\t\t// The engine-driven close() clears `win` first; reaching here with the\n'
            '\t\t// notice still current means the user closed it, which declines the call.\n'
            '\t\tif (win !== notice) return;\n'
            '\t});\n'
            '\tnotice.on("closed", () => {\n'
            '\t\tif (win !== notice) return;\n'
            '\t});\n'
            '}\n'
            'function close() {\n'
            '}\n'
            'function setLocale(nextLocale) {\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setTitle("Zalo: " + translate("incoming"));\n'
            '\t}\n'
            '}\n'
            'function isOpen() {\n'
            '\treturn !!(win && !win.isDestroyed());\n'
            '}\n'
            'module.exports = {\n'
            '\tshow,\n'
            '\tclose,\n'
            '\tisOpen,\n'
            '\tsetLocale,\n'
            '\tsetOnUserClose\n'
            '};\n'
        )
        fresh_patched, ch_fresh = patch_zcall_incoming_js(incoming_sample)
        self.assertTrue(ch_fresh)
        # Reconstruct previous patch output (with notifyMissed but without notifyOutgoingFailure)
        start = fresh_patched.index("const outgoingFailureNotifs = new Set();")
        end = fresh_patched.index("\nconst translate = (k) => k;", start)
        prev_patched = (
            fresh_patched[: start - 1]
            + fresh_patched[end:]
        ).replace(
            "\tsetLocale,\n\tsetOnUserClose,\n\tnotifyMissed,\n\tnotifyOutgoingFailure\n};",
            "\tsetLocale,\n\tsetOnUserClose,\n\tnotifyMissed\n};",
            1,
        )
        self.assertNotIn("notifyOutgoingFailure", prev_patched)

        upgraded, ch_up = patch_zcall_incoming_js(prev_patched)
        self.assertTrue(ch_up)
        self.assertEqual(upgraded, fresh_patched)
        self.assertFalse(patch_zcall_incoming_js(upgraded)[1])

    def test_outgoing_call_p2p_port_normalization_and_failure_ui_via_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")

        main_sample = (
            "// ZALO LINUX MAIN BADGE IPC START\n"
            "  let _desktopFiles = null;\n"
            "  app.setDesktopName('zalo');\n"
            'const ki={createNotification:async(e,t,n={})=>{'
            'const{body:r,icon:i,tag:a,silent:s}=n;if(a){const e=Ci.get(a);e&&Mi(e)}'
            'const c=Oi.createNotiId(),l=await Oi.resolveIcon(i)||"",'
            'u=new o.Notification({title:t,body:r,icon:l,silent:s});'
            'return u.on("click",()=>{Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}),'
            'u.on("show",()=>{Oi.sendIpcToRenderer(wi.ON_SHOW,Pi(c,a))}),'
            'u.on("failed",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a,!0)),Li(Ci,Di,Ni,c))}),'
            'u.on("close",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a)),Li(Ci,Di,Ni,c))}),'
            '((e,t,n,r,i,o)=>{n.set(r,i),o&&(e.set(o,r),t.set(r,o))})(Ci,Di,Ni,c,u,a),u.show(),c}};\n'
            "function en(e,t=!1){if(e){e.show();}}\n"
            'if("darwin"===process.platform)e.path="x";else if("linux"===process.platform)e.name="zalo",e.path=process.env.APPIMAGE||i.getPath("exe"),e.isHidden=!0;\n'
            'function w(){return c.zsymb(15,"0aaJYS",["create notiWin","olRJAQ"]),_}\n'
            "const exp={onSuccessUpdate:function(){_.isVisible()||_.showInactive()}};\n"
            'function dispatch(e){switch(e.type){case"sendSignal":N.webContents.send("call-send-signal",e.command,e.data);break;}}\n'
            'function bindIpc(e){e.on("call-send-to-native",(e,t)=>{t._optional?delete t._optional:Z(),C(t)});}\n'
        )
        patched_main, _ = patch_main_dist_js(main_sample)
        dispatch_line = next(
            l for l in patched_main.splitlines() if l.startswith("function dispatch(e)")
        )
        bind_line = next(
            l for l in patched_main.splitlines() if l.startswith("function bindIpc(e)")
        )

        window_sample = (
            'const CLOSE_DELAY_MS = 1500;\n'
            'const incoming = require("./incoming");\n'
            '// Closing the incoming notice without answering declines the call.\n'
            'incoming.setOnUserClose(() => send({ action: "reject" }));\n'
            'let closeTimer = null;\n'
            'async function onEngineMessage(m) {\n'
            '\tif (m.type === "state") {\n'
            '\t\tif (m.phase === "incoming") {\n'
            '\t\t\t// The Rust engine has already applied the missing-device policy.\n'
            '\t\t\tlastState = m;\n'
            '\t\t\tif (!incoming.isOpen()) camStartOff = false;\n'
            '\t\t\tincoming.show(m, ASSETS_DIR);\n'
            '\t\t\treturn;\n'
            '\t\t}\n'
            '\t\tif (incoming.isOpen()) {\n'
            '\t\t\tincoming.close();\n'
            '\t\t\t// Missed or declined before answering: nothing else to show.\n'
            '\t\t\tif (m.phase === "ended") {\n'
            '\t\t\t\tlastState = null;\n'
            '\t\t\t\tcamStartOff = false;\n'
            '\t\t\t\treturn;\n'
            '\t\t\t}\n'
            '\t\t}\n'
            '\t\tlastState = m;\n'
            '\t\tw.setTitle("Zalo Call - " + (m.name || "Zalo"));\n'
            '\t} else if (m.type === "close") {\n'
            '\t\tcamStartOff = false;\n'
            '\t\tif (incoming.isOpen()) incoming.close();\n'
            '\t\tpushState({\n'
            '\t\t\t...lastState,\n'
            '\t\t\tphase: "ended",\n'
            '\t\t\tstatusCode: m.statusCode || "ended",\n'
            '\t\t\tstatusParams: m.statusParams || {}\n'
            '\t\t});\n'
            '\t\tcloseTimer = setTimeout(() => {\n'
            '\t\t\tlastState = null;\n'
            '\t\t\tif (win && !win.isDestroyed()) win.destroy();\n'
            '\t\t}, CLOSE_DELAY_MS);\n'
            '\t}\n'
            '}\n'
            'function registerHandlers() {\n'
            '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n'
            '\t\tif (!isIncomingPage(event)) return;\n'
            '\t});\n'
            '\tipcMain.on("zcall-ui-action", (event, action) => {\n'
            '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {}\n'
            '\t});\n'
            '}\n'
        )
        patched_win, _ = patch_zcall_window_js(window_sample)

        driver = f"""
const vm = require('vm'), assert = require('assert');
// 1. Verify sendSignal 416/402 p2p port normalization & recvSignal 416/401 non-zero warning
const sent = [], nativeSent = [], warns = [];
let ipcHandler = null;
const mainCtx = {{
  N: {{ webContents: {{ send: (ch, cmd, data) => sent.push({{ ch, cmd, data }}) }} }},
  Z: () => {{}},
  C: (t) => nativeSent.push(t),
  console: {{ warn: (...args) => warns.push(args) }},
}};
vm.runInNewContext({json.dumps(dispatch_line + "\n" + bind_line)}, mainCtx);
mainCtx.dispatch({{ type: 'sendSignal', command: 416, data: {{ extendData: JSON.stringify({{ p2p: [{{ ip: '1.2.3.4', port: '11058', type: 1 }}] }}) + '\\n' }} }});
assert.strictEqual(JSON.parse(sent[0].data.extendData).p2p[0].port, 11058);
assert.ok(sent[0].data.extendData.endsWith('\\n'));
// Already numeric port stays untouched
const numPayload = JSON.stringify({{ p2p: [{{ ip: '1.2.3.4', port: 12345, type: 1 }}] }});
mainCtx.dispatch({{ type: 'sendSignal', command: 402, data: {{ extendData: numPayload }} }});
assert.strictEqual(sent[1].data.extendData, numPayload);
// Invalid JSON stays intact
mainCtx.dispatch({{ type: 'sendSignal', command: 416, data: {{ extendData: '{{bad' }} }});
assert.strictEqual(sent[2].data.extendData, '{{bad');
// Non-416/402 signal untouched
const otherPayload = JSON.stringify({{ p2p: [{{ ip: '1.2.3.4', port: '9999' }}] }});
mainCtx.dispatch({{ type: 'sendSignal', command: 401, data: {{ extendData: otherPayload }} }});
assert.strictEqual(sent[3].data.extendData, otherPayload);
// recvSignal warning on non-zero status
mainCtx.bindIpc({{ on: (ch, fn) => {{ if (ch === 'call-send-to-native') ipcHandler = fn; }} }});
ipcHandler({{}}, {{ type: 'recvSignal', command: 416, data: {{ status: 5, msg: 'bad param' }} }});
ipcHandler({{}}, {{ type: 'recvSignal', command: 416, data: {{ status: 0, msg: 'ok' }} }});
assert.strictEqual(warns.length, 1);
assert.strictEqual(warns[0][0], '[uzalo-call] recvSignal');
assert.strictEqual(warns[0][1], 416);
assert.strictEqual(warns[0][3], 5);
assert.strictEqual(nativeSent.length, 2);

// 2. Verify window.js failure close delay (4500ms) and notifyOutgoingFailure gating
const alerts = [], delays = [];
const winCtx = {{
  ASSETS_DIR: '/tmp/assets', lastState: null, camStartOff: false,
  win: {{ isDestroyed: () => false, setTitle: () => {{}}, destroy: () => {{}} }},
  w: {{ setTitle: () => {{}} }},
  setTimeout: (_fn, ms) => {{ delays.push(ms); return delays.length; }},
  clearTimeout: () => {{}},
  ensureWindow: () => winCtx.win, pushState: (st) => {{ winCtx.lastState = st; }},
  enterVideoMode: () => {{}}, send: () => {{}}, isIncomingPage: () => true,
  ipcMain: {{ on: () => {{}} }},
  require: (m) => m === './incoming' ? {{
    setOnUserClose: () => {{}}, isOpen: () => false, show: () => {{}}, close: () => {{}},
    notifyMissed: () => {{}},
    notifyOutgoingFailure: (st, code) => alerts.push({{ name: st.name, code }}),
  }} : {{ createStore: () => ({{}}) }},
}};
vm.runInNewContext({json.dumps(patched_win)}, winCtx);
(async () => {{
  // Outgoing recipientUnreachable -> alert + 4500ms
  await winCtx.onEngineMessage({{ type: 'state', phase: 'outgoing', name: 'Mẹ' }});
  await winCtx.onEngineMessage({{ type: 'close', statusCode: 'recipientUnreachable' }});
  assert.deepStrictEqual(alerts, [{{ name: 'Mẹ', code: 'recipientUnreachable' }}]);
  assert.strictEqual(delays[0], 4500);
  // Outgoing manual cancel ('ended') -> no alert + 1500ms
  await winCtx.onEngineMessage({{ type: 'state', phase: 'outgoing', name: 'Mẹ' }});
  await winCtx.onEngineMessage({{ type: 'close', statusCode: 'ended' }});
  assert.strictEqual(alerts.length, 1);
  assert.strictEqual(delays[1], 1500);
  // Connected call dropping with poorConnection -> no outgoing alert, 4500ms delay
  await winCtx.onEngineMessage({{ type: 'state', phase: 'connected', name: 'Mẹ' }});
  await winCtx.onEngineMessage({{ type: 'close', statusCode: 'poorConnection' }});
  assert.strictEqual(alerts.length, 1);
  assert.strictEqual(delays[2], 4500);
}})().catch((e) => {{ console.error(e); process.exit(1); }});
"""
        proc = subprocess.run(
            [node_bin, "-e", driver], capture_output=True, text=True, check=False
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_web_navigation_policy_denies_scripted_offlist_and_allows_zalo(self) -> None:
        # Positive legitimate-use cases
        self.assertEqual(
            _decide_web_navigation_action("https://chat.zalo.me/", is_user_gesture=False),
            "allow",
        )
        self.assertEqual(
            _decide_web_navigation_action("about:blank", is_user_gesture=False),
            "allow",
        )
        self.assertEqual(
            _decide_web_navigation_action("zalo://conversation?id=123", is_user_gesture=False),
            "desktop_uri",
        )
        self.assertEqual(
            _decide_web_navigation_action("https://example.com/doc", is_user_gesture=True),
            "open_external",
        )
        # Negative exploit cases: scripted navigation to foreign origin or download trap MUST block
        self.assertEqual(
            _decide_web_navigation_action("https://evil.example/phish", is_user_gesture=False),
            "block",
        )
        self.assertEqual(
            _decide_web_navigation_action("https://zalo.me/pc", is_user_gesture=False),
            "block",
        )
        self.assertEqual(
            _decide_web_navigation_action("", is_user_gesture=True),
            "block",
        )

    def test_spawn_detached_and_main_desktop_launch_isolate_stdio(self) -> None:
        with mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/systemd-run"), mock.patch(
            "uzalo.app.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0),
        ) as run_mock, mock.patch("uzalo.app.subprocess.Popen") as popen_mock:
            _spawn_detached(
                ["/tmp/app/AppRun", "--no-sandbox", "zalo://x?a=${HOME}"],
                extra_env={"ZALO_DESKTOP_FILE": "ualo.desktop"},
            )
            run_mock.assert_called_once()
            popen_mock.assert_not_called()
            cmd, kwargs = run_mock.call_args.args[0], run_mock.call_args.kwargs
            self.assertEqual(
                cmd,
                [
                    "/usr/bin/systemd-run",
                    "--user",
                    "--no-block",
                    "--collect",
                    "--setenv=ZALO_DESKTOP_FILE=ualo.desktop",
                    "--",
                    "/tmp/app/AppRun",
                    "--no-sandbox",
                    "zalo://x?a=$${HOME}",
                ],
            )
            self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
            self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
            self.assertIs(kwargs["stderr"], subprocess.DEVNULL)

        # Fallback to direct Popen when systemd-run exits non-zero (e.g. no user D-Bus)
        with mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/systemd-run"), mock.patch(
            "uzalo.app.subprocess.run",
            return_value=subprocess.CompletedProcess([], 1),
        ) as run_mock, mock.patch("uzalo.app.subprocess.Popen") as popen_mock:
            _spawn_detached(["/tmp/app/AppRun", "--no-sandbox", "zalo://x?a=${HOME}"])
            run_mock.assert_called_once()
            popen_mock.assert_called_once()
            cmd, kwargs = popen_mock.call_args.args[0], popen_mock.call_args.kwargs
            self.assertEqual(cmd, ["/tmp/app/AppRun", "--no-sandbox", "zalo://x?a=${HOME}"])
            self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
            self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
            self.assertIs(kwargs["stderr"], subprocess.DEVNULL)
            self.assertTrue(kwargs["start_new_session"])

        with mock.patch("uzalo.app.shutil.which", return_value=None), mock.patch(
            "uzalo.app.subprocess.Popen"
        ) as popen_mock:
            _spawn_detached(["/tmp/app/AppRun", "--no-sandbox"])
            cmd, kwargs = popen_mock.call_args.args[0], popen_mock.call_args.kwargs
            self.assertEqual(cmd, ["/tmp/app/AppRun", "--no-sandbox"])
            self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
            self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
            self.assertIs(kwargs["stderr"], subprocess.DEVNULL)
            self.assertTrue(kwargs["start_new_session"])

        with mock.patch(
            "uzalo.app._resolve_desktop_launch",
            return_value=(Path("/tmp/app/AppRun"), {}),
        ), mock.patch("uzalo.app._launch_desktop_mode", return_value=0) as launch_mock:
            self.assertEqual(app_main(["--minimized"]), 0)
            self.assertEqual(app_main(["--hidden"]), 0)
            self.assertEqual(launch_mock.call_count, 2)
            launch_mock.assert_called_with(
                minimized=True, detach=True, extra_args=None
            )

    def test_uninstall_sh_cleans_only_ualo_owned_autostart(self) -> None:
        uninstall_sh = (Path(__file__).resolve().parent.parent / "uninstall.sh").read_text(
            encoding="utf-8"
        )
        start = uninstall_sh.index('AUTOSTART_FILE="$HOME/.config/autostart/zalo.desktop"')
        end = uninstall_sh.index("\nfi", start) + 3
        snippet = uninstall_sh[start:end]

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            autostart = fake_home / ".config" / "autostart" / "zalo.desktop"
            autostart.parent.mkdir(parents=True)
            autostart.write_text(
                f"[Desktop Entry]\nExec={fake_home}/.local/bin/ualo --minimized\n",
                encoding="utf-8",
            )
            script = f'HOME="{fake_home}"\nBIN_DIR="$HOME/.local/bin"\n{snippet}\n'
            res = subprocess.run(["bash", "-euo", "pipefail", "-c", script], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertFalse(autostart.exists())

            # Unrelated autostart entry must be preserved
            autostart.write_text(
                "[Desktop Entry]\nExec=/opt/other-zalo/zalo --hidden\n",
                encoding="utf-8",
            )
            res2 = subprocess.run(["bash", "-euo", "pipefail", "-c", script], capture_output=True, text=True)
            self.assertEqual(res2.returncode, 0, msg=res2.stderr)
            self.assertTrue(autostart.exists())

    def test_install_sh_rewrites_autostart_to_ualo_wrapper(self) -> None:
        install_sh = (Path(__file__).resolve().parent.parent / "install.sh").read_text(
            encoding="utf-8"
        )
        start = install_sh.index('AUTOSTART_FILE="$HOME/.config/autostart/zalo.desktop"')
        end = install_sh.index("\nfi", start) + 3
        snippet = install_sh[start:end]

        cases = [
            (
                "Exec={home}/.local/share/ualo/desktop/appdir/zalo --hidden",
                "Exec={home}/.local/bin/ualo --minimized",
            ),
            (
                "Exec={home}/.local/share/uzalo/desktop/appdir/zalo --hidden",
                "Exec={home}/.local/bin/ualo --minimized",
            ),
            (
                "Exec={home}/.local/share/ualo/desktop/appdir/AppRun --no-sandbox --hidden",
                "Exec={home}/.local/bin/ualo --minimized",
            ),
            (
                "Exec={home}/.local/share/ualo/desktop/appdir/zalo",
                "Exec={home}/.local/bin/ualo",
            ),
            (
                "Exec={home}/.local/bin/ualo --minimized",
                "Exec={home}/.local/bin/ualo --minimized",
            ),
        ]
        for raw_exec, expected_exec in cases:
            with self.subTest(raw_exec=raw_exec), tempfile.TemporaryDirectory() as tmp:
                fake_home = Path(tmp)
                autostart = fake_home / ".config" / "autostart" / "zalo.desktop"
                autostart.parent.mkdir(parents=True)
                autostart.write_text(
                    f"[Desktop Entry]\nType=Application\n{raw_exec.format(home=fake_home)}\n",
                    encoding="utf-8",
                )
                script = (
                    f'HOME="{fake_home}"\n'
                    f'DATA_DIR="$HOME/.local/share/ualo"\n'
                    f'BIN_DIR="$HOME/.local/bin"\n'
                    f"{snippet}\n"
                )
                for _ in range(2):
                    res = subprocess.run(
                        ["bash", "-euo", "pipefail", "-c", script],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)
                self.assertIn(
                    expected_exec.format(home=fake_home),
                    autostart.read_text(encoding="utf-8"),
                )

    def test_telemetry_recording_permissions_26_week_cap_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "ualo-state"
            state_dir.mkdir(mode=0o755)
            os.chmod(state_dir, 0o755)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("APP_NO_TELEMETRY", None)
                self.assertTrue(record_feature_event("desktop_launch", state_dir=state_dir))
                self.assertEqual(stat.S_IMODE(state_dir.stat().st_mode), 0o700)
                self.assertTrue(record_feature_event("desktop_launch", state_dir=state_dir))
                self.assertTrue(
                    record_feature_event("zcall_outgoing", kind="timeouts", state_dir=state_dir)
                )
                # Invalid feature IDs or kinds fail closed without mutating stored counters
                self.assertFalse(record_feature_event("../escape", state_dir=state_dir))
                self.assertFalse(record_feature_event("BAD_UPPER", state_dir=state_dir))
                self.assertFalse(record_feature_event("desktop_launch", kind="clicks", state_dir=state_dir))

                telem_path = state_dir / "telemetry.json"
                self.assertTrue(telem_path.is_file())
                self.assertEqual(stat.S_IMODE(telem_path.stat().st_mode), 0o600)
                data = json.loads(telem_path.read_text(encoding="utf-8"))
                self.assertEqual(data["schema"], "dragon.telemetry.v1")
                self.assertEqual(data["repo"], "ualo")
                self.assertEqual(data["source"], "local_counters")
                self.assertEqual(len(data["weeks"]), 1)
                wk_obj = next(iter(data["weeks"].values()))
                self.assertEqual(wk_obj["version"], f"v{__version__}")
                self.assertEqual(wk_obj["active_users"], 1)
                self.assertEqual(wk_obj["features"]["desktop_launch"]["uses"], 2)
                self.assertEqual(wk_obj["features"]["zcall_outgoing"]["timeouts"], 1)

                # Seed 28 historical ISO weeks and verify rolling 26-week cap evicts oldest
                seeded_weeks = {
                    f"2025-W{w:02d}": {"version": "v0.1.0", "active_users": 1, "features": {}}
                    for w in range(1, 29)
                }
                telem_path.write_text(
                    json.dumps({"schema": "dragon.telemetry.v1", "repo": "ualo", "weeks": seeded_weeks}),
                    encoding="utf-8",
                )
                self.assertTrue(record_feature_event("app_quit", state_dir=state_dir))
                capped = json.loads(telem_path.read_text(encoding="utf-8"))
                self.assertEqual(len(capped["weeks"]), 26)
                self.assertNotIn("2025-W01", capped["weeks"])
                self.assertNotIn("2025-W03", capped["weeks"])
                self.assertIn("2025-W04", capped["weeks"])

    def test_telemetry_respects_app_no_telemetry_and_fail_open_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            disabled_dir = Path(tmp) / "disabled"
            with mock.patch.dict(os.environ, {"APP_NO_TELEMETRY": "1"}, clear=False):
                self.assertFalse(record_feature_event("desktop_launch", state_dir=disabled_dir))
                self.assertFalse((disabled_dir / "telemetry.json").exists())

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("APP_NO_TELEMETRY", None)
                state_dir = Path(tmp) / "recover"
                state_dir.mkdir(parents=True)
                telem_path = state_dir / "telemetry.json"

                for corrupt_payload in (b"{bad json", b"\xff\xfe\x00", b"[1, 2, 3]"):
                    telem_path.write_bytes(corrupt_payload)
                    self.assertTrue(record_feature_event("app_quit", state_dir=state_dir))
                    self.assertEqual(stat.S_IMODE(telem_path.stat().st_mode), 0o600)
                    recovered = json.loads(telem_path.read_text(encoding="utf-8"))
                    self.assertEqual(recovered["schema"], "dragon.telemetry.v1")
                    wk_obj = next(iter(recovered["weeks"].values()))
                    self.assertEqual(wk_obj["features"]["app_quit"]["uses"], 1)

                # Non-integer counter field resets cleanly instead of crashing
                wk_key = next(iter(recovered["weeks"].keys()))
                telem_path.write_text(
                    json.dumps({"weeks": {wk_key: {"features": {"app_quit": {"uses": "corrupt"}}}}}),
                    encoding="utf-8",
                )
                self.assertTrue(record_feature_event("app_quit", state_dir=state_dir))
                repaired = json.loads(telem_path.read_text(encoding="utf-8"))
                self.assertEqual(repaired["weeks"][wk_key]["features"]["app_quit"]["uses"], 1)

                # Fail-open on IO error (regular file passed as state_dir)
                blocker_file = Path(tmp) / "not-a-dir"
                blocker_file.write_text("x", encoding="utf-8")
                self.assertFalse(record_feature_event("app_quit", state_dir=blocker_file))

    def test_features_json_registry_and_cli_lifecycle_telemetry(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        reg_path = repo_root / "features.json"
        self.assertTrue(reg_path.is_file())
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        self.assertEqual(reg["schema"], "dragon.features.v1")
        self.assertEqual(reg["posture"], "active")
        feats = reg["features"]
        for fid in ("desktop_launch", "web_lite_mode", "notifications", "zcall_outgoing", "app_quit"):
            self.assertEqual(feats[fid]["criticality"], "core")
        for fid in ("uninstall", "tray_recovery", "autostart_migration", "self_test", "brand_icon_rebranding"):
            self.assertEqual(feats[fid]["criticality"], "vital_rare")
        for fid in ("chrome_backup_mode", "attention_settings_ui", "focus_dark_toggles"):
            self.assertEqual(feats[fid]["criticality"], "optional")
        for fid, meta in feats.items():
            for rel_p in meta["paths"]:
                self.assertTrue(
                    (repo_root / rel_p).exists(),
                    msg=f"features.json path missing for {fid}: {rel_p}",
                )

        # Verify CLI & desktop launch hooks emit expected telemetry events
        with (
            mock.patch("uzalo.app.record_feature_event") as rec_mock,
            mock.patch("uzalo.app._quit_running_instance", return_value=0),
            mock.patch("uzalo.app._apply_mode_cli", return_value=0),
            mock.patch("uzalo.app._resolve_desktop_launch", return_value=(Path("/tmp/AppRun"), {})),
            mock.patch("uzalo.app._spawn_detached"),
        ):
            self.assertEqual(app_main(["--quit"]), 0)
            self.assertEqual(app_main(["--mode", "calm"]), 0)
            self.assertEqual(_launch_desktop_mode(detach=True), 0)
            recorded = [(c.args, c.kwargs) for c in rec_mock.call_args_list]
            self.assertEqual(
                recorded,
                [
                    (("app_quit",), {}),
                    (("attention_settings_ui",), {}),
                    (("desktop_launch",), {}),
                ],
            )

        with (
            mock.patch("uzalo.app.record_feature_event") as rec_err_mock,
            mock.patch("uzalo.app._resolve_desktop_launch", return_value=None),
        ):
            self.assertEqual(_launch_desktop_mode(detach=True), 1)
            rec_err_mock.assert_called_once_with("desktop_launch", kind="errors")

    def test_runtime_desktop_telemetry_hooks_via_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        js_path = Path(__file__).resolve().parent.parent / "uzalo" / "runtime" / "uzalo_attention.js"
        window_sample = (
            'const CLOSE_DELAY_MS = 1500;\n'
            'const incoming = require("./incoming");\n'
            '// Closing the incoming notice without answering declines the call.\n'
            'incoming.setOnUserClose(() => send({ action: "reject" }));\n'
            'let closeTimer = null;\n'
            'async function onEngineMessage(m) {\n'
            '\tif (m.type === "state") {\n'
            '\t\tif (m.phase === "incoming") {\n'
            '\t\t\t// The Rust engine has already applied the missing-device policy.\n'
            '\t\t\tlastState = m;\n'
            '\t\t\tif (!incoming.isOpen()) camStartOff = false;\n'
            '\t\t\tincoming.show(m, ASSETS_DIR);\n'
            '\t\t\treturn;\n'
            '\t\t}\n'
            '\t\tif (incoming.isOpen()) {\n'
            '\t\t\tincoming.close();\n'
            '\t\t\t// Missed or declined before answering: nothing else to show.\n'
            '\t\t\tif (m.phase === "ended") {\n'
            '\t\t\t\tlastState = null;\n'
            '\t\t\t\tcamStartOff = false;\n'
            '\t\t\t\treturn;\n'
            '\t\t\t}\n'
            '\t\t}\n'
            '\t\tlastState = m;\n'
            '\t\tw.setTitle("Zalo Call - " + (m.name || "Zalo"));\n'
            '\t} else if (m.type === "close") {\n'
            '\t\tcamStartOff = false;\n'
            '\t\tif (incoming.isOpen()) incoming.close();\n'
            '\t\tpushState({\n'
            '\t\t\t...lastState,\n'
            '\t\t\tphase: "ended",\n'
            '\t\t\tstatusCode: m.statusCode || "ended",\n'
            '\t\t\tstatusParams: m.statusParams || {}\n'
            '\t\t});\n'
            '\t\tcloseTimer = setTimeout(() => {\n'
            '\t\t\tlastState = null;\n'
            '\t\t\tif (win && !win.isDestroyed()) win.destroy();\n'
            '\t\t}, CLOSE_DELAY_MS);\n'
            '\t}\n'
            '}\n'
            'function registerHandlers() {\n'
            '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n'
            '\t\tif (!isIncomingPage(event)) return;\n'
            '\t});\n'
            '\tipcMain.on("zcall-ui-action", (event, action) => {\n'
            '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {}\n'
            '\t});\n'
            '}\n'
        )
        patched_win, _ = patch_zcall_window_js(window_sample)

        with tempfile.TemporaryDirectory() as tmp:
            telem_path = Path(tmp) / "state" / "telemetry.json"
            driver = f"""
            const assert = require('assert');
            const fs = require('fs');
            const vm = require('vm');
            const {{ EventEmitter }} = require('events');
            const {{ createAttentionController }} = require({json.dumps(str(js_path))});

            const telemPath = {json.dumps(str(telem_path))};
            // Corrupt file recovers cleanly
            fs.mkdirSync(require('path').dirname(telemPath), {{ recursive: true }});
            fs.writeFileSync(telemPath, '{{broken json', 'utf8');

            let clock = Date.UTC(2026, 11, 26, 5, 0, 0) / 1000;
            const appEmitter = new EventEmitter();
            let rebuildOk = true;
            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
              inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
              telemetryPath: telemPath,
              platform: 'linux',
              pid: 4242,
              nowFn: () => clock,
              execFileFn: (_c, args, _o, cb) => {{
                const method = args[args.indexOf('--method') + 1];
                if (method === 'org.freedesktop.DBus.Properties.Get') return cb(null, "(<[':1.9@/StatusNotifierItem']>,)");
                return cb(null, '(uint32 9999,)');
              }}
            }});
            const reg = ctrl.register({{
              app: appEmitter,
              rebuildTray: () => rebuildOk
            }});
            // Tray recovery success + failure
            reg.verifyAndHealTray('dbus-missing', true);
            rebuildOk = false;
            reg.verifyAndHealTray('dbus-missing', true);
            // Notification + quit
            ctrl.handleV2Notification({{ title: 'Lan', body: 'Hi', tag: '123' }});
            appEmitter.emit('before-quit');

            // Outgoing zcall uses + timeout + error
            const winCtx = {{
              ASSETS_DIR: '/tmp/assets', lastState: null, camStartOff: false,
              win: {{ isDestroyed: () => false, setTitle: () => {{}}, destroy: () => {{}} }},
              w: {{ setTitle: () => {{}} }},
              global: {{ __uzaloAttention: ctrl }},
              setTimeout: () => 1, clearTimeout: () => {{}},
              ensureWindow: () => winCtx.win, pushState: (st) => {{ winCtx.lastState = st; }},
              enterVideoMode: () => {{}}, send: () => {{}}, isIncomingPage: () => true,
              ipcMain: {{ on: () => {{}} }},
              require: (m) => m === './incoming' ? {{
                setOnUserClose: () => {{}}, isOpen: () => false, show: () => {{}}, close: () => {{}},
                notifyMissed: () => {{}}, notifyOutgoingFailure: () => {{}},
              }} : {{ createStore: () => ({{}}) }},
            }};
            vm.runInNewContext({json.dumps(patched_win)}, winCtx);
            (async () => {{
              await winCtx.onEngineMessage({{ type: 'state', phase: 'outgoing', name: 'An' }});
              await winCtx.onEngineMessage({{ type: 'close', statusCode: 'recipientUnreachable' }});
              await winCtx.onEngineMessage({{ type: 'state', phase: 'outgoing', name: 'An' }});
              await winCtx.onEngineMessage({{ type: 'close', statusCode: 'serverUnreachable' }});

              delete require.cache[require.resolve(telemPath)];
              const data = require(telemPath);
              assert.strictEqual(data.schema, 'dragon.telemetry.v1');
              assert.strictEqual(data.repo, 'ualo');
              const mode = fs.statSync(telemPath).mode & 0o777;
              assert.strictEqual(mode, 0o600);
              assert.strictEqual(data.weeks['2026-W52'].version, 'v9.9.9');
              const f = data.weeks['2026-W52'].features;
              assert.strictEqual(f.tray_recovery.uses, 1);
              assert.strictEqual(f.tray_recovery.errors, 1);
              assert.strictEqual(f.notifications.uses, 1);
              assert.strictEqual(f.app_quit.uses, 1);
              assert.strictEqual(f.zcall_outgoing.uses, 2);
              assert.strictEqual(f.zcall_outgoing.timeouts, 1);
              assert.strictEqual(f.zcall_outgoing.errors, 1);

              // APP_NO_TELEMETRY=1 disables writes
              process.env.APP_NO_TELEMETRY = '1';
              assert.strictEqual(ctrl.recordTelemetry('notifications', 'uses'), false);
              delete require.cache[require.resolve(telemPath)];
              const after = require(telemPath);
              assert.strictEqual(after.weeks['2026-W52'].features.notifications.uses, 1);
            }})().catch((e) => {{ console.error(e); process.exit(1); }});
            """
            env = os.environ.copy()
            env.pop("APP_NO_TELEMETRY", None)
            env["UALO_VERSION"] = "v9.9.9"
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False, env=env
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_patch_v8_to_v9_upgrades_and_uninstall_purge_state(self) -> None:
        # 1. patch_zcall_window_js in-place v8 -> v9 upgrade matches fresh patch
        window_sample = (
            'const CLOSE_DELAY_MS = 1500;\n'
            'const incoming = require("./incoming");\n'
            '// Closing the incoming notice without answering declines the call.\n'
            'incoming.setOnUserClose(() => send({ action: "reject" }));\n'
            'let closeTimer = null;\n'
            'async function onEngineMessage(m) {\n'
            '\tif (m.type === "state") {\n'
            '\t\tif (m.phase === "incoming") {\n'
            '\t\t\t// The Rust engine has already applied the missing-device policy.\n'
            '\t\t\tlastState = m;\n'
            '\t\t\tif (!incoming.isOpen()) camStartOff = false;\n'
            '\t\t\tincoming.show(m, ASSETS_DIR);\n'
            '\t\t\treturn;\n'
            '\t\t}\n'
            '\t\tif (incoming.isOpen()) {\n'
            '\t\t\tincoming.close();\n'
            '\t\t\t// Missed or declined before answering: nothing else to show.\n'
            '\t\t\tif (m.phase === "ended") {\n'
            '\t\t\t\tlastState = null;\n'
            '\t\t\t\tcamStartOff = false;\n'
            '\t\t\t\treturn;\n'
            '\t\t\t}\n'
            '\t\t}\n'
            '\t\tw.setTitle("Zalo Call - " + (m.name || "Zalo"));\n'
            '\t} else if (m.type === "close") {\n'
            '\t\tcamStartOff = false;\n'
            '\t\tif (incoming.isOpen()) incoming.close();\n'
            '\t\tpushState({\n'
            '\t\t\t...lastState,\n'
            '\t\t\tphase: "ended",\n'
            '\t\t\tstatusCode: m.statusCode || "ended",\n'
            '\t\t\tstatusParams: m.statusParams || {}\n'
            '\t\t});\n'
            '\t\tcloseTimer = setTimeout(() => {\n'
            '\t\t\tlastState = null;\n'
            '\t\t\tif (win && !win.isDestroyed()) win.destroy();\n'
            '\t\t}, CLOSE_DELAY_MS);\n'
            '\t}\n'
            '}\n'
            'function registerHandlers() {\n'
            '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n'
            '\t\tif (!isIncomingPage(event)) return;\n'
            '\t});\n'
            '\tipcMain.on("zcall-ui-action", (event, action) => {\n'
            '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {}\n'
            '\t});\n'
            '}\n'
        )
        fresh_win, ch_fresh = patch_zcall_window_js(window_sample)
        self.assertTrue(ch_fresh)
        v8_win = (
            fresh_win.replace(
                "let lastIncomingState = null;\nlet outgoingTracked = false;",
                "let lastIncomingState = null;",
                1,
            )
            .replace(
                '\t\tif (m.phase === "outgoing" && !outgoingTracked) {\n'
                "\t\t\toutgoingTracked = true;\n"
                '\t\t\tif (typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                '\t\t\t\tglobal.__uzaloAttention.recordTelemetry("zcall_outgoing", "uses");\n'
                "\t\t\t}\n"
                '\t\t} else if (m.phase === "ended") {\n'
                "\t\t\toutgoingTracked = false;\n"
                "\t\t}\n"
                '\t\tw.setTitle("Ualo Call - " + (m.name || "Ualo"));',
                '\t\tw.setTitle("Ualo Call - " + (m.name || "Ualo"));',
                1,
            )
            .replace(
                "\t\toutgoingTracked = false;\n"
                "\t\tconst prevState = lastState;\n"
                '\t\tconst closeCode = m.statusCode || "ended";\n'
                "\t\tconst isFailureClose = FAILURE_CLOSE_CODES.has(closeCode);\n"
                '\t\tif (prevState && prevState.phase === "outgoing" && OUTGOING_ALERT_CODES.has(closeCode)) {\n'
                '\t\t\tif (typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                '\t\t\t\tglobal.__uzaloAttention.recordTelemetry("zcall_outgoing", closeCode === "recipientUnreachable" ? "timeouts" : "errors");\n'
                "\t\t\t}\n"
                '\t\t\tif (typeof incoming.notifyOutgoingFailure === "function") {\n'
                "\t\t\t\tincoming.notifyOutgoingFailure(prevState, closeCode, ASSETS_DIR);\n"
                "\t\t\t}\n"
                "\t\t}\n",
                "\t\tconst prevState = lastState;\n"
                '\t\tconst closeCode = m.statusCode || "ended";\n'
                "\t\tconst isFailureClose = FAILURE_CLOSE_CODES.has(closeCode);\n"
                '\t\tif (prevState && prevState.phase === "outgoing" && OUTGOING_ALERT_CODES.has(closeCode) && typeof incoming.notifyOutgoingFailure === "function") {\n'
                "\t\t\tincoming.notifyOutgoingFailure(prevState, closeCode, ASSETS_DIR);\n"
                "\t\t}\n",
                1,
            )
        )
        upgraded_win, ch_up = patch_zcall_window_js(v8_win)
        self.assertTrue(ch_up)
        self.assertEqual(upgraded_win, fresh_win)
        self.assertFalse(patch_zcall_window_js(upgraded_win)[1])

        # 2. patch_launcher_badge_js in-place v8 -> v9 upgrade + one-shot badge telemetry
        badge_sample = (
            'let _app = null, _lastCount = 0, _desktopFiles = null;\n'
            'function register({ app, ipcMain }) {\n'
            '\t\tif (app.setDesktopName) {\n'
            '\t\t\tapp.setDesktopName("zalo");\n'
            '\t\t}\n'
            '\tipcMain.on("zalo-notification-badge-count", (_event, rawCount) => {\n'
            '\t\tsetCount(rawCount);\n'
            '\t});\n'
            '}\n'
            'function setCount(count) {\n'
            '\ttry {\n'
            '\t\tif (_app && _app.setBadgeCount) {\n'
            '\t\t\t_app.setBadgeCount(count);\n'
            '\t\t}\n'
            '\t} catch (_) {}\n'
            '\tpublishUnityBadge(count);\n'
            '}\n'
        )
        # Re-test using canonical multiline anchor
        badge_sample_canon = badge_sample.replace(
            "let _app = null, _lastCount = 0, _desktopFiles = null;",
            "let _app = null;\nlet _lastCount = 0;\nlet _desktopFiles = null;",
        )
        fresh_badge, ch_fb = patch_launcher_badge_js(badge_sample_canon)
        self.assertTrue(ch_fb)
        v8_badge = (
            fresh_badge.replace(
                "let _desktopFiles = null;\nlet _inBadgeHook = false;\nlet _badgeTelemetrySent = false;",
                "let _desktopFiles = null;\nlet _inBadgeHook = false;",
                1,
            )
            .replace(
                '\t\t\t\tif (normalized > 0 && !_badgeTelemetrySent && typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                "\t\t\t\t\t_badgeTelemetrySent = true;\n"
                '\t\t\t\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
                "\t\t\t\t}\n",
                "",
                1,
            )
            .replace(
                '\tif (count > 0 && !_badgeTelemetrySent && typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                "\t\t_badgeTelemetrySent = true;\n"
                '\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
                "\t}\n",
                "",
                1,
            )
        )
        upgraded_badge, ch_ub = patch_launcher_badge_js(v8_badge)
        self.assertTrue(ch_ub)
        self.assertEqual(upgraded_badge, fresh_badge)
        self.assertFalse(patch_launcher_badge_js(upgraded_badge)[1])

        # 3. uninstall.sh --purge deletes ~/.local/state/ualo while default keeps it
        uninstall_path = Path(__file__).resolve().parent.parent / "uninstall.sh"
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            telem_file = fake_home / ".local" / "state" / "ualo" / "telemetry.json"
            telem_file.parent.mkdir(parents=True)
            telem_file.write_text('{"schema":"dragon.telemetry.v1"}\n', encoding="utf-8")
            env = {"HOME": str(fake_home), "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
            r_keep = subprocess.run(["bash", str(uninstall_path)], capture_output=True, text=True, env=env)
            self.assertEqual(r_keep.returncode, 0, msg=r_keep.stderr)
            self.assertTrue(telem_file.is_file())
            r_purge = subprocess.run(["bash", str(uninstall_path), "--purge"], capture_output=True, text=True, env=env)
            self.assertEqual(r_purge.returncode, 0, msg=r_purge.stderr)
            self.assertFalse(telem_file.parent.exists())

    def test_incoming_call_silent_click_to_answer_and_alias_vip_race_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")

        # 1. Verify v9 -> v10 in-place upgrade produces exact parity with fresh patch
        incoming_sample = (
            '"use strict";\n'
            'const path = require("path");\n'
            'const translate = (k) => k;\n'
            'const place = () => ({ x: 0, y: 0, width: 344, height: 232 });\n'
            'let win = null;\n'
            'let ready = false, pending = null, onUserClose = null, locale = "vi";\n'
            'function setOnUserClose(h) { onUserClose = h; }\n'
            'function show(state, assetsDir) {\n'
            '\tconst { BrowserWindow } = require("electron");\n'
            '\tpending = state;\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setBounds(place(state));\n'
            '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
            '\t\treturn;\n'
            '\t}\n'
            '\tready = false;\n'
            '\tconst notice = win = new BrowserWindow({\n'
            '\t\tshow: false,\n'
            '\t\ttitle: "Zalo: " + translate("incoming"),\n'
            '\t});\n'
            '\tnotice.webContents.on("did-finish-load", () => {\n'
            '\t\tif (win !== notice || notice.isDestroyed()) return;\n'
            '\t\tready = true;\n'
            '\t\tif (pending) notice.webContents.send("zcall-incoming-state", pending);\n'
            '\t\tnotice.showInactive();\n'
            "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
            "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
            '\t\tnotice.setAlwaysOnTop(true);\n'
            '\t\tnotice.moveTop();\n'
            '\t\tnotice.flashFrame(true);\n'
            '\t});\n'
            '\tnotice.on("close", () => {\n'
            '\t\t// The engine-driven close() clears `win` first; reaching here with the\n'
            '\t\t// notice still current means the user closed it, which declines the call.\n'
            '\t\tif (win !== notice) return;\n'
            '\t\twin = null; ready = false; pending = null;\n'
            '\t});\n'
            '\tnotice.on("closed", () => {\n'
            '\t\tif (win !== notice) return;\n'
            '\t\twin = null; ready = false; pending = null;\n'
            '\t});\n'
            '\tnotice.loadFile("incoming.html");\n'
            '}\n'
            'function close() {\n'
            '\tconst notice = win; win = null; ready = false; pending = null;\n'
            '\tif (notice && !notice.isDestroyed()) notice.destroy();\n'
            '}\n'
            'function setLocale(nextLocale) {\n'
            '\tif (win && !win.isDestroyed()) {\n'
            '\t\twin.setTitle("Zalo: " + translate("incoming"));\n'
            '\t}\n'
            '}\n'
            'function isOpen() {\n'
            '\treturn !!(win && !win.isDestroyed());\n'
            '}\n'
            'module.exports = {\n'
            '\tshow,\n'
            '\tclose,\n'
            '\tisOpen,\n'
            '\tsetLocale,\n'
            '\tsetOnUserClose\n'
            '};\n'
        )
        patched_v10, ch_fresh = patch_zcall_incoming_js(incoming_sample)
        self.assertTrue(ch_fresh)
        self.assertFalse(patch_zcall_incoming_js(patched_v10)[1])

        # Verify full v9 -> v10 in-place upgrade produces exact parity with fresh patch
        from uzalo.desktop_patches import _ZCALL_INCOMING_PAIRS

        v9_full = patched_v10
        v9_reverts = (
            (
                'let incomingNotif = null;\nlet incomingNotifCaller = "";\nlet silentIncoming = null;\nlet silentAssetsDir = null;\nlet silentCallerSig = "";\nlet silentCallerKey = "";\nlet activeCallerSig = "";\nlet activeCallerKey = "";\nlet currentCallDecision = null;\nconst missedNotifs = new Set();\nfunction getCallerSig(state) {\n\tconst n = state && state.name ? String(state.name).trim() : "";\n\tconst inv = state && state.inviter ? String(state.inviter).trim() : "";\n\treturn `${n}|${inv}`;\n}',
                'let incomingNotif = null;\nlet silentIncoming = null;\nlet currentCallDecision = null;\nconst missedNotifs = new Set();',
            ),
            (
                '\tsetLauncherUrgent(false);\n\tincomingNotifCaller = "";\n\tif (!incomingNotif) return;',
                '\tsetLauncherUrgent(false);\n\tif (!incomingNotif) return;',
            ),
            (
                '\tconst isSilent = Boolean(callDecision && callDecision.action === "silent");\n'
                '\tif (!isSilent && (!callDecision || callDecision.action === "active" || callDecision.priority === "vip" || callDecision.priority === "critical")) {',
                '\tif (!callDecision || callDecision.action === "active" || callDecision.priority === "vip" || callDecision.priority === "critical") {',
            ),
            (
                '\t\tconst titlePrefix = isSilent\n'
                '\t\t\t? (locale === "en" ? "Incoming call (silent) — " : "Cuộc gọi đến (im lặng) — ")\n'
                '\t\t\t: (locale === "en" ? "Incoming call — " : "Cuộc gọi đến — ");\n'
                '\t\tconst notif = new Notification({\n'
                '\t\t\ttitle: `${prefix}${titlePrefix}${caller}`,\n'
                '\t\t\tbody: `${desc} · ${actionHint}`,\n'
                '\t\t\ticon: resolveBrandIcon(assetsDir),\n'
                '\t\t\t...(isSilent ? { urgency: "low" } : { urgency: "critical" }),\n'
                '\t\t\ttimeoutType: "never",\n'
                '\t\t\tsilent: true\n'
                '\t\t});\n'
                '\t\tincomingNotif = notif;\n'
                '\t\tincomingNotifCaller = state && state.name ? String(state.name) : "";\n'
                '\t\tnotif.on("click", () => {\n'
                '\t\t\tif (win && !win.isDestroyed()) {\n'
                '\t\t\t\tif (win.isMinimized()) win.restore();\n'
                '\t\t\t\twin.show();\n'
                '\t\t\t\twin.setAlwaysOnTop(true, "screen-saver");\n'
                '\t\t\t\twin.moveTop();\n'
                '\t\t\t\twin.focus();\n'
                '\t\t\t} else if (silentIncoming) {\n'
                '\t\t\t\tconst targetState = silentIncoming;\n'
                '\t\t\t\tconst targetAssets = silentAssetsDir || assetsDir;\n'
                '\t\t\t\tsilentIncoming = null;\n'
                '\t\t\t\tsilentAssetsDir = null;\n'
                '\t\t\t\tsilentCallerSig = "";\n'
                '\t\t\t\tsilentCallerKey = "";\n'
                '\t\t\t\tshow(targetState, targetAssets, { ...(currentCallDecision || {}), action: "active" });\n'
                '\t\t\t} else {\n'
                '\t\t\t\tfocusMainWindow();\n'
                '\t\t\t}\n'
                '\t\t});\n'
                '\t\tnotif.on("close", () => {\n'
                '\t\t\tif (incomingNotif === notif) {\n'
                '\t\t\t\tincomingNotif = null;\n'
                '\t\t\t\tincomingNotifCaller = "";\n'
                '\t\t\t}\n'
                '\t\t});',
                '\t\tconst titlePrefix = locale === "en" ? "Incoming call — " : "Cuộc gọi đến — ";\n'
                '\t\tconst notif = new Notification({\n'
                '\t\t\ttitle: `${prefix}${titlePrefix}${caller}`,\n'
                '\t\t\tbody: `${desc} · ${actionHint}`,\n'
                '\t\t\ticon: resolveBrandIcon(assetsDir),\n'
                '\t\t\turgency: "critical",\n'
                '\t\t\ttimeoutType: "never",\n'
                '\t\t\tsilent: true\n'
                '\t\t});\n'
                '\t\tincomingNotif = notif;\n'
                '\t\tnotif.on("click", () => {\n'
                '\t\t\tif (win && !win.isDestroyed()) {\n'
                '\t\t\t\tif (win.isMinimized()) win.restore();\n'
                '\t\t\t\twin.show();\n'
                '\t\t\t\twin.setAlwaysOnTop(true, "screen-saver");\n'
                '\t\t\t\twin.moveTop();\n'
                '\t\t\t\twin.focus();\n'
                '\t\t\t} else {\n'
                '\t\t\t\tfocusMainWindow();\n'
                '\t\t\t}\n'
                '\t\t});\n'
                '\t\tnotif.on("close", () => {\n'
                '\t\t\tif (incomingNotif === notif) incomingNotif = null;\n'
                '\t\t});',
            ),
            ('function show(state, assetsDir, forcedDecision) {', 'function show(state, assetsDir) {'),
            (
                _ZCALL_INCOMING_PAIRS[2][1],
                '\tif (silentIncoming) {\n'
                '\t\tsilentIncoming = state;\n'
                '\t\treturn;\n'
                '\t}\n'
                '\tif (win && !win.isDestroyed()) {\n'
                '\t\twin.setBounds(place(state));\n'
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                '\t\treturn;\n'
                '\t}\n'
                '\tconst decision = global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === "function"\n'
                '\t\t? global.__uzaloAttention.evaluateIncomingCall(state)\n'
                '\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false };\n'
                '\tcurrentCallDecision = decision;\n'
                '\tif (decision.action === "silent") {\n'
                '\t\tsilentIncoming = state;\n'
                '\t\treturn;\n'
                '\t}\n'
                '\tsilentIncoming = null;\n'
                '\tready = false;',
            ),
            (
                'function close() {\n\tsilentIncoming = null;\n\tsilentAssetsDir = null;\n\tsilentCallerSig = "";\n\tsilentCallerKey = "";\n\tactiveCallerSig = "";\n\tactiveCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
                'function close() {\n\tsilentIncoming = null;\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
            ),
        )
        for new_s, old_s in v9_reverts:
            self.assertIn(new_s, v9_full)
            v9_full = v9_full.replace(new_s, old_s, 1)
        self.assertNotIn("silentCallerSig", v9_full)
        upgraded_v10, ch_up = patch_zcall_incoming_js(v9_full)
        self.assertTrue(ch_up)
        self.assertEqual(upgraded_v10, patched_v10)
        self.assertFalse(patch_zcall_incoming_js(upgraded_v10)[1])
        js_path = Path(__file__).resolve().parent.parent / "uzalo" / "runtime" / "uzalo_attention.js"
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = Path(tmp) / "settings.json"
            settings_path.write_text(
                json.dumps(
                    {
                        "attention": {
                            "mode": "deep_focus",
                            "vip_contacts": ["Mẹ"],
                            "repeat_call_breakthrough": True,
                            "repeat_call_window_sec": 180,
                            "calm_call_no_focus_steal": True,
                        }
                    }
                ),
                encoding="utf-8",
            )
            driver = f"""
            const assert = require('assert');
            const vm = require('vm');
            const {{ EventEmitter }} = require('events');
            const {{ createAttentionController }} = require({json.dumps(str(js_path))});

            let clock = 1000;
            const ctrl = createAttentionController({{
              settingsPath: {json.dumps(str(settings_path))},
              inboxPath: {json.dumps(str(Path(tmp) / 'inbox.json'))},
              nowFn: () => clock
            }});

            const createdWindows = [];
            const createdNotifs = [];
            class FakeBrowserWindow extends EventEmitter {{
              constructor(opts) {{
                super();
                this.opts = opts;
                this.destroyed = false;
                this.shown = false;
                this.shownInactive = false;
                this.focused = false;
                this.flashed = false;
                this.sent = [];
                this.webContents = new EventEmitter();
                this.webContents.send = (ch, payload) => this.sent.push([ch, payload]);
                createdWindows.push(this);
              }}
              isDestroyed() {{ return this.destroyed; }}
              isMinimized() {{ return false; }}
              restore() {{}}
              show() {{ this.shown = true; }}
              showInactive() {{ this.shownInactive = true; }}
              focus() {{ this.focused = true; }}
              moveTop() {{}}
              setAlwaysOnTop() {{}}
              setBounds() {{}}
              setTitle() {{}}
              flashFrame(v) {{ this.flashed = Boolean(v); }}
              loadFile() {{ this.webContents.emit('did-finish-load'); }}
              destroy() {{ this.destroyed = true; }}
            }}
            FakeBrowserWindow.getAllWindows = () => createdWindows.filter((w) => !w.destroyed);

            class FakeNotification extends EventEmitter {{
              constructor(opts) {{
                super();
                this.opts = opts;
                this.closed = false;
                this.shown = false;
                createdNotifs.push(this);
              }}
              static isSupported() {{ return true; }}
              show() {{ this.shown = true; }}
              close() {{ this.closed = true; this.emit('close'); }}
            }}

            const sandboxGlobal = {{ __uzaloAttention: ctrl }};
            const mod = {{ exports: {{}} }};
            const customRequire = (name) => {{
              if (name === 'electron') return {{ BrowserWindow: FakeBrowserWindow, Notification: FakeNotification }};
              if (name === 'child_process') return {{ execFile: (_c, _a, _o, cb) => cb && cb(null) }};
              return require(name);
            }};
            vm.runInNewContext({json.dumps(patched_v10)}, {{
              module: mod,
              exports: mod.exports,
              require: customRequire,
              process: {{ ...process, platform: 'linux' }},
              global: sandboxGlobal
            }});
            const incoming = mod.exports;

            // Case A: Non-VIP call in deep_focus -> no popup, posts silent low-urgency OS notification, click opens popup
            incoming.show({{ name: 'Khách A', video: false }}, '/tmp');
            assert.strictEqual(createdWindows.length, 0);
            assert.strictEqual(incoming.isOpen(), true);
            assert.strictEqual(createdNotifs.length, 1);
            assert.strictEqual(createdNotifs[0].opts.urgency, 'low');
            assert.ok(createdNotifs[0].opts.title.includes('Khách A'));

            // Alias update for same non-VIP call does NOT falsely trigger repeat breakthrough, updates notif title
            clock += 0.005;
            incoming.show({{ name: 'Anh Khách A', video: false }}, '/tmp');
            assert.strictEqual(createdWindows.length, 0);
            assert.strictEqual(createdNotifs.length, 2);
            assert.strictEqual(createdNotifs[0].closed, true);
            assert.strictEqual(createdNotifs[1].opts.urgency, 'low');
            assert.ok(createdNotifs[1].opts.title.includes('Anh Khách A'));

            // Clicking the silent OS notification immediately materializes the accept popup as active
            createdNotifs[1].emit('click');
            assert.strictEqual(createdWindows.length, 1);
            assert.strictEqual(createdWindows[0].shown, true);
            assert.strictEqual(createdWindows[0].focused, true);
            incoming.close();
            assert.strictEqual(incoming.isOpen(), false);

            // Case B: Genuine 2nd call from same non-VIP within 180s still breaks through via repeat_call_breakthrough
            clock += 45;
            incoming.show({{ name: 'Anh Khách A', video: false }}, '/tmp');
            assert.strictEqual(createdWindows.length, 2);
            assert.strictEqual(createdWindows[1].shownInactive, true);
            incoming.close();

            // Case C: 5ms getAliasName race — Frame #1 has pre-alias name (silent), Frame #2 resolves VIP alias 'Mẹ' -> opens popup!
            clock += 100;
            incoming.show({{ name: 'Nguyen Thi X', video: false }}, '/tmp');
            assert.strictEqual(createdWindows.length, 2);
            const silentVipNotif = createdNotifs[createdNotifs.length - 1];
            assert.strictEqual(silentVipNotif.opts.urgency, 'low');

            clock += 0.005;
            incoming.show({{ name: 'Mẹ', video: false }}, '/tmp');
            assert.strictEqual(createdWindows.length, 3);
            assert.strictEqual(createdWindows[2].shownInactive, true);
            assert.strictEqual(createdWindows[2].flashed, true);
            assert.strictEqual(silentVipNotif.closed, true);
            const upgradedVipNotif = createdNotifs[createdNotifs.length - 1];
            assert.strictEqual(upgradedVipNotif.opts.urgency, 'critical');
            assert.ok(upgradedVipNotif.opts.title.includes('[VIP]'));
            assert.ok(upgradedVipNotif.opts.title.includes('Mẹ'));
            incoming.close();
            """
            proc = subprocess.run(
                [node_bin, "-e", driver], capture_output=True, text=True, check=False
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_recent_vip_candidates_and_gtk_quick_add(self) -> None:
        import time as _time
        from uzalo.ui_attention import build_attention_panel

        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp) / "cfg"
            inbox = InboxStore(path=Path(tmp) / "inbox.json")
            now = int(_time.time())
            inbox.record_event(
                item_id="msg:an",
                kind="message",
                priority="normal",
                sender="Sếp An",
                preview="Xem giúp báo cáo",
                now_ts=now - 200,
            )
            inbox.record_event(
                item_id="call:me",
                kind="missed_call",
                priority="missed_call",
                sender="Mẹ",
                preview="Cuộc gọi nhỡ",
                now_ts=now - 50,
            )
            inbox.record_event(
                item_id="msg:me",
                kind="message",
                priority="normal",
                sender="mẹ",
                preview="Gọi lại mẹ nhé",
                now_ts=now - 60,
            )
            inbox.record_event(
                item_id="msg:generic",
                kind="message",
                priority="normal",
                sender="Ualo",
                preview="System",
                now_ts=now - 40,
            )
            inbox.dismiss_item("msg:an", now_ts=now - 190)

            # Most recent first, deduplicated across call+message, generic ignored, dismissed <24h kept
            cands = list_recent_vip_candidates(inbox, [], now_ts=now)
            self.assertEqual(
                cands,
                [
                    {"sender": "Mẹ", "kind": "missed_call"},
                    {"sender": "Sếp An", "kind": "message"},
                ],
            )
            # Diacritic-insensitive exclusion when already covered by VIP list
            filtered = list_recent_vip_candidates(inbox, ["sep an"], now_ts=now)
            self.assertEqual(filtered, [{"sender": "Mẹ", "kind": "missed_call"}])

            # Headless GTK 3 quick-add saves to settings and removes added sender from popover
            os.environ.setdefault("GDK_BACKEND", "wayland,x11")
            import gi

            gi.require_version("Gtk", "3.0")
            from gi.repository import Gtk

            store = SettingsStore(config_dir=cfg_dir)
            panel = build_attention_panel(settings_store=store, inbox_store=inbox)
            win = Gtk.Window()
            win.add(panel.root)
            panel.root.show_all()

            initial = panel._refresh_recent_vip_menu()
            self.assertEqual([c["sender"] for c in initial], ["Mẹ", "Sếp An"])
            with mock.patch("uzalo.ui_attention.record_feature_event") as vip_rec_mock:
                panel._add_vip_contact("Mẹ")
            vip_rec_mock.assert_called_once_with("recent_vip_quick_add")
            self.assertEqual(
                SettingsStore(config_dir=cfg_dir).settings.attention.vip_contacts,
                ["Mẹ"],
            )
            self.assertEqual(panel._vip_entry.get_text(), "Mẹ")
            remaining = panel._refresh_recent_vip_menu()
            self.assertEqual([c["sender"] for c in remaining], ["Sếp An"])
            win.destroy()

    def test_version_parity_between_python_and_js_runtime(self) -> None:
        js_path = (
            Path(__file__).resolve().parent.parent
            / "uzalo"
            / "runtime"
            / "uzalo_attention.js"
        )
        js_src = js_path.read_text(encoding="utf-8")
        self.assertIn(f'const DEFAULT_UALO_VERSION = "v{__version__}";', js_src)

    def test_x4_isolated_dbus_session_and_proc_exe_readlink(self) -> None:
        # 1. /proc/<pid>/exe readlink -e check matching Linux desktop process targeting (no xvfb).
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            proc_exe = Path(f"/proc/{child.pid}/exe")
            resolved = subprocess.check_output(
                ["readlink", "-e", str(proc_exe)], text=True, timeout=5
            ).strip()
            self.assertEqual(resolved, os.path.realpath(sys.executable))
        finally:
            child.terminate()
            child.wait(timeout=5)

        # 2. Isolated dbus-run-session probe invoking real gdbus + attention controller without xvfb.
        dbus_bin = shutil.which("dbus-run-session")
        gdbus_bin = shutil.which("gdbus")
        node_bin = shutil.which("node")
        if dbus_bin and gdbus_bin and node_bin:
            runtime_js = (
                Path(__file__).resolve().parent.parent
                / "uzalo"
                / "runtime"
                / "uzalo_attention.js"
            )
            with tempfile.TemporaryDirectory() as tmp:
                driver = f"""
                const assert = require('assert');
                const {{ createAttentionController, checkProcessTrayRegistered }} = require({json.dumps(str(runtime_js))});
                const ctrl = createAttentionController({{
                  settingsPath: {json.dumps(str(Path(tmp) / 'cfg' / 'settings.json'))},
                  inboxPath: {json.dumps(str(Path(tmp) / 'data' / 'inbox.json'))},
                  telemetryPath: {json.dumps(str(Path(tmp) / 'state' / 'telemetry.json'))},
                  platform: 'linux',
                  pid: process.pid
                }});
                checkProcessTrayRegistered({{ pid: process.pid, platform: 'linux' }}, (res) => {{
                  assert.strictEqual(res.watcherAvailable, false);
                  assert.strictEqual(res.registered, false);
                  assert.strictEqual(res.transientError, undefined);
                  const reg = ctrl.register({{ app: {{ on: () => {{}} }}, rebuildTray: () => true }});
                  assert.strictEqual(typeof reg.verifyAndHealTray, 'function');
                }});
                """
                proc = subprocess.run(
                    [dbus_bin, "--", node_bin, "-e", driver],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_split_critic_security_and_edge_regressions(self) -> None:
        # 1. Recent VIP sanitizer handles commas, >80-char names, underscores, and 50-item cap
        import time as _time
        from uzalo.ui_attention import build_attention_panel

        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp) / "cfg"
            inbox = InboxStore(path=Path(tmp) / "inbox.json")
            now = int(_time.time())
            inbox.record_event(
                item_id="msg:comma",
                kind="message",
                priority="normal",
                sender="Nhóm Sales, Marketing",
                preview="hi",
                now_ts=now - 10,
            )
            inbox.record_event(
                item_id="msg:long",
                kind="message",
                priority="normal",
                sender="x" * 85,
                preview="too long",
                now_ts=now - 5,
            )
            inbox.record_event(
                item_id="msg:under",
                kind="message",
                priority="normal",
                sender="nguyen_van_a",
                preview="underscore",
                now_ts=now - 20,
            )
            cands = list_recent_vip_candidates(inbox, [], now_ts=now)
            self.assertEqual(
                [c["sender"] for c in cands],
                ["Nhóm Sales Marketing", "nguyen_van_a"],
            )

            os.environ.setdefault("GDK_BACKEND", "wayland,x11")
            import gi

            gi.require_version("Gtk", "3.0")
            from gi.repository import Gtk

            store = SettingsStore(config_dir=cfg_dir)
            panel = build_attention_panel(settings_store=store, inbox_store=inbox)
            win = Gtk.Window()
            win.add(panel.root)
            panel.root.show_all()
            panel._refresh_recent_vip_menu()
            lbl_pairs = []
            for child in panel._recent_vip_box.get_children():
                for sub in child.get_child().get_children():
                    if isinstance(sub, Gtk.Label):
                        lbl_pairs.append((sub.get_label(), sub.get_text()))
            self.assertIn(("💬 nguyen__van__a", "💬 nguyen_van_a"), lbl_pairs)

            with mock.patch("uzalo.ui_attention.record_feature_event") as rec_mock:
                panel._add_vip_contact("An, Kế toán")
                self.assertEqual(
                    SettingsStore(config_dir=cfg_dir).settings.attention.vip_contacts,
                    ["An Kế toán"],
                )
                self.assertEqual(rec_mock.call_count, 1)

                panel._add_vip_contact("y" * 85)
                self.assertEqual(rec_mock.call_count, 1)
                self.assertIn("Không thể thêm VIP", panel._save_status.get_text())
            win.destroy()

        # 2. IPC v1-notify blocks /dev/zero icon paths; calm-mode alias VIP race & A->B->A recheck
        node_bin = shutil.which("node")
        if node_bin:
            runtime_js = (
                Path(__file__).resolve().parent.parent
                / "uzalo"
                / "runtime"
                / "uzalo_attention.js"
            )
            raw_incoming = (
                '"use strict";\n'
                'const path = require("path");\n'
                'const translate = (k) => k;\n'
                'const place = () => ({ x: 0, y: 0, width: 344, height: 232 });\n'
                'let win = null;\n'
                'let ready = false, pending = null, onUserClose = null, locale = "vi";\n'
                'function setOnUserClose(h) { onUserClose = h; }\n'
                'function show(state, assetsDir) {\n'
                '\tconst { BrowserWindow } = require("electron");\n'
                '\tpending = state;\n'
                '\tif (win && !win.isDestroyed()) {\n'
                '\t\twin.setBounds(place(state));\n'
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                '\t\treturn;\n'
                '\t}\n'
                '\tready = false;\n'
                '\tconst notice = win = new BrowserWindow({\n'
                '\t\tshow: false,\n'
                '\t\ttitle: "Zalo: " + translate("incoming"),\n'
                '\t});\n'
                '\tnotice.webContents.on("did-finish-load", () => {\n'
                '\t\tif (win !== notice || notice.isDestroyed()) return;\n'
                '\t\tready = true;\n'
                '\t\tif (pending) notice.webContents.send("zcall-incoming-state", pending);\n'
                '\t\tnotice.showInactive();\n'
                "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
                "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
                '\t\tnotice.setAlwaysOnTop(true);\n'
                '\t\tnotice.moveTop();\n'
                '\t\tnotice.flashFrame(true);\n'
                '\t});\n'
                '\tnotice.on("close", () => {\n'
                '\t\t// The engine-driven close() clears `win` first; reaching here with the\n'
                '\t\t// notice still current means the user closed it, which declines the call.\n'
                '\t\tif (win !== notice) return;\n'
                '\t\twin = null; ready = false; pending = null;\n'
                '\t});\n'
                '\tnotice.on("closed", () => {\n'
                '\t\tif (win !== notice) return;\n'
                '\t\twin = null; ready = false; pending = null;\n'
                '\t});\n'
                '\tnotice.loadFile("incoming.html");\n'
                '}\n'
                'function close() {\n'
                '\tconst notice = win; win = null; ready = false; pending = null;\n'
                '\tif (notice && !notice.isDestroyed()) notice.destroy();\n'
                '}\n'
                'function setLocale(nextLocale) {\n'
                '\tif (win && !win.isDestroyed()) {\n'
                '\t\twin.setTitle("Zalo: " + translate("incoming"));\n'
                '\t}\n'
                '}\n'
                'function isOpen() {\n'
                '\treturn !!(win && !win.isDestroyed());\n'
                '}\n'
                'module.exports = {\n'
                '\tshow,\n'
                '\tclose,\n'
                '\tisOpen,\n'
                '\tsetLocale,\n'
                '\tsetOnUserClose\n'
                '};\n'
            )
            patched_v11, changed = patch_zcall_incoming_js(raw_incoming)
            self.assertEqual(changed, True)
            _, second = patch_zcall_incoming_js(patched_v11)
            self.assertEqual(second, False)
            # Also verify v10 -> v11 in-place upgrade produces exact parity with fresh patch_zcall_incoming_js
            v10_sim = patched_v11
            v10_reverts = (
                (
                    'let silentCallerKey = "";\nlet activeCallerSig = "";\nlet activeCallerKey = "";\nlet currentCallDecision = null;',
                    'let silentCallerKey = "";\nlet currentCallDecision = null;',
                ),
                (
                    '\tif (win && !win.isDestroyed()) {\n'
                    '\t\twin.setBounds(place(state));\n'
                    '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                    '\t\tconst prevSig = activeCallerSig;\n'
                    '\t\tconst prevKey = activeCallerKey;\n'
                    '\t\tconst nextSig = getCallerSig(state);\n'
                    '\t\tlet upgradedToPriority = false;\n'
                    '\t\tif (nextSig !== prevSig && global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === "function") {\n'
                    '\t\t\tactiveCallerSig = nextSig;\n'
                    '\t\t\tconst prevPriority = currentCallDecision ? currentCallDecision.priority : "normal";\n'
                    '\t\t\tconst reDecision = global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey });\n'
                    '\t\t\tcurrentCallDecision = reDecision;\n'
                    '\t\t\tactiveCallerKey = (reDecision && reDecision.callerKey) || activeCallerKey;\n'
                    '\t\t\tconst isNowUrgent = Boolean(reDecision && (reDecision.priority === "vip" || reDecision.priority === "critical"));\n'
                    '\t\t\tconst wasUrgent = prevPriority === "vip" || prevPriority === "critical";\n'
                    '\t\t\tif (isNowUrgent && !wasUrgent) {\n'
                    '\t\t\t\tupgradedToPriority = true;\n'
                    '\t\t\t\tif (typeof win.flashFrame === "function") win.flashFrame(true);\n'
                    '\t\t\t}\n'
                    '\t\t}\n'
                    '\t\tif (incomingNotif && (upgradedToPriority || nextSig !== prevSig)) {\n'
                    '\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n'
                    '\t\t}\n'
                    '\t\treturn;\n'
                    '\t}',
                    '\tif (win && !win.isDestroyed()) {\n'
                    '\t\twin.setBounds(place(state));\n'
                    '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                    '\t\tconst nextCaller = state && state.name ? String(state.name) : "";\n'
                    '\t\tif (incomingNotif && nextCaller && nextCaller !== incomingNotifCaller) {\n'
                    '\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n'
                    '\t\t}\n'
                    '\t\treturn;\n'
                    '\t}',
                ),
                (
                    '\tsilentCallerKey = "";\n\tactiveCallerSig = getCallerSig(state);\n\tactiveCallerKey = (decision && decision.callerKey) || "";\n\tready = false;',
                    '\tsilentCallerKey = "";\n\tready = false;',
                ),
                (
                    '\tsilentCallerKey = "";\n\tactiveCallerSig = "";\n\tactiveCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
                    '\tsilentCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
                ),
            )
            for new_s, old_s in v10_reverts:
                self.assertIn(new_s, v10_sim)
                v10_sim = v10_sim.replace(new_s, old_s, 1)
            upgraded_v11, ch_v11 = patch_zcall_incoming_js(v10_sim)
            self.assertEqual(ch_v11, True)
            self.assertEqual(upgraded_v11, patched_v11)

            with tempfile.TemporaryDirectory() as tmp:
                cfg_file = Path(tmp) / "settings.json"
                cfg_file.write_text(
                    json.dumps(
                        {
                            "attention": {
                                "mode": "calm",
                                "calm_call_no_focus_steal": True,
                                "vip_contacts": ["Mẹ"],
                                "repeat_call_breakthrough": True,
                                "repeat_call_window_sec": 180,
                            }
                        }
                    ),
                    encoding="utf-8",
                )
                driver = f"""
                const assert = require('assert');
                const vm = require('vm');
                const EventEmitter = require('events');
                const {{ createAttentionController }} = require({json.dumps(str(runtime_js))});
                let clock = 2000;
                const ipcHandlers = new Map();
                const notifRecords = [];
                const wins = [];
                class FakeNotif extends EventEmitter {{
                  constructor(opts) {{ super(); this.opts = opts; notifRecords.push(this); }}
                  static isSupported() {{ return true; }}
                  show() {{}}
                  close() {{ this.emit('close'); }}
                }}
                class FakeWin extends EventEmitter {{
                  constructor() {{ super(); this.destroyed = false; this.flashed = false; this.webContents = new EventEmitter(); this.webContents.send = () => {{}}; wins.push(this); }}
                  isDestroyed() {{ return this.destroyed; }}
                  setBounds() {{}}
                  setAlwaysOnTop() {{}}
                  moveTop() {{}}
                  show() {{}}
                  showInactive() {{}}
                  focus() {{}}
                  flashFrame(v) {{ this.flashed = Boolean(v); }}
                  loadFile() {{}}
                  destroy() {{ this.destroyed = true; }}
                }}
                const ctrl = createAttentionController({{
                  settingsPath: {json.dumps(str(cfg_file))},
                  inboxPath: {json.dumps(str(Path(tmp) / 'inbox.json'))},
                  telemetryPath: {json.dumps(str(Path(tmp) / 'telemetry.json'))},
                  platform: 'linux',
                  nowFn: () => clock
                }});
                ctrl.register({{
                  app: new EventEmitter(),
                  BrowserWindow: FakeWin,
                  Notification: FakeNotif,
                  ipcMain: {{ on: (ch, fn) => ipcHandlers.set(ch, fn) }}
                }});

                // IPC v1-notify drops /dev/zero icon path
                const evt = {{ returnValue: null }};
                ipcHandlers.get('uzalo-attention:v1-notify')(evt, {{ title: 'An', body: 'hi', icon: '/dev/zero' }});
                assert.strictEqual(notifRecords.length, 1);
                assert.notStrictEqual(notifRecords[0].opts.icon, '/dev/zero');

                // A -> B -> A recheck on same call does NOT falsely trigger repeat breakthrough
                const d1 = ctrl.evaluateIncomingCall({{ name: 'Nguyen Thi X' }});
                const d2 = ctrl.evaluateIncomingCall({{ name: 'Anh Khach A' }}, {{ recheck: true, prevCallerKey: d1.callerKey }});
                const d3 = ctrl.evaluateIncomingCall({{ name: 'Nguyen Thi X' }}, {{ recheck: true, prevCallerKey: d2.callerKey }});
                assert.strictEqual(d3.isRepeatBreakthrough, false);
                assert.strictEqual(d3.priority, 'normal');

                // Calm-mode alias VIP race re-evaluates, flashes win, and upgrades notif to [VIP]
                const mod = {{ exports: {{}} }};
                const stubReq = (n) => n === 'electron' ? {{ BrowserWindow: FakeWin, Notification: FakeNotif }} : (n === 'child_process' ? {{ execFile: (_c, _a, _o, cb) => cb && cb(null) }} : require(n));
                vm.runInNewContext({json.dumps(patched_v11)}, {{
                  module: mod,
                  exports: mod.exports,
                  require: stubReq,
                  process: {{ ...process, platform: 'linux' }},
                  global: {{ __uzaloAttention: ctrl }},
                  place: () => ({{ x: 0, y: 0, width: 320, height: 120 }}),
                  translate: (k) => k,
                  win: null,
                  ready: false,
                  pending: null
                }});
                // Materialize window via did-finish-load inside patch script: inspect via FakeWin instance
                clock += 300;
                mod.exports.show({{ name: 'Nguyen Van Y' }}, '/tmp');
                wins[wins.length - 1].webContents.emit('did-finish-load');
                assert.strictEqual(wins[wins.length - 1].flashed, false);
                clock += 0.005;
                mod.exports.show({{ name: 'Mẹ' }}, '/tmp');
                assert.strictEqual(wins[wins.length - 1].flashed, true);
                assert.strictEqual(notifRecords[notifRecords.length - 1].opts.urgency, 'critical');
                assert.strictEqual(notifRecords[notifRecords.length - 1].opts.title.includes('[VIP]'), true);
                """
                proc = subprocess.run(
                    [node_bin, "-e", driver],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_appimage_pin_parity_across_install_config_and_docs(self) -> None:
        import re
        from urllib.parse import unquote
        from uzalo.config import ZALO_DESKTOP_RELEASE_URL, ZALO_DESKTOP_SHA256

        repo_root = Path(__file__).resolve().parent.parent
        install_src = (repo_root / "install.sh").read_text(encoding="utf-8")
        url_match = re.search(r'^APPIMAGE_URL="([^"]+)"$', install_src, re.MULTILINE)
        sha_match = re.search(r'^EXPECTED_SHA256="([0-9a-f]{64})"$', install_src, re.MULTILINE)
        self.assertIsNotNone(url_match)
        self.assertIsNotNone(sha_match)
        assert url_match is not None and sha_match is not None

        self.assertEqual(url_match.group(1), ZALO_DESKTOP_RELEASE_URL)
        self.assertEqual(sha_match.group(1), ZALO_DESKTOP_SHA256)

        pinned_filename = unquote(ZALO_DESKTOP_RELEASE_URL.rsplit("/", 1)[-1])
        for doc_name in ("PRIVACY.md", "SECURITY.md"):
            doc_text = (repo_root / doc_name).read_text(encoding="utf-8")
            self.assertIn(pinned_filename, doc_text, msg=f"{doc_name} missing {pinned_filename}")
            self.assertIn(ZALO_DESKTOP_SHA256, doc_text, msg=f"{doc_name} missing SHA-256")

    def test_install_sh_preflight_arch_and_prerequisites(self) -> None:
        install_sh = Path(__file__).resolve().parent.parent / "install.sh"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / "home"
            fake_home.mkdir()
            env_base = {
                "HOME": str(fake_home),
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            }

            # Sourcing install.sh loads helpers without executing the installer
            src_res = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", f'source "{install_sh}"'],
                capture_output=True,
                text=True,
                env=env_base,
                check=False,
            )
            self.assertEqual(src_res.returncode, 0, msg=src_res.stderr)
            self.assertFalse((fake_home / ".local" / "share" / "ualo").exists())

            def _make_uname(os_out: str, arch_out: str) -> Path:
                bin_dir = tmp_path / f"bin-{os_out}-{arch_out}"
                bin_dir.mkdir(exist_ok=True)
                uname_path = bin_dir / "uname"
                uname_path.write_text(
                    "#!/usr/bin/env bash\n"
                    'if [[ "${1:-}" == "-s" ]]; then\n'
                    f'  echo "{os_out}"\n'
                    'elif [[ "${1:-}" == "-m" ]]; then\n'
                    f'  echo "{arch_out}"\n'
                    "else\n"
                    f'  echo "{os_out}"\n'
                    "fi\n",
                    encoding="utf-8",
                )
                uname_path.chmod(0o755)
                return bin_dir

            # Non-Linux rejected
            darwin_bin = _make_uname("Darwin", "x86_64")
            r_os = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", f'source "{install_sh}" && preflight_check'],
                capture_output=True,
                text=True,
                env={"HOME": str(fake_home), "PATH": f"{darwin_bin}:{env_base['PATH']}"},
                check=False,
            )
            self.assertNotEqual(r_os.returncode, 0)
            self.assertIn("Darwin", r_os.stderr)
            self.assertIn("Linux", r_os.stderr)

            # Non-x86_64 rejected
            arm_bin = _make_uname("Linux", "aarch64")
            r_arch = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", f'source "{install_sh}" && preflight_check'],
                capture_output=True,
                text=True,
                env={"HOME": str(fake_home), "PATH": f"{arm_bin}:{env_base['PATH']}"},
                check=False,
            )
            self.assertNotEqual(r_arch.returncode, 0)
            self.assertIn("x86_64", r_arch.stderr)
            self.assertIn("aarch64", r_arch.stderr)

            # Missing required tool (curl) rejected explicitly
            no_curl_bin = tmp_path / "bin-no-curl"
            no_curl_bin.mkdir()
            uname_ok = _make_uname("Linux", "x86_64") / "uname"
            os.symlink(uname_ok, no_curl_bin / "uname")
            for tool in ("bash", "sha256sum", "python3", "sed", "find", "readlink", "dirname"):
                resolved = shutil.which(tool)
                if resolved:
                    os.symlink(resolved, no_curl_bin / tool)
            r_curl = subprocess.run(
                [
                    str(shutil.which("bash") or "/bin/bash"),
                    "-euo",
                    "pipefail",
                    "-c",
                    f'source "{install_sh}" && preflight_check',
                ],
                capture_output=True,
                text=True,
                env={"HOME": str(fake_home), "PATH": str(no_curl_bin)},
                check=False,
            )
            self.assertNotEqual(r_curl.returncode, 0)
            self.assertIn("curl", r_curl.stderr)

            # Healthy Linux x86_64 passes
            ok_bin = _make_uname("Linux", "x86_64")
            r_ok = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", f'source "{install_sh}" && preflight_check'],
                capture_output=True,
                text=True,
                env={"HOME": str(fake_home), "PATH": f"{ok_bin}:{env_base['PATH']}"},
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, msg=r_ok.stderr)

    def test_install_sh_legacy_migration_merges_when_target_exists(self) -> None:
        install_sh = Path(__file__).resolve().parent.parent / "install.sh"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env = {
                "HOME": str(tmp_path),
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            }

            # Case A: target absent -> clean move
            src_a = tmp_path / "src_a"
            dst_a = tmp_path / "dst_a"
            src_a.mkdir()
            (src_a / "a.txt").write_text("alpha", encoding="utf-8")
            r_a = subprocess.run(
                [
                    "bash",
                    "-euo",
                    "pipefail",
                    "-c",
                    f'source "{install_sh}" && migrate_legacy_dir "{src_a}" "{dst_a}"',
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(r_a.returncode, 0, msg=r_a.stderr)
            self.assertFalse(src_a.exists())
            self.assertEqual((dst_a / "a.txt").read_text(encoding="utf-8"), "alpha")

            # Case B: target exists & empty -> merges nested + dotfiles and removes legacy dir
            src_b = tmp_path / "src_b"
            dst_b = tmp_path / "dst_b"
            (src_b / "nested").mkdir(parents=True)
            dst_b.mkdir()
            (src_b / ".dotfile").write_text("dot", encoding="utf-8")
            (src_b / "nested" / "keep.txt").write_text("deep", encoding="utf-8")
            r_b = subprocess.run(
                [
                    "bash",
                    "-euo",
                    "pipefail",
                    "-c",
                    f'source "{install_sh}" && migrate_legacy_dir "{src_b}" "{dst_b}"',
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(r_b.returncode, 0, msg=r_b.stderr)
            self.assertFalse(src_b.exists())
            self.assertEqual((dst_b / ".dotfile").read_text(encoding="utf-8"), "dot")
            self.assertEqual(
                (dst_b / "nested" / "keep.txt").read_text(encoding="utf-8"), "deep"
            )

            # Case C: target populated with conflict + non-conflict -> merges non-conflicts & warns
            src_c = tmp_path / "src_c"
            dst_c = tmp_path / "dst_c"
            (src_c / "nested").mkdir(parents=True)
            (dst_c / "nested").mkdir(parents=True)
            (src_c / "settings.json").write_text('{"v":"old"}', encoding="utf-8")
            (dst_c / "settings.json").write_text('{"v":"new"}', encoding="utf-8")
            (src_c / "extra.txt").write_text("extra", encoding="utf-8")
            (src_c / ".hidden").write_text("hidden", encoding="utf-8")
            (src_c / "nested" / "only_old.txt").write_text("from-old", encoding="utf-8")
            r_c = subprocess.run(
                [
                    "bash",
                    "-euo",
                    "pipefail",
                    "-c",
                    f'source "{install_sh}" && migrate_legacy_dir "{src_c}" "{dst_c}"',
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(r_c.returncode, 0, msg=r_c.stderr)
            self.assertEqual((dst_c / "extra.txt").read_text(encoding="utf-8"), "extra")
            self.assertEqual((dst_c / ".hidden").read_text(encoding="utf-8"), "hidden")
            self.assertEqual(
                (dst_c / "nested" / "only_old.txt").read_text(encoding="utf-8"),
                "from-old",
            )
            self.assertEqual(
                (dst_c / "settings.json").read_text(encoding="utf-8"), '{"v":"new"}'
            )
            self.assertEqual(
                (src_c / "settings.json").read_text(encoding="utf-8"), '{"v":"old"}'
            )
            self.assertIn("giữ nguyên", r_c.stderr)
            self.assertIn("trùng tên", r_c.stderr)

    def test_install_sh_preserves_legacy_launchers_on_mid_install_failure(self) -> None:
        install_sh = Path(__file__).resolve().parent.parent / "install.sh"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / "home"
            fake_bin = tmp_path / "fake-bin"
            fake_bin.mkdir()

            legacy_bin = fake_home / ".local" / "bin" / "uzalo"
            legacy_desktop = fake_home / ".local" / "share" / "applications" / "uzalo.desktop"
            legacy_icon = (
                fake_home
                / ".local"
                / "share"
                / "icons"
                / "hicolor"
                / "scalable"
                / "apps"
                / "uzalo.svg"
            )
            autostart = fake_home / ".config" / "autostart" / "zalo.desktop"
            for p in (legacy_bin, legacy_desktop, legacy_icon, autostart):
                p.parent.mkdir(parents=True, exist_ok=True)
            legacy_bin.write_text("#!/bin/sh\necho old\n", encoding="utf-8")
            legacy_bin.chmod(0o755)
            legacy_desktop.write_text("[Desktop Entry]\nName=OldUZalo\n", encoding="utf-8")
            legacy_icon.write_text("<svg/>", encoding="utf-8")
            orig_autostart = (
                f"[Desktop Entry]\nExec={fake_home}/.local/share/uzalo/desktop/appdir/zalo --hidden\n"
            )
            autostart.write_text(orig_autostart, encoding="utf-8")

            # Deterministic Linux x86_64 uname stub and failing curl stub
            uname_stub = fake_bin / "uname"
            uname_stub.write_text(
                "#!/usr/bin/env bash\n"
                'if [[ "${1:-}" == "-m" ]]; then echo x86_64; else echo Linux; fi\n',
                encoding="utf-8",
            )
            uname_stub.chmod(0o755)

            curl_stub = fake_bin / "curl"
            curl_stub.write_text(
                "#!/usr/bin/env bash\n"
                'out=""\n'
                'while [[ $# -gt 0 ]]; do\n'
                '  if [[ "$1" == "-o" ]]; then out="$2"; shift 2; else shift; fi\n'
                "done\n"
                '[[ -n "$out" ]] && printf partial > "$out"\n'
                "exit 22\n",
                encoding="utf-8",
            )
            curl_stub.chmod(0o755)

            res = subprocess.run(
                ["bash", str(install_sh)],
                capture_output=True,
                text=True,
                env={
                    "HOME": str(fake_home),
                    "PATH": f"{fake_bin}:{os.environ.get('PATH', '/usr/bin:/bin')}",
                },
                check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertTrue(legacy_bin.is_file())
            self.assertTrue(legacy_desktop.is_file())
            self.assertTrue(legacy_icon.is_file())
            self.assertEqual(autostart.read_text(encoding="utf-8"), orig_autostart)
            self.assertFalse(
                (fake_home / ".local" / "share" / "ualo" / "desktop" / "Zalo.AppImage.part").exists()
            )
            desktop_tmps = list(
                (fake_home / ".local" / "share" / "applications").glob(".ualo.desktop.*")
            )
            self.assertEqual(desktop_tmps, [])

    def test_display_server_detection_and_chrome_platform_flags(self) -> None:
        cases = [
            (
                {"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"},
                "wayland",
                ["--ozone-platform=wayland", "--enable-wayland-ime"],
            ),
            (
                {"XDG_SESSION_TYPE": "wayland", "DISPLAY": ":0"},
                "x11",
                ["--ozone-platform=x11"],
            ),
            (
                {"XDG_SESSION_TYPE": "wayland"},
                "wayland",
                ["--ozone-platform=wayland", "--enable-wayland-ime"],
            ),
            (
                {"XDG_SESSION_TYPE": "x11", "WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"},
                "x11",
                ["--ozone-platform=x11"],
            ),
            (
                {"WAYLAND_DISPLAY": "wayland-1"},
                "wayland",
                ["--ozone-platform=wayland", "--enable-wayland-ime"],
            ),
            (
                {"DISPLAY": ":1"},
                "x11",
                ["--ozone-platform=x11"],
            ),
            (
                {},
                "unknown",
                ["--ozone-platform-hint=auto"],
            ),
        ]
        for env, expected_server, expected_flags in cases:
            with self.subTest(env=env):
                self.assertEqual(_detect_display_server(env), expected_server)
                self.assertEqual(_build_chrome_platform_flags(env), expected_flags)

        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            with (
                mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/google-chrome"),
                mock.patch(
                    "uzalo.app.ensure_app_dirs",
                    return_value=(Path(tmp) / "cfg", data_dir, Path(tmp) / "cache"),
                ),
                mock.patch("uzalo.app._spawn_detached") as spawn_mock,
                mock.patch("uzalo.app.record_feature_event"),
            ):
                with mock.patch.dict(
                    os.environ,
                    {"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0"},
                    clear=True,
                ):
                    self.assertEqual(_launch_chrome_mode(detach=True), 0)
                wl_cmd = spawn_mock.call_args.args[0]
                self.assertIn("--ozone-platform=wayland", wl_cmd)
                self.assertIn("--enable-wayland-ime", wl_cmd)
                self.assertNotIn("--ozone-platform=x11", wl_cmd)

                with mock.patch.dict(
                    os.environ,
                    {"XDG_SESSION_TYPE": "x11", "DISPLAY": ":0"},
                    clear=True,
                ):
                    self.assertEqual(_launch_chrome_mode(detach=True), 0)
                x11_cmd = spawn_mock.call_args.args[0]
                self.assertIn("--ozone-platform=x11", x11_cmd)
                self.assertNotIn("--ozone-platform=wayland", x11_cmd)
                self.assertNotIn("--enable-wayland-ime", x11_cmd)

    def test_web_crash_backoff_caps_exponential_retries_and_resets(self) -> None:
        backoff = _WebCrashBackoff(
            max_retries=3, base_delay_sec=2, max_delay_sec=16, stable_reset_sec=60.0
        )
        d1 = backoff.record_crash(now=10.0)
        d2 = backoff.record_crash(now=12.0)
        d3 = backoff.record_crash(now=14.0)
        d4 = backoff.record_crash(now=16.0)
        self.assertEqual((d1.should_retry, d1.delay_seconds, d1.attempt), (True, 2, 1))
        self.assertEqual((d2.should_retry, d2.delay_seconds, d2.attempt), (True, 4, 2))
        self.assertEqual((d3.should_retry, d3.delay_seconds, d3.attempt), (True, 8, 3))
        self.assertEqual((d4.should_retry, d4.delay_seconds, d4.attempt), (False, 0, 4))

        # Auto-reset after stable window
        d5 = backoff.record_crash(now=80.0)
        self.assertEqual((d5.should_retry, d5.delay_seconds, d5.attempt), (True, 2, 1))

        # Manual reset clears count immediately
        backoff.record_crash(now=81.0)
        backoff.reset()
        d_reset = backoff.record_crash(now=82.0)
        self.assertEqual(
            (d_reset.should_retry, d_reset.delay_seconds, d_reset.attempt), (True, 2, 1)
        )

        # Ceiling respected
        capped = _WebCrashBackoff(max_retries=5, base_delay_sec=4, max_delay_sec=10)
        delays = [capped.record_crash(now=float(i)).delay_seconds for i in range(6)]
        self.assertEqual(delays, [4, 8, 10, 10, 10, 0])

    def test_launch_exec_errors_immediate_crash_detection_and_recovery_hints(self) -> None:
        # 1. _spawn_detached without systemd-run: missing bin, fast crash, clean exit 0, running child
        with mock.patch("uzalo.app.shutil.which", return_value=None):
            with self.assertRaises(LaunchError):
                _spawn_detached(
                    ["/nonexistent/ualo-missing-binary"], verify_startup_sec=0.2
                )
            with self.assertRaises(LaunchError):
                _spawn_detached(
                    [sys.executable, "-c", "import sys; sys.exit(2)"],
                    verify_startup_sec=0.5,
                )
            # Clean exit 0 (single-instance handoff) must NOT be treated as a crash
            _spawn_detached(
                [sys.executable, "-c", "import sys; sys.exit(0)"],
                verify_startup_sec=0.5,
            )
            # Running child passes startup check (wait in finally to avoid ResourceWarning)
            spawned_children: list[subprocess.Popen[bytes]] = []
            real_popen = subprocess.Popen

            def _tracking_popen(*args: object, **kwargs: object) -> subprocess.Popen[bytes]:
                proc = real_popen(*args, **kwargs)  # type: ignore[arg-type]
                spawned_children.append(proc)
                return proc

            try:
                with mock.patch("uzalo.app.subprocess.Popen", side_effect=_tracking_popen):
                    _spawn_detached(
                        [sys.executable, "-c", "import time; time.sleep(0.3)"],
                        verify_startup_sec=0.1,
                    )
            finally:
                for child in spawned_children:
                    child.wait(timeout=2)

        # 2. _spawn_detached with systemd-run + systemctl detects failed transient unit
        def _which_systemd(name: str) -> str | None:
            if name == "systemd-run":
                return "/usr/bin/systemd-run"
            if name == "systemctl":
                return "/usr/bin/systemctl"
            return None

        calls: list[list[str]] = []

        def _fake_systemd_fail(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append(list(cmd))
            if cmd[0] == "/usr/bin/systemd-run":
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
            if cmd[0] == "/usr/bin/systemctl" and "show" in cmd:
                return subprocess.CompletedProcess(
                    cmd,
                    0,
                    stdout="ActiveState=failed\nSubState=failed\nResult=exit-code\nExecMainStatus=127\n",
                    stderr="",
                )
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with (
            mock.patch("uzalo.app.shutil.which", side_effect=_which_systemd),
            mock.patch("uzalo.app.subprocess.run", side_effect=_fake_systemd_fail),
            mock.patch("uzalo.app.subprocess.Popen") as popen_mock,
        ):
            with self.assertRaises(LaunchError):
                _spawn_detached(["/tmp/broken-app"], verify_startup_sec=0.2)
            popen_mock.assert_not_called()
            self.assertTrue(
                any(c[0] == "/usr/bin/systemctl" and "reset-failed" in c for c in calls)
            )

        # When systemd-run exists without systemctl, verify_startup_sec > 0 falls through to Popen
        with (
            mock.patch(
                "uzalo.app.shutil.which",
                side_effect=lambda name: "/usr/bin/systemd-run" if name == "systemd-run" else None,
            ),
            mock.patch("uzalo.app.subprocess.run") as run_mock,
        ):
            with self.assertRaises(LaunchError):
                _spawn_detached(
                    [sys.executable, "-c", "import sys; sys.exit(3)"],
                    verify_startup_sec=0.5,
                )
            run_mock.assert_not_called()

        # 3. _launch_desktop_mode / _launch_chrome_mode catch exec OSError cleanly
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            with (
                mock.patch(
                    "uzalo.app._resolve_desktop_launch",
                    return_value=(Path("/tmp/bad-apprun"), {}),
                ),
                mock.patch("uzalo.app.os.execvpe", side_effect=OSError("Exec format error")),
                mock.patch("uzalo.app.record_feature_event") as rec_desk,
            ):
                self.assertEqual(_launch_desktop_mode(detach=False), 1)
                self.assertIn(
                    mock.call("desktop_launch", kind="errors"), rec_desk.call_args_list
                )

            with (
                mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/bad-chrome"),
                mock.patch(
                    "uzalo.app.ensure_app_dirs",
                    return_value=(Path(tmp) / "cfg", data_dir, Path(tmp) / "cache"),
                ),
                mock.patch("uzalo.app.os.execvp", side_effect=OSError("Permission denied")),
                mock.patch("uzalo.app.record_feature_event") as rec_chrome,
            ):
                self.assertEqual(_launch_chrome_mode(detach=False), 1)
                self.assertIn(
                    mock.call("chrome_backup_mode", kind="errors"),
                    rec_chrome.call_args_list,
                )

            with (
                mock.patch(
                    "uzalo.app._resolve_desktop_launch",
                    return_value=(Path("/tmp/bad-apprun"), {}),
                ),
                mock.patch("uzalo.app._spawn_detached", side_effect=LaunchError("boom")),
                mock.patch("uzalo.app.record_feature_event") as rec_det,
            ):
                rc, err_msg = _launch_desktop_checked(detach=True)
                self.assertEqual(rc, 1)
                self.assertIn("ualo --self-test", err_msg)
                self.assertNotIn("trong thư mục mã nguồn", err_msg)
                rec_det.assert_called_once_with("desktop_launch", kind="errors")

            with (
                mock.patch("uzalo.app.shutil.which", return_value="/usr/bin/bad-chrome"),
                mock.patch(
                    "uzalo.app.ensure_app_dirs",
                    return_value=(Path(tmp) / "cfg", data_dir, Path(tmp) / "cache"),
                ),
                mock.patch("uzalo.app._spawn_detached", side_effect=LaunchError("crash")),
                mock.patch("uzalo.app.record_feature_event") as rec_cdet,
            ):
                crc, cerr_msg = _launch_chrome_checked(detach=True)
                self.assertEqual(crc, 1)
                self.assertIn("ualo --web", cerr_msg)
                rec_cdet.assert_called_once_with("chrome_backup_mode", kind="errors")

        # 4. Call-mode notification only fires on rc == 0
        events: list[tuple[str, str]] = []
        _handle_desktop_call_launch_result(
            0,
            "",
            on_success=lambda: events.append(("ok", "")),
            on_error=lambda m: events.append(("err", m)),
        )
        _handle_desktop_call_launch_result(
            1,
            "crashed",
            on_success=lambda: events.append(("ok", "")),
            on_error=lambda m: events.append(("err", m)),
        )
        self.assertEqual(events, [("ok", ""), ("err", "crashed")])

        # 5. Recovery helpers produce concrete runnable commands and never vague relative hint
        with tempfile.TemporaryDirectory() as tmp:
            fake_repo = Path(tmp) / "my ualo"
            fake_app = fake_repo / "uzalo" / "app.py"
            fake_script = fake_repo / "install.sh"
            fake_app.parent.mkdir(parents=True)
            fake_app.write_text("", encoding="utf-8")
            fake_script.write_text("#!/bin/sh\n", encoding="utf-8")

            resolved_script = _resolve_install_script_path(fake_app)
            self.assertEqual(resolved_script, fake_script.resolve())
            cmd_present = _build_recovery_command(resolved_script)
            self.assertTrue(cmd_present.startswith("bash "))
            self.assertIn("install.sh", cmd_present)
            msg_present = _format_recovery_message("Thiếu file.", resolved_script)
            self.assertIn(cmd_present, msg_present)
            self.assertIn("ualo --self-test", msg_present)
            self.assertNotIn("trong thư mục mã nguồn", msg_present)

            missing_script = Path(tmp) / "absent" / "install.sh"
            cmd_missing = _build_recovery_command(missing_script)
            self.assertIn("git clone https://github.com/1dragon-xyz/ualo.git", cmd_missing)
            msg_missing = _format_recovery_message("Thiếu file.", missing_script)
            self.assertIn("ualo --self-test", msg_missing)
            self.assertNotIn("trong thư mục mã nguồn", msg_missing)


if __name__ == "__main__":
    unittest.main()
