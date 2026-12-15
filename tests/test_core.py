"""Unit tests for UZalo pure helpers, security checks, settings, and icon generation."""

from __future__ import annotations

import hashlib
import json
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from uzalo import __version__
from uzalo.app import _resolve_desktop_launch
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
from uzalo.desktop_patches import (
    patch_asar_files,
    patch_build_main_js,
    patch_launcher_badge_js,
    patch_main_dist_js,
    patch_tray_badge_js,
    patch_zcall_call_js,
    patch_zcall_incoming_js,
    patch_zcall_window_js,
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
            self.assertEqual(env["ZALO_DESKTOP_FILE"], "uzalo.desktop")
            self.assertEqual(env["CHROME_DESKTOP"], "uzalo.desktop")

    def test_patch_build_main_js_preserves_app_name_and_is_idempotent(self) -> None:
        sample = (
            'app.setName("Zalo");\n'
            'if (!process.env.CHROME_DESKTOP) {\n'
            '\t\tprocess.env.CHROME_DESKTOP = isFlatpak ? `${process.env.FLATPAK_ID || "net.vietnamlinuxfamily.zalo_for_linux"}.desktop` : "zalo.desktop";\n'
            '}\n'
            'app.once("ready", () => {\n'
            '\t\t\ttray = new Tray(iconPath);\n'
            '\t\t\ttray.setToolTip("Zalo");\n'
            '});\n'
        )
        patched, changed = patch_build_main_js(sample)
        self.assertTrue(changed)
        self.assertIn('app.setName("Zalo");', patched)
        self.assertIn('(process.env.ZALO_DESKTOP_FILE || "uzalo.desktop")', patched)
        self.assertIn('tray.setToolTip("UZalo");', patched)

        patched_again, changed_again = patch_build_main_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        with self.assertRaises(ValueError):
            patch_build_main_js('app.setName("Zalo");')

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
            'function getDesktopFiles() { return [process.env.ZALO_DESKTOP_FILE || "uzalo.desktop"]; }\n'
            'module.exports = { register };\n'
        )
        patched, changed = patch_launcher_badge_js(sample)
        self.assertTrue(changed)
        self.assertIn(
            'app.setDesktopName(process.env.ZALO_DESKTOP_FILE || "uzalo.desktop");',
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
                + ", { module: mod, exports: mod.exports, require: req, process: { ...process, platform: 'linux', env: { ...process.env, ZALO_DESKTOP_FILE: 'uzalo.desktop' } } });\n"
                "mod.exports.register({ app, ipcMain });\n"
                "assert.strictEqual(desktopName, 'uzalo.desktop');\n"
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
            'function setCount(rawCount) {\n'
            '\t_tray.setImage(count > 0 ? _nativeImage.createFromBuffer(renderTrayBadge(_baseBuffer, count)) : _iconPath);\n'
            '}\n'
        )
        patched, changed = patch_tray_badge_js(sample)
        self.assertTrue(changed)
        self.assertIn('_tray.setToolTip(count > 0 ? `UZalo (${count} chưa đọc)` : "UZalo");', patched)
        patched_again, changed_again = patch_tray_badge_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

    def test_patch_zcall_incoming_and_window_js(self) -> None:
        incoming_sample = (
            '"use strict";\n'
            'const path = require("path");\n'
            'const translate = (k) => k;\n'
            'let win = null, ready = false, pending = null, onUserClose = null, locale = "vi";\n'
            'function show(state, assetsDir) {\n'
            '\tconst { BrowserWindow } = require("electron");\n'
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
        self.assertIn("notice.show();", patched_inc)
        self.assertIn("notice.focus();", patched_inc)
        self.assertIn('urgency: "critical"', patched_inc)
        self.assertIn("function notifyMissed(state, assetsDir)", patched_inc)
        self.assertIn('"UZalo: " + translate("incoming")', patched_inc)
        self.assertFalse(patch_zcall_incoming_js(patched_inc)[1])

        window_sample = (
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
        self.assertIn("incomingDismissedByUser = true;", patched_win)
        self.assertIn('w.setTitle("UZalo Call - " + (m.name || "UZalo"));', patched_win)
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
                "  win: { isDestroyed: () => false, setTitle: () => {} },\n"
                "  ensureWindow: () => ctx.win, pushState: () => {}, enterVideoMode: () => {}, send: () => {},\n"
                "  isIncomingPage: () => true,\n"
                "  ipcMain: { on: (c, fn) => { ipcListeners[c] = fn; } },\n"
                "  require: (m) => m === './incoming' ? {\n"
                "    setOnUserClose: (fn) => { closeCb = fn; },\n"
                "    isOpen: () => isOpen,\n"
                "    show: () => { isOpen = true; },\n"
                "    close: () => { isOpen = false; },\n"
                "    notifyMissed: (st) => { missed.push(st); },\n"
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
            'const ki={createNotification:async(e,t,n={})=>{const{body:r,icon:i,tag:a,silent:s}=n;u=new o.Notification({title:t,body:r,icon:l,silent:s});return u.on("click",()=>{Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}),u.show(),c}};\n'
            "function en(e,t=!1){if(e){e.show();}}\n"
        )
        patched, changed = patch_main_dist_js(sample)
        self.assertTrue(changed)
        self.assertIn('if("darwin"!==process.platform){this.isAppSigned=!1;return!1;}', patched)
        self.assertIn("process.env.TMPDIR", patched)
        self.assertIn("app.setDesktopName(process.env.ZALO_DESKTOP_FILE || 'uzalo.desktop');", patched)
        self.assertIn("global.__uzaloPlayNotifySound", patched)
        self.assertIn("global.__uzaloFocusMainWindow", patched)
        self.assertIn('"linux"===process.platform', patched)

        patched_again, changed_again = patch_main_dist_js(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

        with self.assertRaises(ValueError):
            patch_main_dist_js("function broken() {}")


if __name__ == "__main__":
    unittest.main()
