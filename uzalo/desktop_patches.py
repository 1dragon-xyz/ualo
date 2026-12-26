"""Idempotent runtime patches for the extracted Ualo Desktop bundle."""

from __future__ import annotations

import hashlib
import json
import os
import struct
import tempfile
from collections.abc import Callable, Iterable
from pathlib import Path

from uzalo.config import DESKTOP_APPDIR_PATH

_RUNTIME_ATTENTION_SRC = (
    Path(__file__).resolve().parent / "runtime" / "uzalo_attention.js"
)

_NETWORK_NOTICE_OLD = """function showNetworkNotice(state) {
\tconst el = $("networkNotice");
\tclearTimeout(networkNoticeTimer);
\tnetworkNoticeTimer = null;
\tif (state === "stable") {
\t\tel.classList.add("hide");
\t\treturn;
\t}
\tif (state === "unstable") {
\t\tel.textContent = tr("unstableConnection");
\t\tel.classList.remove("hide");
\t\treturn;
\t}
\tif (state === "switching") {"""

_NETWORK_NOTICE_NEW = """function showNetworkNotice(netState) {
\tconst el = $("networkNotice");
\tclearTimeout(networkNoticeTimer);
\tnetworkNoticeTimer = null;
\tif (netState === "stable" || state.phase !== "connected") {
\t\tel.classList.add("hide");
\t\treturn;
\t}
\tif (netState === "unstable") {
\t\tel.textContent = tr("unstableConnection");
\t\tel.classList.remove("hide");
\t\treturn;
\t}
\tif (netState === "switching") {"""

_ENDED_RESET_OLD = """\tif (state.phase === "ended") {
\t\tpushToTalkHeld = false;"""

_ENDED_RESET_NEW = """\tif (state.phase === "ended") {
\t\tshowNetworkNotice("stable");
\t\tpushToTalkHeld = false;"""

_BUILD_MAIN_PAIRS: tuple[tuple[str, str], ...] = (
    (
        'const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, screen, dialog, shell } = require("electron");',
        'const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, screen, dialog, shell, powerMonitor } = require("electron");',
    ),
    (
        'const path = require("path");\nconst fs = require("fs");',
        'const path = require("path");\n'
        'const fs = require("fs");',
    ),
    (
        'const appDir = fs.existsSync(path.join(__dirname, "..", "app")) ? path.join(__dirname, "..", "app") : path.join(path.dirname(process.execPath), "app");',
        'const appDir = fs.existsSync(path.join(__dirname, "..", "app")) ? path.join(__dirname, "..", "app") : path.join(path.dirname(process.execPath), "app");\n'
        "let uzaloAttention = null;\n"
        "try {\n"
        '\tuzaloAttention = require(path.join(appDir, "uzalo-attention.js"));\n'
        "\tif (typeof global !== \"undefined\") global.__uzaloAttention = uzaloAttention;\n"
        "} catch (e) {\n"
        '\tconsole.error("[uzalo-attention] load failed:", e);\n'
        "}",
    ),
    (
        'app.setName("Zalo");',
        'app.setName("Zalo");\nif (typeof app.setMaxListeners === "function") app.setMaxListeners(30);',
    ),
    (
        '\t\tprocess.env.CHROME_DESKTOP = isFlatpak ? `${process.env.FLATPAK_ID || "net.vietnamlinuxfamily.zalo_for_linux"}.desktop` : "zalo.desktop";',
        '\t\tprocess.env.CHROME_DESKTOP = isFlatpak ? `${process.env.FLATPAK_ID || "net.vietnamlinuxfamily.zalo_for_linux"}.desktop` : (process.env.ZALO_DESKTOP_FILE || "ualo.desktop");',
    ),
    (
        "\t\tlocale: trayLocale,",
        "\t\tlocale: trayLocale,\n"
        "\t\tattentionItems: uzaloAttention ? uzaloAttention.getTrayMenuItems({ locale: trayLocale, onChanged: updateTrayVisibilityMenu }) : [],",
    ),
    (
        '\tstartHidden.release();\n});\napp.on("browser-window-created"',
        "\tstartHidden.release();\n\tshowMainWindow();\n});\napp.on(\"browser-window-created\"",
    ),
    (
        "\tif (fs.existsSync(iconPath)) {\n"
        "\t\ttry {\n"
        "\t\t\ttray = new Tray(iconPath);\n"
        '\t\t\ttray.setToolTip("Zalo");\n'
        '\t\t\ttray.on("click", showMainWindow);\n'
        '\t\t\ttray.on("double-click", showMainWindow);\n'
        "\t\t\tupdateTrayVisibilityMenu();\n"
        "\t\t} catch (e) {\n"
        '\t\t\tconsole.error("Tray init failed:", e);\n'
        "\t\t}\n"
        "\t}",
        "\tfunction createOrRebuildTray(reason) {\n"
        "\t\tif (isAppQuitting || !fs.existsSync(iconPath)) return false;\n"
        "\t\tif (tray) {\n"
        "\t\t\ttry {\n"
        "\t\t\t\tif (!tray.isDestroyed()) tray.destroy();\n"
        "\t\t\t} catch (_) {}\n"
        "\t\t\ttray = null;\n"
        "\t\t}\n"
        "\t\ttry {\n"
        "\t\t\ttray = new Tray(iconPath);\n"
        '\t\t\ttray.setToolTip("Ualo");\n'
        '\t\t\ttray.on("click", showMainWindow);\n'
        '\t\t\ttray.on("double-click", showMainWindow);\n'
        '\t\t\tif (typeof global.__uzaloRebindTrayBadge === "function") {\n'
        "\t\t\t\tglobal.__uzaloRebindTrayBadge(tray);\n"
        "\t\t\t}\n"
        "\t\t\tupdateTrayVisibilityMenu();\n"
        '\t\t\tif (reason && reason !== "init") {\n'
        "\t\t\t\tconsole.log(`[uzalo-tray] recreated tray (${reason})`);\n"
        "\t\t\t}\n"
        "\t\t\treturn true;\n"
        "\t\t} catch (e) {\n"
        '\t\t\tconsole.error("Tray init failed:", e);\n'
        "\t\t\ttray = null;\n"
        "\t\t\treturn false;\n"
        "\t\t}\n"
        "\t}\n"
        '\tcreateOrRebuildTray("init");',
    ),
    (
        "\tupdateTrayVisibilityMenu();\n\tzcall.start(",
        "\tif (uzaloAttention && typeof uzaloAttention.register === \"function\") {\n"
        "\t\tuzaloAttention.register({\n"
        "\t\t\tapp,\n"
        "\t\t\tipcMain,\n"
        "\t\t\tBrowserWindow,\n"
        "\t\t\tpowerMonitor,\n"
        '\t\t\tNotification: require("electron").Notification,\n'
        "\t\t\tnativeImage,\n"
        "\t\t\tonTrayMenuChanged: updateTrayVisibilityMenu,\n"
        "\t\t\trebuildTray: createOrRebuildTray,\n"
        "\t\t\tshowMainWindow,\n"
        "\t\t\tgetMainWindow: () => mainWindow\n"
        "\t\t});\n"
        "\t}\n"
        "\tupdateTrayVisibilityMenu();\n"
        "\tzcall.start(",
    ),
)

_TRAY_MENU_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "function buildTrayMenuTemplate({ locale, visible, devModeItems = [], onToggleVisibility, onQuit } = {}) {",
        "function buildTrayMenuTemplate({ locale, visible, devModeItems = [], attentionItems = [], onToggleVisibility, onQuit } = {}) {",
    ),
    (
        "\t\t...devModeItems,\n\t\t{",
        "\t\t...(attentionItems.length ? [{ type: \"separator\" }, ...attentionItems, { type: \"separator\" }] : []),\n"
        "\t\t...devModeItems,\n\t\t{",
    ),
)

_TRAY_MENU_LOCALE_PAIRS: tuple[tuple[str, str], ...] = (
    ('"Mở Zalo"', '"Mở Ualo"'),
    ('"Open Zalo"', '"Open Ualo"'),
    ('"Ẩn Zalo"', '"Ẩn Ualo"'),
    ('"Hide Zalo"', '"Hide Ualo"'),
)

_LAUNCHER_BADGE_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "let _desktopFiles = null;",
        "let _desktopFiles = null;\nlet _inBadgeHook = false;\nlet _badgeTelemetrySent = false;",
    ),
    (
        '\t\tif (app.setDesktopName) {\n\t\t\tapp.setDesktopName("zalo");\n\t\t}',
        '\t\tif (app.setDesktopName) {\n\t\t\tapp.setDesktopName(process.env.ZALO_DESKTOP_FILE || "ualo.desktop");\n\t\t}',
    ),
    (
        '\tipcMain.on("zalo-notification-badge-count", (_event, rawCount) => {\n\t\tsetCount(rawCount);\n\t});',
        '\tconst prevSetBadgeCount = typeof app.setBadgeCount === "function" ? app.setBadgeCount.bind(app) : null;\n'
        "\tapp.setBadgeCount = (rawCount) => {\n"
        "\t\tconst res = prevSetBadgeCount ? prevSetBadgeCount(rawCount) : false;\n"
        "\t\tif (!_inBadgeHook) {\n"
        "\t\t\tconst normalized = normalizeCount(rawCount);\n"
        "\t\t\tif (normalized !== _lastCount) {\n"
        "\t\t\t\t_lastCount = normalized;\n"
        "\t\t\t\tif (normalized > 0 && !_badgeTelemetrySent && typeof global !== \"undefined\" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === \"function\") {\n"
        "\t\t\t\t\t_badgeTelemetrySent = true;\n"
        '\t\t\t\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
        "\t\t\t\t}\n"
        "\t\t\t\tpublishUnityBadge(normalized);\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\treturn res;\n"
        "\t};\n"
        '\tipcMain.on("zalo-notification-badge-count", (_event, rawCount) => {\n'
        "\t\tsetCount(rawCount);\n"
        "\t});",
    ),
    (
        "\ttry {\n\t\tif (_app && _app.setBadgeCount) {\n\t\t\t_app.setBadgeCount(count);\n\t\t}\n\t} catch (_) {}\n\tpublishUnityBadge(count);",
        "\ttry {\n"
        "\t\tif (_app && _app.setBadgeCount) {\n"
        "\t\t\t_inBadgeHook = true;\n"
        "\t\t\ttry {\n"
        "\t\t\t\t_app.setBadgeCount(count);\n"
        "\t\t\t} finally {\n"
        "\t\t\t\t_inBadgeHook = false;\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t} catch (_) {}\n"
        '\tif (count > 0 && !_badgeTelemetrySent && typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
        "\t\t_badgeTelemetrySent = true;\n"
        '\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
        "\t}\n"
        "\tpublishUnityBadge(count);",
    ),
)

_TRAY_BADGE_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "\t_tray.setImage(count > 0 ? _nativeImage.createFromBuffer(renderTrayBadge(_baseBuffer, count)) : _iconPath);",
        "\t_tray.setImage(count > 0 ? _nativeImage.createFromBuffer(renderTrayBadge(_baseBuffer, count)) : _iconPath);\n"
        '\tif (typeof _tray.setToolTip === "function") {\n'
        '\t\t_tray.setToolTip(count > 0 ? `Ualo (${count} chưa đọc)` : "Ualo");\n'
        "\t}",
    ),
    (
        "module.exports = { register };",
        "function rebindTray(nextTray) {\n"
        "\t_tray = nextTray || null;\n"
        "\tif (!_tray || _tray.isDestroyed()) return;\n"
        "\tif (_lastCount > 0 && _baseBuffer && _nativeImage) {\n"
        "\t\t_tray.setImage(_nativeImage.createFromBuffer(renderTrayBadge(_baseBuffer, _lastCount)));\n"
        "\t} else if (_iconPath) {\n"
        "\t\t_tray.setImage(_iconPath);\n"
        "\t}\n"
        '\tif (typeof _tray.setToolTip === "function") {\n'
        '\t\t_tray.setToolTip(_lastCount > 0 ? `Ualo (${_lastCount} chưa đọc)` : "Ualo");\n'
        "\t}\n"
        "}\n"
        "global.__uzaloRebindTrayBadge = rebindTray;\n"
        "module.exports = { register, rebindTray };",
    ),
)

_TRAY_HOST_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "let available = false;\nlet timer = null;",
        "const LIVE_REPROBE_TIMEOUT_MS = 500;\n"
        "const LIVE_REPROBE_COOLDOWN_MS = 500;\n"
        "let available = false;\n"
        "let timer = null;\n"
        "let lastLiveProbeAt = 0;",
    ),
    (
        "function isAvailable() {\n\treturn available;\n}",
        "function isAvailable() {\n"
        '\tif (!available && process.platform === "linux") {\n'
        "\t\tconst now = Date.now();\n"
        "\t\tif (now - lastLiveProbeAt >= LIVE_REPROBE_COOLDOWN_MS) {\n"
        "\t\t\ttry {\n"
        '\t\t\t\tavailable = parse(execFileSync("gdbus", DBUS_ARGS, { timeout: LIVE_REPROBE_TIMEOUT_MS }));\n'
        "\t\t\t} catch (_) {\n"
        "\t\t\t\tavailable = false;\n"
        "\t\t\t} finally {\n"
        "\t\t\t\tlastLiveProbeAt = Date.now();\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t}\n"
        "\treturn available;\n"
        "}",
    ),
)

_INCOMING_AUX_CONSTS = """const _AUX_TITLES = new Set([
\t"Shared Worker",
\t"SQLite",
\t"Zalo App Usage",
\t"Kiki Assistant - Authorization"
]);
const _PRIMARY_PAGE_RE = /\\/pc-dist\\/(?:index|login|compact-app)\\.html(?:[?#]|$)/;
const _AUX_PAGE_RE = /\\/pc-dist\\/(?:znotification|shared-worker|sqlite|popup-viewer|child)\\.html(?:[?#]|$)/;"""

_INCOMING_RESOLVE_FN = """function resolveMainWindow() {
\ttry {
\t\tif (global.__uzaloAttention && typeof global.__uzaloAttention.findMainWindow === "function") {
\t\t\tconst found = global.__uzaloAttention.findMainWindow();
\t\t\tif (found) return found;
\t\t}
\t\tconst { BrowserWindow } = require("electron");
\t\tif (!BrowserWindow || typeof BrowserWindow.getAllWindows !== "function") return null;
\t\tconst isValid = (w) => {
\t\t\tif (!w || (typeof w.isDestroyed === "function" && w.isDestroyed()) || w.zcallWindow || w.__uzaloSuppressedNotiWin) {
\t\t\t\treturn false;
\t\t\t}
\t\t\tconst title = typeof w.getTitle === "function" ? String(w.getTitle() || "").trim() : "";
\t\t\tif (_AUX_TITLES.has(title)) return false;
\t\t\tlet url = "";
\t\t\ttry {
\t\t\t\tif (w.webContents && typeof w.webContents.getURL === "function") {
\t\t\t\t\turl = String(w.webContents.getURL() || "");
\t\t\t\t}
\t\t\t} catch (_) {}
\t\t\treturn !(url && _AUX_PAGE_RE.test(url));
\t\t};
\t\tconst wins = BrowserWindow.getAllWindows();
\t\treturn wins.find((w) => {
\t\t\tif (!isValid(w)) return false;
\t\t\ttry {
\t\t\t\tconst u = w.webContents && typeof w.webContents.getURL === "function" ? String(w.webContents.getURL() || "") : "";
\t\t\t\treturn Boolean(u && _PRIMARY_PAGE_RE.test(u));
\t\t\t} catch (_) {
\t\t\t\treturn false;
\t\t\t}
\t\t}) || wins.find(isValid) || null;
\t} catch (_) {
\t\treturn null;
\t}
}"""

# shortcut: patches pinned 26.12.10-f8717dd zcall binary CALL_SETUP_TIMEOUT imm8 (15s->45s); upgrade trigger: update anchor or drop when upstream zalo-for-linux honors ZCALL_SETUP_TIMEOUT_MS / 45s
_ZCALL_SETUP_TIMEOUT_OLD = bytes.fromhex(
    "bf01000000e8ab1fd9ff4989c54983c50f0f80201b0000"
)
_ZCALL_SETUP_TIMEOUT_NEW = bytes.fromhex(
    "bf01000000e8ab1fd9ff4989c54983c52d0f80201b0000"
)

_NOTIFY_MISSED_TAIL = '\t\tnotif.on("close", () => missedNotifs.delete(notif));\n\t\tnotif.show();\n\t} catch (_) {}\n}'

_OUTGOING_FAILURE_FN = """const outgoingFailureNotifs = new Set();
function notifyOutgoingFailure(state, statusCode, assetsDir) {
\ttry {
\t\tconst { Notification } = require("electron");
\t\tif (!Notification || !Notification.isSupported()) return;
\t\tconst peer = state && state.name ? String(state.name) : translate("unknownCaller");
\t\tconst isEn = locale === "en";
\t\tlet title = (isEn ? "Call could not connect — " : "Không kết nối được cuộc gọi — ") + peer;
\t\tlet body = isEn
\t\t\t? "Call failed to connect. Please try again."
\t\t\t: "Cuộc gọi không thể thiết lập. Vui lòng thử lại.";
\t\tif (statusCode === "recipientUnreachable") {
\t\t\tbody = isEn
\t\t\t\t? "Recipient could not be reached before ringing (timed out, not canceled by you). Zalo may label this as \\"You canceled\\"."
\t\t\t\t: "Người nhận không liên lạc được trước khi đổ chuông (hết thời gian chờ, không phải do bạn hủy). Zalo có thể ghi là \\"Bạn đã hủy\\".";
\t\t} else if (statusCode === "recipientNoAnswer") {
\t\t\ttitle = (isEn ? "No answer — " : "Không có phản hồi — ") + peer;
\t\t\tbody = isEn
\t\t\t\t? "The recipient did not answer the call."
\t\t\t\t: "Người nhận không trả lời cuộc gọi.";
\t\t} else if (statusCode === "serverUnreachable") {
\t\t\tbody = isEn
\t\t\t\t? "Could not reach Zalo calling server. Please check your network and retry."
\t\t\t\t: "Không kết nối được máy chủ gọi Zalo. Vui lòng kiểm tra mạng và thử lại.";
\t\t} else if (statusCode === "poorConnection") {
\t\t\tbody = isEn
\t\t\t\t? "Call ended due to unstable connection."
\t\t\t\t: "Cuộc gọi bị ngắt do kết nối mạng không ổn định.";
\t\t}
\t\tconst notif = new Notification({
\t\t\ttitle,
\t\t\tbody,
\t\t\ticon: resolveBrandIcon(assetsDir),
\t\t\turgency: "normal",
\t\t\tsilent: true
\t\t});
\t\toutgoingFailureNotifs.add(notif);
\t\tnotif.on("click", () => {
\t\t\tfocusMainWindow();
\t\t\ttry {
\t\t\t\tnotif.close();
\t\t\t} catch (_) {}
\t\t});
\t\tnotif.on("close", () => outgoingFailureNotifs.delete(notif));
\t\tnotif.show();
\t} catch (_) {}
}"""

_INCOMING_HELPERS = (
    """const fs = require("fs");
const path = require("path");
const { execFile } = require("child_process");
const _NOTIFY_SOUND_FILES = [
\t"/usr/share/sounds/Yaru/stereo/message-new-instant.oga",
\t"/usr/share/sounds/freedesktop/stereo/message-new-instant.oga"
];
"""
    + _INCOMING_AUX_CONSTS
    + """
let incomingNotif = null;
let incomingNotifCaller = "";
let silentIncoming = null;
let silentAssetsDir = null;
let silentCallerSig = "";
let silentCallerKey = "";
let activeCallerSig = "";
let activeCallerKey = "";
let currentCallDecision = null;
const missedNotifs = new Set();
function getCallerSig(state) {
\tconst n = state && state.name ? String(state.name).trim() : "";
\tconst inv = state && state.inviter ? String(state.inviter).trim() : "";
\treturn `${n}|${inv}`;
}
function getDesktopEntry() {
\tconst raw = String(process.env.ZALO_DESKTOP_FILE || "ualo.desktop").trim();
\tif (!raw) return "ualo.desktop";
\treturn raw.endsWith(".desktop") ? raw : raw + ".desktop";
}
function resolveBrandIcon(assetsDir) {
\tif (!assetsDir) return undefined;
\tconst candidate = path.join(assetsDir, "..", "pc-dist", "favicon-512x512.png");
\treturn fs.existsSync(candidate) ? candidate : undefined;
}
function playNotifySound() {
\tif (process.platform !== "linux") return;
\tif (global.__uzaloAttention && typeof global.__uzaloAttention.playNotifySound === "function") {
\t\tglobal.__uzaloAttention.playNotifySound();
\t\treturn;
\t}
\texecFile("canberra-gtk-play", ["-i", "message-new-instant"], { timeout: 2e3 }, (err) => {
\t\tif (!err) return;
\t\tconst soundFile = _NOTIFY_SOUND_FILES.find((p) => fs.existsSync(p));
\t\tif (soundFile) execFile("pw-play", [soundFile], { timeout: 3e3 }, () => {});
\t});
}
function setLauncherUrgent(urgent) {
\tif (process.platform !== "linux") return;
\tconst payload = `{ 'urgent': <${urgent ? "true" : "false"}> }`;
\texecFile("gdbus", [
\t\t"emit",
\t\t"--session",
\t\t"--object-path",
\t\t"/com/canonical/Unity/LauncherEntry",
\t\t"--signal",
\t\t"com.canonical.Unity.LauncherEntry.Update",
\t\t`application://${getDesktopEntry()}`,
\t\tpayload
\t], { timeout: 1e3 }, () => {});
}
"""
    + _INCOMING_RESOLVE_FN
    + """
function focusMainWindow() {
\ttry {
\t\tconst target = resolveMainWindow();
\t\tif (!target) return;
\t\tif (target.isMinimized()) target.restore();
\t\tif (!target.isVisible()) target.show();
\t\ttarget.focus();
\t\tif (typeof target.moveTop === "function") target.moveTop();
\t\ttry {
\t\t\ttarget.webContents.send("show-from-tray");
\t\t} catch (_) {}
\t} catch (_) {}
}
function closeIncomingOsNotification() {
\tsetLauncherUrgent(false);
\tincomingNotifCaller = "";
\tif (!incomingNotif) return;
\tconst notif = incomingNotif;
\tincomingNotif = null;
\ttry {
\t\tnotif.close();
\t} catch (_) {}
}
function formatCallDesc(state) {
\tconst statusCode = state && (state.statusCode || (state.video ? "incomingVideo" : "incomingVoice"));
\tconst params = { ...(state && state.statusParams) };
\tif (!params.inviter) params.inviter = (state && state.inviter) || translate("unknownCaller");
\tlet desc = translate(statusCode);
\tfor (const [k, v] of Object.entries(params)) {
\t\tdesc = desc.replaceAll("{" + k + "}", String(v));
\t}
\treturn desc;
}
function showIncomingOsNotification(state, assetsDir, callDecision) {
\tcloseIncomingOsNotification();
\tconst isSilent = Boolean(callDecision && callDecision.action === "silent");
\tif (!isSilent && (!callDecision || callDecision.action === "active" || callDecision.priority === "vip" || callDecision.priority === "critical")) {
\t\tsetLauncherUrgent(true);
\t}
\ttry {
\t\tconst { Notification } = require("electron");
\t\tif (!Notification || !Notification.isSupported()) return;
\t\tconst caller = state && state.name ? String(state.name) : translate("unknownCaller");
\t\tconst desc = formatCallDesc(state);
\t\tconst actionHint = locale === "en" ? "Click to open call window" : "Nhấn để mở cửa sổ nghe máy";
\t\tlet prefix = "";
\t\tif (callDecision && callDecision.isRepeatBreakthrough) prefix = locale === "en" ? "[Repeat Urgent] " : "[Gọi lặp khẩn] ";
\t\telse if (callDecision && callDecision.priority === "vip") prefix = "[VIP] ";
\t\tconst titlePrefix = isSilent
\t\t\t? (locale === "en" ? "Incoming call (silent) — " : "Cuộc gọi đến (im lặng) — ")
\t\t\t: (locale === "en" ? "Incoming call — " : "Cuộc gọi đến — ");
\t\tconst notif = new Notification({
\t\t\ttitle: `${prefix}${titlePrefix}${caller}`,
\t\t\tbody: `${desc} · ${actionHint}`,
\t\t\ticon: resolveBrandIcon(assetsDir),
\t\t\t...(isSilent ? { urgency: "low" } : { urgency: "critical" }),
\t\t\ttimeoutType: "never",
\t\t\tsilent: true
\t\t});
\t\tincomingNotif = notif;
\t\tincomingNotifCaller = state && state.name ? String(state.name) : "";
\t\tnotif.on("click", () => {
\t\t\tif (win && !win.isDestroyed()) {
\t\t\t\tif (win.isMinimized()) win.restore();
\t\t\t\twin.show();
\t\t\t\twin.setAlwaysOnTop(true, "screen-saver");
\t\t\t\twin.moveTop();
\t\t\t\twin.focus();
\t\t\t} else if (silentIncoming) {
\t\t\t\tconst targetState = silentIncoming;
\t\t\t\tconst targetAssets = silentAssetsDir || assetsDir;
\t\t\t\tsilentIncoming = null;
\t\t\t\tsilentAssetsDir = null;
\t\t\t\tsilentCallerSig = "";
\t\t\t\tsilentCallerKey = "";
\t\t\t\tshow(targetState, targetAssets, { ...(currentCallDecision || {}), action: "active" });
\t\t\t} else {
\t\t\t\tfocusMainWindow();
\t\t\t}
\t\t});
\t\tnotif.on("close", () => {
\t\t\tif (incomingNotif === notif) {
\t\t\t\tincomingNotif = null;
\t\t\t\tincomingNotifCaller = "";
\t\t\t}
\t\t});
\t\tnotif.show();
\t} catch (_) {}
}
function notifyMissed(state, assetsDir) {
\tif (global.__uzaloAttention && typeof global.__uzaloAttention.handleMissedCallNotification === "function") {
\t\tconst res = global.__uzaloAttention.handleMissedCallNotification({
\t\t\tstate,
\t\t\tlocale,
\t\t\ticon: resolveBrandIcon(assetsDir)
\t\t});
\t\ttry {
\t\t\tconst mw = resolveMainWindow();
\t\t\tif (res && res.allowFlash && mw && !mw.isFocused()) mw.flashFrame(true);
\t\t} catch (_) {}
\t\treturn;
\t}
\tconst decision = global.__uzaloAttention && typeof global.__uzaloAttention.evaluateMissedCall === "function"
\t\t? global.__uzaloAttention.evaluateMissedCall(state)
\t\t: { allowVisual: true, allowSound: true, allowFlash: true };
\tif (decision.allowSound) playNotifySound();
\ttry {
\t\tconst { Notification } = require("electron");
\t\tconst mw = resolveMainWindow();
\t\tif (decision.allowFlash && mw && !mw.isFocused()) mw.flashFrame(true);
\t\tif (!decision.allowVisual || !Notification || !Notification.isSupported()) return;
\t\tconst caller = state && state.name ? String(state.name) : translate("unknownCaller");
\t\tconst isVideo = Boolean(state && state.video);
\t\tconst body = locale === "en"
\t\t\t? `You missed a ${isVideo ? "video " : ""}call on Ualo · Click to open`
\t\t\t: `Bạn có cuộc gọi ${isVideo ? "video " : ""}nhỡ trên Ualo · Nhấn để mở`;
\t\tconst notif = new Notification({
\t\t\ttitle: (locale === "en" ? "Missed call — " : "Cuộc gọi nhỡ — ") + caller,
\t\t\tbody,
\t\t\ticon: resolveBrandIcon(assetsDir),
\t\t\turgency: "normal",
\t\t\tsilent: true
\t\t});
\t\tmissedNotifs.add(notif);
\t\tnotif.on("click", () => {
\t\t\tfocusMainWindow();
\t\t\ttry {
\t\t\t\tnotif.close();
\t\t\t} catch (_) {}
\t\t});
\t\tnotif.on("close", () => missedNotifs.delete(notif));
\t\tnotif.show();
\t} catch (_) {}
}
"""
    + _OUTGOING_FAILURE_FN
)

_ZCALL_INCOMING_PAIRS: tuple[tuple[str, str], ...] = (
    (
        'const path = require("path");',
        _INCOMING_HELPERS,
    ),
    (
        "function show(state, assetsDir) {",
        "function show(state, assetsDir, forcedDecision) {",
    ),
    (
        "\tif (win && !win.isDestroyed()) {\n"
        "\t\twin.setBounds(place(state));\n"
        '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
        "\t\treturn;\n"
        "\t}\n"
        "\tready = false;",
        "\tif (!forcedDecision && silentIncoming) {\n"
        "\t\tconst prevSig = silentCallerSig;\n"
        "\t\tconst prevKey = silentCallerKey;\n"
        "\t\tconst nextSig = getCallerSig(state);\n"
        "\t\tsilentIncoming = state;\n"
        "\t\tsilentAssetsDir = assetsDir || silentAssetsDir;\n"
        "\t\tif (nextSig === prevSig) return;\n"
        "\t\tsilentCallerSig = nextSig;\n"
        "\t\tconst reDecision = global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === \"function\"\n"
        "\t\t\t? global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey })\n"
        '\t\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false };\n'
        "\t\tcurrentCallDecision = reDecision;\n"
        "\t\tsilentCallerKey = (reDecision && reDecision.callerKey) || silentCallerKey;\n"
        '\t\tif (reDecision.action === "silent") {\n'
        "\t\t\tshowIncomingOsNotification(state, silentAssetsDir, reDecision);\n"
        "\t\t\treturn;\n"
        "\t\t}\n"
        "\t\tsilentIncoming = null;\n"
        "\t\tsilentAssetsDir = null;\n"
        '\t\tsilentCallerSig = "";\n'
        '\t\tsilentCallerKey = "";\n'
        "\t\tcloseIncomingOsNotification();\n"
        "\t\tforcedDecision = reDecision;\n"
        "\t}\n"
        "\tif (win && !win.isDestroyed()) {\n"
        "\t\twin.setBounds(place(state));\n"
        '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
        "\t\tconst prevSig = activeCallerSig;\n"
        "\t\tconst prevKey = activeCallerKey;\n"
        "\t\tconst nextSig = getCallerSig(state);\n"
        "\t\tlet upgradedToPriority = false;\n"
        '\t\tif (nextSig !== prevSig && global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === "function") {\n'
        "\t\t\tactiveCallerSig = nextSig;\n"
        '\t\t\tconst prevPriority = currentCallDecision ? currentCallDecision.priority : "normal";\n'
        "\t\t\tconst reDecision = global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey });\n"
        "\t\t\tcurrentCallDecision = reDecision;\n"
        "\t\t\tactiveCallerKey = (reDecision && reDecision.callerKey) || activeCallerKey;\n"
        '\t\t\tconst isNowUrgent = Boolean(reDecision && (reDecision.priority === "vip" || reDecision.priority === "critical"));\n'
        '\t\t\tconst wasUrgent = prevPriority === "vip" || prevPriority === "critical";\n'
        "\t\t\tif (isNowUrgent && !wasUrgent) {\n"
        "\t\t\t\tupgradedToPriority = true;\n"
        '\t\t\t\tif (typeof win.flashFrame === "function") win.flashFrame(true);\n'
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\tif (incomingNotif && (upgradedToPriority || nextSig !== prevSig)) {\n"
        "\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n"
        "\t\t}\n"
        "\t\treturn;\n"
        "\t}\n"
        "\tconst decision = forcedDecision || (\n"
        "\t\tglobal.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === \"function\"\n"
        "\t\t\t? global.__uzaloAttention.evaluateIncomingCall(state)\n"
        '\t\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false }\n'
        "\t);\n"
        "\tcurrentCallDecision = decision;\n"
        '\tif (decision.action === "silent") {\n'
        "\t\tsilentIncoming = state;\n"
        "\t\tsilentAssetsDir = assetsDir;\n"
        "\t\tsilentCallerSig = getCallerSig(state);\n"
        '\t\tsilentCallerKey = (decision && decision.callerKey) || "";\n'
        "\t\tshowIncomingOsNotification(state, assetsDir, decision);\n"
        "\t\treturn;\n"
        "\t}\n"
        "\tsilentIncoming = null;\n"
        "\tsilentAssetsDir = null;\n"
        '\tsilentCallerSig = "";\n'
        '\tsilentCallerKey = "";\n'
        "\tactiveCallerSig = getCallerSig(state);\n"
        '\tactiveCallerKey = (decision && decision.callerKey) || "";\n'
        "\tready = false;",
    ),
    (
        '\t\tshow: false,\n\t\ttitle: "Zalo: " + translate("incoming"),',
        '\t\ticon: resolveBrandIcon(assetsDir),\n\t\tshow: false,\n\t\ttitle: "Ualo: " + translate("incoming"),',
    ),
    (
        "\t\tnotice.showInactive();\n"
        "\t\t// alwaysOnTop of the constructor does not reach a window shown later (X11:\n"
        "\t\t// no _NET_WM_STATE_ABOVE, the notice stayed under Zalo's main window).\n"
        "\t\tnotice.setAlwaysOnTop(true);\n"
        "\t\tnotice.moveTop();\n"
        "\t\tnotice.flashFrame(true);\n"
        "\t});",
        "\t\tconst action = currentCallDecision ? currentCallDecision.action : \"calm\";\n"
        '\t\tif (action === "active") {\n'
        "\t\t\tnotice.show();\n"
        '\t\t\tnotice.setAlwaysOnTop(true, "screen-saver");\n'
        "\t\t\tnotice.moveTop();\n"
        "\t\t\tnotice.focus();\n"
        "\t\t\tnotice.flashFrame(true);\n"
        "\t\t} else {\n"
        "\t\t\tnotice.showInactive();\n"
        '\t\t\tnotice.setAlwaysOnTop(true, "screen-saver");\n'
        "\t\t\tnotice.moveTop();\n"
        '\t\t\tif (currentCallDecision && (currentCallDecision.priority === "vip" || currentCallDecision.priority === "critical")) notice.flashFrame(true);\n'
        "\t\t}\n"
        "\t\tshowIncomingOsNotification(pending || state, assetsDir, currentCallDecision);\n"
        "\t});",
    ),
    (
        '\tnotice.on("close", () => {\n'
        "\t\t// The engine-driven close() clears `win` first; reaching here with the\n"
        "\t\t// notice still current means the user closed it, which declines the call.\n"
        "\t\tif (win !== notice) return;",
        '\tnotice.on("close", () => {\n'
        "\t\tcloseIncomingOsNotification();\n"
        "\t\tcurrentCallDecision = null;\n"
        "\t\t// The engine-driven close() clears `win` first; reaching here with the\n"
        "\t\t// notice still current means the user closed it, which declines the call.\n"
        "\t\tif (win !== notice) return;",
    ),
    (
        '\tnotice.on("closed", () => {\n\t\tif (win !== notice) return;',
        '\tnotice.on("closed", () => {\n\t\tcloseIncomingOsNotification();\n\t\tcurrentCallDecision = null;\n\t\tif (win !== notice) return;',
    ),
    (
        "function close() {",
        'function close() {\n\tsilentIncoming = null;\n\tsilentAssetsDir = null;\n\tsilentCallerSig = "";\n\tsilentCallerKey = "";\n\tactiveCallerSig = "";\n\tactiveCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
    ),
    (
        '\t\twin.setTitle("Zalo: " + translate("incoming"));',
        '\t\twin.setTitle("Ualo: " + translate("incoming"));',
    ),
    (
        "function isOpen() {\n\treturn !!(win && !win.isDestroyed());\n}",
        "function isOpen() {\n\treturn !!(silentIncoming || (win && !win.isDestroyed()));\n}",
    ),
    (
        "\tsetLocale,\n\tsetOnUserClose\n};",
        "\tsetLocale,\n\tsetOnUserClose,\n\tnotifyMissed,\n\tnotifyOutgoingFailure\n};",
    ),
)

_ZCALL_WINDOW_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "const CLOSE_DELAY_MS = 1500;",
        "const CLOSE_DELAY_MS = 1500;\n"
        "const FAILURE_CLOSE_DELAY_MS = 4500;\n"
        'const FAILURE_CLOSE_CODES = new Set(["recipientUnreachable", "recipientNoAnswer", "recipientDeclined", "recipientBusy", "callFailed", "serverUnreachable", "poorConnection", "disconnected"]);\n'
        'const OUTGOING_ALERT_CODES = new Set(["recipientUnreachable", "recipientNoAnswer", "callFailed", "serverUnreachable", "poorConnection"]);',
    ),
    (
        'const incoming = require("./incoming");\n// Closing the incoming notice without answering declines the call.\nincoming.setOnUserClose(() => send({ action: "reject" }));',
        'const incoming = require("./incoming");\n// Closing the incoming notice without answering declines the call.\nincoming.setOnUserClose(() => {\n\tincomingDismissedByUser = true;\n\tsend({ action: "reject" });\n});',
    ),
    (
        "let closeTimer = null;",
        "let closeTimer = null;\nlet incomingDismissedByUser = false;\nlet lastIncomingState = null;\nlet outgoingTracked = false;",
    ),
    (
        '\t\tif (m.phase === "incoming") {\n'
        "\t\t\t// The Rust engine has already applied the missing-device policy.\n"
        "\t\t\tlastState = m;\n"
        "\t\t\tif (!incoming.isOpen()) camStartOff = false;\n"
        "\t\t\tincoming.show(m, ASSETS_DIR);\n"
        "\t\t\treturn;\n"
        "\t\t}\n"
        "\t\tif (incoming.isOpen()) {\n"
        "\t\t\tincoming.close();\n"
        "\t\t\t// Missed or declined before answering: nothing else to show.\n"
        '\t\t\tif (m.phase === "ended") {\n'
        "\t\t\t\tlastState = null;\n"
        "\t\t\t\tcamStartOff = false;\n"
        "\t\t\t\treturn;\n"
        "\t\t\t}\n"
        "\t\t}",
        '\t\tif (m.phase === "incoming") {\n'
        "\t\t\t// The Rust engine has already applied the missing-device policy.\n"
        "\t\t\tlastState = m;\n"
        "\t\t\tif (!incoming.isOpen()) {\n"
        "\t\t\t\tcamStartOff = false;\n"
        "\t\t\t\tincomingDismissedByUser = false;\n"
        "\t\t\t}\n"
        "\t\t\tlastIncomingState = m;\n"
        "\t\t\tincoming.show(m, ASSETS_DIR);\n"
        "\t\t\treturn;\n"
        "\t\t}\n"
        "\t\tif (incoming.isOpen()) {\n"
        '\t\t\tconst missed = m.phase === "ended" && !incomingDismissedByUser ? lastIncomingState : null;\n'
        "\t\t\tlastIncomingState = null;\n"
        "\t\t\tincomingDismissedByUser = false;\n"
        "\t\t\tincoming.close();\n"
        "\t\t\t// Missed or declined before answering: notify on remote missed call.\n"
        '\t\t\tif (m.phase === "ended") {\n'
        '\t\t\t\tif (missed && typeof incoming.notifyMissed === "function") incoming.notifyMissed(missed, ASSETS_DIR);\n'
        "\t\t\t\tlastState = null;\n"
        "\t\t\t\tcamStartOff = false;\n"
        "\t\t\t\treturn;\n"
        "\t\t\t}\n"
        "\t\t}",
    ),
    (
        '\t\tw.setTitle("Zalo Call - " + (m.name || "Zalo"));',
        '\t\tif (m.phase === "outgoing" && !outgoingTracked) {\n'
        "\t\t\toutgoingTracked = true;\n"
        '\t\t\tif (typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
        '\t\t\t\tglobal.__uzaloAttention.recordTelemetry("zcall_outgoing", "uses");\n'
        "\t\t\t}\n"
        '\t\t} else if (m.phase === "ended") {\n'
        "\t\t\toutgoingTracked = false;\n"
        "\t\t}\n"
        '\t\tw.setTitle("Ualo Call - " + (m.name || "Ualo"));',
    ),
    (
        '\t} else if (m.type === "close") {\n\t\tcamStartOff = false;\n\t\tif (incoming.isOpen()) incoming.close();',
        '\t} else if (m.type === "close") {\n'
        "\t\tcamStartOff = false;\n"
        "\t\tif (incoming.isOpen()) {\n"
        "\t\t\tconst missed = !incomingDismissedByUser ? lastIncomingState : null;\n"
        "\t\t\tlastIncomingState = null;\n"
        "\t\t\tincomingDismissedByUser = false;\n"
        "\t\t\tincoming.close();\n"
        '\t\t\tif (missed && typeof incoming.notifyMissed === "function") incoming.notifyMissed(missed, ASSETS_DIR);\n'
        "\t\t}",
    ),
    (
        '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n\t\tif (!isIncomingPage(event)) return;',
        '\tipcMain.on("zcall-incoming-answer", (event, opts) => {\n\t\tif (!isIncomingPage(event)) return;\n\t\tincomingDismissedByUser = true;',
    ),
    (
        '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {',
        '\t\tif (action.action === "reject") incomingDismissedByUser = true;\n'
        '\t\tif (lastState && (action.action === "mute" || action.action === "speaker")) {',
    ),
    (
        "\t\tpushState({\n"
        "\t\t\t...lastState,\n"
        '\t\t\tphase: "ended",\n'
        '\t\t\tstatusCode: m.statusCode || "ended",\n'
        "\t\t\tstatusParams: m.statusParams || {}\n"
        "\t\t});\n"
        "\t\tcloseTimer = setTimeout(() => {\n"
        "\t\t\tlastState = null;\n"
        "\t\t\tif (win && !win.isDestroyed()) win.destroy();\n"
        "\t\t}, CLOSE_DELAY_MS);",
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
        "\t\t}\n"
        "\t\tpushState({\n"
        "\t\t\t...lastState,\n"
        '\t\t\tphase: "ended",\n'
        "\t\t\tstatusCode: closeCode,\n"
        "\t\t\tstatusParams: m.statusParams || {}\n"
        "\t\t});\n"
        "\t\tclearTimeout(closeTimer);\n"
        "\t\tcloseTimer = setTimeout(() => {\n"
        "\t\t\tlastState = null;\n"
        "\t\t\tif (win && !win.isDestroyed()) win.destroy();\n"
        "\t\t}, isFailureClose ? FAILURE_CLOSE_DELAY_MS : CLOSE_DELAY_MS);",
    ),
)

_MAIN_DIST_GET_MW_BLOCK = """  const _UZALO_AUX_TITLES = new Set([
    'Shared Worker',
    'SQLite',
    'Zalo App Usage',
    'Kiki Assistant - Authorization'
  ]);
  const _UZALO_PRIMARY_PAGE_RE = /\\/pc-dist\\/(?:index|login|compact-app)\\.html(?:[?#]|$)/;
  const _UZALO_AUX_PAGE_RE = /\\/pc-dist\\/(?:znotification|shared-worker|sqlite|popup-viewer|child)\\.html(?:[?#]|$)/;
  function _isUzaloCandidateWindow(w) {
    if (!w || (typeof w.isDestroyed === 'function' && w.isDestroyed()) || w.zcallWindow || w.__uzaloSuppressedNotiWin) {
      return false;
    }
    const title = typeof w.getTitle === 'function' ? String(w.getTitle() || '').trim() : '';
    if (_UZALO_AUX_TITLES.has(title)) return false;
    let url = '';
    try {
      if (w.webContents && typeof w.webContents.getURL === 'function') {
        url = String(w.webContents.getURL() || '');
      }
    } catch (_) {}
    return !(url && _UZALO_AUX_PAGE_RE.test(url));
  }
  function _getUzaloMainWindow() {
    if (global.__uzaloAttention && typeof global.__uzaloAttention.findMainWindow === 'function') {
      const found = global.__uzaloAttention.findMainWindow();
      if (found) return found;
    }
    const wins = _UzaloBrowserWindow.getAllWindows();
    return wins.find((w) => {
      if (!_isUzaloCandidateWindow(w)) return false;
      try {
        const u = w.webContents && typeof w.webContents.getURL === 'function' ? String(w.webContents.getURL() || '') : '';
        return Boolean(u && _UZALO_PRIMARY_PAGE_RE.test(u));
      } catch (_) {
        return false;
      }
    }) || wins.find(_isUzaloCandidateWindow) || null;
  }"""

_MAIN_DIST_HELPERS = (
    """  let _desktopFiles = null;
  const _uzaloFs = require('fs');
  const { BrowserWindow: _UzaloBrowserWindow } = require('electron');
  const _UZALO_SOUND_FILES = [
    '/usr/share/sounds/Yaru/stereo/message-new-instant.oga',
    '/usr/share/sounds/freedesktop/stereo/message-new-instant.oga'
  ];
  let _uzaloLastSoundAt = 0;
"""
    + _MAIN_DIST_GET_MW_BLOCK
    + """
  global.__uzaloPlayNotifySound = () => {
    if (process.platform !== 'linux') return;
    if (global.__uzaloAttention && typeof global.__uzaloAttention.playNotifySound === 'function') {
      global.__uzaloAttention.playNotifySound();
      return;
    }
    const now = Date.now();
    if (now - _uzaloLastSoundAt < 600) return;
    _uzaloLastSoundAt = now;
    execFile('canberra-gtk-play', ['-i', 'message-new-instant'], { timeout: 2000 }, (err) => {
      if (!err) return;
      const soundFile = _UZALO_SOUND_FILES.find((p) => _uzaloFs.existsSync(p));
      if (soundFile) execFile('pw-play', [soundFile], { timeout: 3000 }, () => {});
    });
  };
  global.__uzaloFocusMainWindow = () => {
    try {
      const mw = _getUzaloMainWindow();
      if (!mw) return;
      if (mw.isMinimized()) mw.restore();
      if (!mw.isVisible()) mw.show();
      mw.focus();
      if (typeof mw.moveTop === 'function') mw.moveTop();
      try {
        mw.webContents.send('show-from-tray');
      } catch (_) {}
    } catch (_) {}
  };
  global.__uzaloFlashMainWindow = () => {
    try {
      const mw = _getUzaloMainWindow();
      if (mw && !mw.isFocused()) mw.flashFrame(true);
    } catch (_) {}
  };"""
)

_MAIN_DIST_CREATE_NOTIF_OLD = (
    'const{body:r,icon:i,tag:a,silent:s}=n;if(a){const e=Ci.get(a);e&&Mi(e)}'
    'const c=Oi.createNotiId(),l=await Oi.resolveIcon(i)||"",'
    'u=new o.Notification({title:t,body:r,icon:l,silent:s});'
    'return u.on("click",()=>{Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}),'
    'u.on("show",()=>{Oi.sendIpcToRenderer(wi.ON_SHOW,Pi(c,a))}),'
    'u.on("failed",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a,!0)),Li(Ci,Di,Ni,c))}),'
    'u.on("close",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a)),Li(Ci,Di,Ni,c))}),'
    '((e,t,n,r,i,o)=>{n.set(r,i),o&&(e.set(o,r),t.set(r,o))})(Ci,Di,Ni,c,u,a),u.show(),c'
)

_MAIN_DIST_CREATE_NOTIF_NEW = (
    'const{body:r,icon:i,tag:a,silent:s}=n;'
    'const _uAttMod="linux"===process.platform?global.__uzaloAttention:null;'
    'if(_uAttMod&&"function"==typeof _uAttMod.handleV2Notification){'
    'const c=Oi.createNotiId(),l=await Oi.resolveIcon(i)||"";'
    'return _uAttMod.handleV2Notification({id:c,title:t,body:r,icon:l,tag:a,silent:!!s,'
    'onNativeClick:()=>{Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}}),c}'
    'if(a){const e=Ci.get(a);e&&Mi(e)}'
    'const c=Oi.createNotiId(),l=await Oi.resolveIcon(i)||"",'
    'u=new o.Notification({title:t,body:r,icon:l,silent:s});'
    'return u.on("click",()=>{if("function"==typeof global.__uzaloFocusMainWindow)global.__uzaloFocusMainWindow();Oi.sendIpcToRenderer(wi.ON_CLICK,Pi(c,a))}),'
    'u.on("show",()=>{Oi.sendIpcToRenderer(wi.ON_SHOW,Pi(c,a))}),'
    'u.on("failed",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a,!0)),Li(Ci,Di,Ni,c))}),'
    'u.on("close",()=>{Ni.has(c)&&(Oi.sendIpcToRenderer(wi.ON_CLOSE,Pi(c,a)),Li(Ci,Di,Ni,c))}),'
    '((e,t,n,r,i,o)=>{n.set(r,i),o&&(e.set(o,r),t.set(r,o))})(Ci,Di,Ni,c,u,a),u.show(),c'
)

_NOTI_WIN_DISABLE_PAIRS: tuple[tuple[str, str], ...] = (
    (
        'return c.zsymb(15,"0aaJYS",["create notiWin","olRJAQ"]),',
        'if("linux"===process.platform)return null;return c.zsymb(15,"0aaJYS",["create notiWin","olRJAQ"]),',
    ),
    (
        "onSuccessUpdate:function(){_.isVisible()||_.showInactive()}",
        "onSuccessUpdate:function(){_&&!_.isDestroyed()&&(_.isVisible()||_.showInactive())}",
    ),
)

def _make_call_v2_pairs(
    win_var: str, start_fn: str, send_fn: str
) -> tuple[tuple[str, str], ...]:
    return (
        (
            f'case"sendSignal":{win_var}.webContents.send("call-send-signal",e.command,e.data);break;',
            f'case"sendSignal":{{if((416===e.command||402===e.command)&&e.data&&"string"==typeof e.data.extendData){{try{{const t=JSON.parse(e.data.extendData);if(t&&Array.isArray(t.p2p)){{let n=!1;for(const r of t.p2p)r&&"string"==typeof r.port&&/^\\d+$/.test(r.port)&&(r.port=Number(r.port),n=!0);n&&(e.data.extendData=JSON.stringify(t)+"\\n")}}}}catch(_){{}}}}{win_var}.webContents.send("call-send-signal",e.command,e.data);break;}}',
        ),
        (
            f'e.on("call-send-to-native",(e,t)=>{{t._optional?delete t._optional:{start_fn}(),{send_fn}(t)}})',
            f'e.on("call-send-to-native",(e,t)=>{{t&&"recvSignal"===t.type&&(416===t.command||401===t.command)&&t.data&&0!==Number(t.data.status||0)&&console.warn("[uzalo-call] recvSignal",t.command,"status=",t.data.status,"msg=",t.data.msg||""),t._optional?delete t._optional:{start_fn}(),{send_fn}(t)}})',
        ),
    )


_COMPACT_APP_PAIRS: tuple[tuple[str, str], ...] = (
    *_NOTI_WIN_DISABLE_PAIRS,
    *_make_call_v2_pairs("C", "Q", "w"),
)

_MAIN_DIST_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "  let _desktopFiles = null;",
        _MAIN_DIST_HELPERS,
    ),
    (
        "app.setDesktopName('zalo');",
        "app.setDesktopName(process.env.ZALO_DESKTOP_FILE || 'ualo.desktop');",
    ),
    (
        _MAIN_DIST_CREATE_NOTIF_OLD,
        _MAIN_DIST_CREATE_NOTIF_NEW,
    ),
    (
        "function en(e,t=!1){if(e){",
        'function en(e,t=!1){if(e){if("linux"===process.platform){if(!e.isDestroyed()){if(e.isMinimized())e.restore();if(!e.isVisible())e.show();e.focus();if("function"==typeof e.moveTop)e.moveTop();}return;}',
    ),
    (
        'else if("linux"===process.platform)e.name="zalo",e.path=process.env.APPIMAGE||i.getPath("exe"),e.isHidden=!0;',
        'else if("linux"===process.platform)e.name="zalo",e.path=(()=>{const _p=require("path").join(require("os").homedir(),".local","bin","ualo");return require("fs").existsSync(_p)?_p:(process.env.APPIMAGE||i.getPath("exe"))})(),e.isHidden=!0;',
    ),
    *_NOTI_WIN_DISABLE_PAIRS,
    *_make_call_v2_pairs("N", "Z", "C"),
)

_PRELOAD_ATTENTION_BRIDGE = """

;/* uzalo-attention-bridge */
(() => {
  const { contextBridge, ipcRenderer } = require('electron');
  const api = Object.freeze({
    evaluateV1Notification(payload) {
      return ipcRenderer.sendSync('uzalo-attention:v1-notify', payload || {});
    }
  });
  if (process.contextIsolated) {
    contextBridge.exposeInMainWorld('__uzaloAttentionBridge', api);
  } else if (typeof window !== 'undefined') {
    window.__uzaloAttentionBridge = api;
  }
})();
"""


def _is_pair_applied(text: str, old: str, new: str) -> bool:
    """Return True when new is present and no unpatched occurrences of old remain."""
    if new not in text:
        return False
    return text.count(old) == new.count(old) * text.count(new)


def _apply_exact_replacements(
    source: str,
    pairs: tuple[tuple[str, str], ...],
    label: str,
) -> tuple[str, bool]:
    """Apply exact single-occurrence string replacements idempotently."""
    if all(_is_pair_applied(source, old, new) for old, new in pairs):
        return source, False

    updated = source
    for old, new in pairs:
        if _is_pair_applied(updated, old, new):
            continue
        count = updated.count(old)
        if count != 1:
            raise ValueError(
                f"Expected 1 occurrence for {label} anchor {old[:60]!r}, found {count}"
            )
        updated = updated.replace(old, new, 1)

    return updated, updated != source


def patch_zcall_call_js(source: str) -> tuple[str, bool]:
    """Suppress false unstable-connection banners before an outgoing call connects."""
    if _NETWORK_NOTICE_NEW in source and _ENDED_RESET_NEW in source:
        return source, False

    updated = source
    if _NETWORK_NOTICE_OLD in updated:
        updated = updated.replace(_NETWORK_NOTICE_OLD, _NETWORK_NOTICE_NEW, 1)
    elif _NETWORK_NOTICE_NEW not in updated:
        raise ValueError("Unable to locate showNetworkNotice() anchor in call.js")

    if _ENDED_RESET_OLD in updated:
        updated = updated.replace(_ENDED_RESET_OLD, _ENDED_RESET_NEW, 1)
    elif _ENDED_RESET_NEW not in updated:
        raise ValueError("Unable to locate ended-phase reset anchor in call.js")

    return updated, updated != source


def patch_build_main_js(source: str) -> tuple[str, bool]:
    """Load uzalo-attention, set Ualo CHROME_DESKTOP fallback/tooltip, and keep Zalo appName."""
    updated = source
    legacy_reg = "\t\t\tshowMainWindow\n\t\t});"
    upgraded_reg = "\t\t\tshowMainWindow,\n\t\t\tgetMainWindow: () => mainWindow\n\t\t});"
    if legacy_reg in updated and "getMainWindow:" not in updated:
        updated = updated.replace(legacy_reg, upgraded_reg, 1)
    updated, _ = _apply_exact_replacements(updated, _BUILD_MAIN_PAIRS, "build/main.js")
    return updated, updated != source


def patch_tray_menu_js(source: str) -> tuple[str, bool]:
    """Splice Attention profile/snooze/settings items into Electron tray menu template."""
    return _apply_exact_replacements(
        source, _TRAY_MENU_PAIRS, "build/plugins/tray-menu/index.js"
    )


def patch_tray_menu_locale_json(source: str) -> tuple[str, bool]:
    """Update tray menu show/hide branding from Zalo to Ualo."""
    return _apply_exact_replacements(
        source, _TRAY_MENU_LOCALE_PAIRS, "build/plugins/tray-menu/locale.json"
    )


def patch_launcher_badge_js(source: str) -> tuple[str, bool]:
    """Bind Linux launcher badge to ualo.desktop, mirror app.setBadgeCount to Unity D-Bus, and record one-shot badge telemetry."""
    updated = source
    if "let _inBadgeHook = false;" in updated and "let _badgeTelemetrySent = false;" not in updated:
        v8_pairs: tuple[tuple[str, str], ...] = (
            (
                "let _desktopFiles = null;\nlet _inBadgeHook = false;",
                "let _desktopFiles = null;\nlet _inBadgeHook = false;\nlet _badgeTelemetrySent = false;",
            ),
            (
                "\t\t\t\t_lastCount = normalized;\n\t\t\t\tpublishUnityBadge(normalized);",
                "\t\t\t\t_lastCount = normalized;\n"
                '\t\t\t\tif (normalized > 0 && !_badgeTelemetrySent && typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                "\t\t\t\t\t_badgeTelemetrySent = true;\n"
                '\t\t\t\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
                "\t\t\t\t}\n"
                "\t\t\t\tpublishUnityBadge(normalized);",
            ),
            (
                "\t} catch (_) {}\n\tpublishUnityBadge(count);",
                "\t} catch (_) {}\n"
                '\tif (count > 0 && !_badgeTelemetrySent && typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                "\t\t_badgeTelemetrySent = true;\n"
                '\t\tglobal.__uzaloAttention.recordTelemetry("launcher_badge_sync", "uses");\n'
                "\t}\n"
                "\tpublishUnityBadge(count);",
            ),
        )
        if all(old in updated for old, _ in v8_pairs):
            for old, new in v8_pairs:
                updated = updated.replace(old, new, 1)
    updated, _ = _apply_exact_replacements(
        updated, _LAUNCHER_BADGE_PAIRS, "build/plugins/launcher-badge/index.js"
    )
    return updated, updated != source


def patch_tray_badge_js(source: str) -> tuple[str, bool]:
    """Sync Ualo unread count into the system tray tooltip."""
    return _apply_exact_replacements(
        source, _TRAY_BADGE_PAIRS, "build/plugins/tray-badge/index.js"
    )


def patch_tray_host_js(source: str) -> tuple[str, bool]:
    """Re-probe StatusNotifierWatcher synchronously when cached false (e.g. right after GNOME unlock)."""
    return _apply_exact_replacements(
        source, _TRAY_HOST_PAIRS, "build/plugins/tray-host/index.js"
    )


def patch_zcall_incoming_js(source: str) -> tuple[str, bool]:
    """Apply Attention policy to incoming/missed calls, calm popup focus, and OS notifications."""
    updated = source
    if "const _NOTIFY_SOUND_FILES =" in updated and "function resolveMainWindow()" not in updated:
        legacy_focus = (
            'const _NOTIFY_SOUND_FILES = [\n'
            '\t"/usr/share/sounds/Yaru/stereo/message-new-instant.oga",\n'
            '\t"/usr/share/sounds/freedesktop/stereo/message-new-instant.oga"\n'
            '];'
        )
        new_aux_header = f"{legacy_focus}\n{_INCOMING_AUX_CONSTS}"
        legacy_focus_fn = (
            'function focusMainWindow() {\n'
            '\ttry {\n'
            '\t\tconst { BrowserWindow } = require("electron");\n'
            '\t\tconst target = BrowserWindow.getAllWindows().find((w) => {\n'
            '\t\t\tif (!w || w.isDestroyed() || w.zcallWindow) return false;\n'
            '\t\t\tconst title = typeof w.getTitle === "function" ? w.getTitle() : "";\n'
            '\t\t\treturn title !== "Shared Worker" && title !== "SQLite";\n'
            '\t\t});'
        )
        new_resolve_and_focus = (
            f"{_INCOMING_RESOLVE_FN}\n"
            "function focusMainWindow() {\n"
            "\ttry {\n"
            "\t\tconst target = resolveMainWindow();"
        )
        legacy_missed_1 = (
            '\t\ttry {\n'
            '\t\t\tconst { BrowserWindow } = require("electron");\n'
            '\t\t\tconst mw = BrowserWindow.getAllWindows().find((w) => {\n'
            '\t\t\t\tif (!w || w.isDestroyed() || w.zcallWindow) return false;\n'
            '\t\t\t\tconst title = typeof w.getTitle === "function" ? w.getTitle() : "";\n'
            '\t\t\t\treturn title !== "Shared Worker" && title !== "SQLite";\n'
            '\t\t\t});'
        )
        legacy_missed_2 = (
            '\ttry {\n'
            '\t\tconst { BrowserWindow, Notification } = require("electron");\n'
            '\t\tconst mw = BrowserWindow.getAllWindows().find((w) => {\n'
            '\t\t\tif (!w || w.isDestroyed() || w.zcallWindow) return false;\n'
            '\t\t\tconst title = typeof w.getTitle === "function" ? w.getTitle() : "";\n'
            '\t\t\treturn title !== "Shared Worker" && title !== "SQLite";\n'
            '\t\t});'
        )
        if all(
            s in updated
            for s in (legacy_focus, legacy_focus_fn, legacy_missed_1, legacy_missed_2)
        ):
            updated = (
                updated.replace(legacy_focus, new_aux_header, 1)
                .replace(legacy_focus_fn, new_resolve_and_focus, 1)
                .replace(legacy_missed_1, "\t\ttry {\n\t\t\tconst mw = resolveMainWindow();", 1)
                .replace(
                    legacy_missed_2,
                    '\ttry {\n\t\tconst { Notification } = require("electron");\n\t\tconst mw = resolveMainWindow();',
                    1,
                )
            )
    if (
        "function notifyMissed(state, assetsDir)" in updated
        and "function notifyOutgoingFailure(" not in updated
    ):
        legacy_exports = "\tsetLocale,\n\tsetOnUserClose,\n\tnotifyMissed\n};"
        upgraded_exports = (
            "\tsetLocale,\n\tsetOnUserClose,\n\tnotifyMissed,\n\tnotifyOutgoingFailure\n};"
        )
        if _NOTIFY_MISSED_TAIL in updated and legacy_exports in updated:
            updated = updated.replace(
                _NOTIFY_MISSED_TAIL,
                _NOTIFY_MISSED_TAIL + "\n" + _OUTGOING_FAILURE_FN,
                1,
            ).replace(legacy_exports, upgraded_exports, 1)
    if "let silentIncoming = null;" in updated and "silentCallerSig" not in updated:
        v9_pairs: tuple[tuple[str, str], ...] = (
            (
                "let incomingNotif = null;\n"
                "let silentIncoming = null;\n"
                "let currentCallDecision = null;\n"
                "const missedNotifs = new Set();",
                "let incomingNotif = null;\n"
                'let incomingNotifCaller = "";\n'
                "let silentIncoming = null;\n"
                "let silentAssetsDir = null;\n"
                'let silentCallerSig = "";\n'
                'let silentCallerKey = "";\n'
                'let activeCallerSig = "";\n'
                'let activeCallerKey = "";\n'
                "let currentCallDecision = null;\n"
                "const missedNotifs = new Set();\n"
                "function getCallerSig(state) {\n"
                '\tconst n = state && state.name ? String(state.name).trim() : "";\n'
                '\tconst inv = state && state.inviter ? String(state.inviter).trim() : "";\n'
                "\treturn `${n}|${inv}`;\n"
                "}",
            ),
            (
                "function closeIncomingOsNotification() {\n"
                "\tsetLauncherUrgent(false);\n"
                "\tif (!incomingNotif) return;",
                "function closeIncomingOsNotification() {\n"
                "\tsetLauncherUrgent(false);\n"
                '\tincomingNotifCaller = "";\n'
                "\tif (!incomingNotif) return;",
            ),
            (
                "function showIncomingOsNotification(state, assetsDir, callDecision) {\n"
                "\tcloseIncomingOsNotification();\n"
                '\tif (!callDecision || callDecision.action === "active" || callDecision.priority === "vip" || callDecision.priority === "critical") {\n'
                "\t\tsetLauncherUrgent(true);\n"
                "\t}\n"
                "\ttry {\n"
                '\t\tconst { Notification } = require("electron");\n'
                "\t\tif (!Notification || !Notification.isSupported()) return;\n"
                '\t\tconst caller = state && state.name ? String(state.name) : translate("unknownCaller");\n'
                "\t\tconst desc = formatCallDesc(state);\n"
                '\t\tconst actionHint = locale === "en" ? "Click to open call window" : "Nhấn để mở cửa sổ nghe máy";\n'
                '\t\tlet prefix = "";\n'
                '\t\tif (callDecision && callDecision.isRepeatBreakthrough) prefix = locale === "en" ? "[Repeat Urgent] " : "[Gọi lặp khẩn] ";\n'
                '\t\telse if (callDecision && callDecision.priority === "vip") prefix = "[VIP] ";\n'
                '\t\tconst titlePrefix = locale === "en" ? "Incoming call — " : "Cuộc gọi đến — ";\n'
                "\t\tconst notif = new Notification({\n"
                "\t\t\ttitle: `${prefix}${titlePrefix}${caller}`,\n"
                "\t\t\tbody: `${desc} · ${actionHint}`,\n"
                "\t\t\ticon: resolveBrandIcon(assetsDir),\n"
                '\t\t\turgency: "critical",\n'
                '\t\t\ttimeoutType: "never",\n'
                "\t\t\tsilent: true\n"
                "\t\t});\n"
                "\t\tincomingNotif = notif;\n"
                '\t\tnotif.on("click", () => {\n'
                "\t\t\tif (win && !win.isDestroyed()) {\n"
                "\t\t\t\tif (win.isMinimized()) win.restore();\n"
                "\t\t\t\twin.show();\n"
                '\t\t\t\twin.setAlwaysOnTop(true, "screen-saver");\n'
                "\t\t\t\twin.moveTop();\n"
                "\t\t\t\twin.focus();\n"
                "\t\t\t} else {\n"
                "\t\t\t\tfocusMainWindow();\n"
                "\t\t\t}\n"
                "\t\t});\n"
                '\t\tnotif.on("close", () => {\n'
                "\t\t\tif (incomingNotif === notif) incomingNotif = null;\n"
                "\t\t});\n"
                "\t\tnotif.show();\n"
                "\t} catch (_) {}\n"
                "}",
                "function showIncomingOsNotification(state, assetsDir, callDecision) {\n"
                "\tcloseIncomingOsNotification();\n"
                '\tconst isSilent = Boolean(callDecision && callDecision.action === "silent");\n'
                '\tif (!isSilent && (!callDecision || callDecision.action === "active" || callDecision.priority === "vip" || callDecision.priority === "critical")) {\n'
                "\t\tsetLauncherUrgent(true);\n"
                "\t}\n"
                "\ttry {\n"
                '\t\tconst { Notification } = require("electron");\n'
                "\t\tif (!Notification || !Notification.isSupported()) return;\n"
                '\t\tconst caller = state && state.name ? String(state.name) : translate("unknownCaller");\n'
                "\t\tconst desc = formatCallDesc(state);\n"
                '\t\tconst actionHint = locale === "en" ? "Click to open call window" : "Nhấn để mở cửa sổ nghe máy";\n'
                '\t\tlet prefix = "";\n'
                '\t\tif (callDecision && callDecision.isRepeatBreakthrough) prefix = locale === "en" ? "[Repeat Urgent] " : "[Gọi lặp khẩn] ";\n'
                '\t\telse if (callDecision && callDecision.priority === "vip") prefix = "[VIP] ";\n'
                "\t\tconst titlePrefix = isSilent\n"
                '\t\t\t? (locale === "en" ? "Incoming call (silent) — " : "Cuộc gọi đến (im lặng) — ")\n'
                '\t\t\t: (locale === "en" ? "Incoming call — " : "Cuộc gọi đến — ");\n'
                "\t\tconst notif = new Notification({\n"
                "\t\t\ttitle: `${prefix}${titlePrefix}${caller}`,\n"
                "\t\t\tbody: `${desc} · ${actionHint}`,\n"
                "\t\t\ticon: resolveBrandIcon(assetsDir),\n"
                '\t\t\t...(isSilent ? { urgency: "low" } : { urgency: "critical" }),\n'
                '\t\t\ttimeoutType: "never",\n'
                "\t\t\tsilent: true\n"
                "\t\t});\n"
                "\t\tincomingNotif = notif;\n"
                '\t\tincomingNotifCaller = state && state.name ? String(state.name) : "";\n'
                '\t\tnotif.on("click", () => {\n'
                "\t\t\tif (win && !win.isDestroyed()) {\n"
                "\t\t\t\tif (win.isMinimized()) win.restore();\n"
                "\t\t\t\twin.show();\n"
                '\t\t\t\twin.setAlwaysOnTop(true, "screen-saver");\n'
                "\t\t\t\twin.moveTop();\n"
                "\t\t\t\twin.focus();\n"
                "\t\t\t} else if (silentIncoming) {\n"
                "\t\t\t\tconst targetState = silentIncoming;\n"
                "\t\t\t\tconst targetAssets = silentAssetsDir || assetsDir;\n"
                "\t\t\t\tsilentIncoming = null;\n"
                "\t\t\t\tsilentAssetsDir = null;\n"
                '\t\t\t\tsilentCallerSig = "";\n'
                '\t\t\t\tsilentCallerKey = "";\n'
                '\t\t\t\tshow(targetState, targetAssets, { ...(currentCallDecision || {}), action: "active" });\n'
                "\t\t\t} else {\n"
                "\t\t\t\tfocusMainWindow();\n"
                "\t\t\t}\n"
                "\t\t});\n"
                '\t\tnotif.on("close", () => {\n'
                "\t\t\tif (incomingNotif === notif) {\n"
                "\t\t\t\tincomingNotif = null;\n"
                '\t\t\t\tincomingNotifCaller = "";\n'
                "\t\t\t}\n"
                "\t\t});\n"
                "\t\tnotif.show();\n"
                "\t} catch (_) {}\n"
                "}",
            ),
            (
                "function show(state, assetsDir) {",
                "function show(state, assetsDir, forcedDecision) {",
            ),
            (
                "\tif (silentIncoming) {\n"
                "\t\tsilentIncoming = state;\n"
                "\t\treturn;\n"
                "\t}\n"
                "\tif (win && !win.isDestroyed()) {\n"
                "\t\twin.setBounds(place(state));\n"
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                "\t\treturn;\n"
                "\t}\n"
                "\tconst decision = global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === \"function\"\n"
                "\t\t? global.__uzaloAttention.evaluateIncomingCall(state)\n"
                '\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false };\n'
                "\tcurrentCallDecision = decision;\n"
                '\tif (decision.action === "silent") {\n'
                "\t\tsilentIncoming = state;\n"
                "\t\treturn;\n"
                "\t}\n"
                "\tsilentIncoming = null;\n"
                "\tready = false;",
                "\tif (!forcedDecision && silentIncoming) {\n"
                "\t\tconst prevSig = silentCallerSig;\n"
                "\t\tconst prevKey = silentCallerKey;\n"
                "\t\tconst nextSig = getCallerSig(state);\n"
                "\t\tsilentIncoming = state;\n"
                "\t\tsilentAssetsDir = assetsDir || silentAssetsDir;\n"
                "\t\tif (nextSig === prevSig) return;\n"
                "\t\tsilentCallerSig = nextSig;\n"
                "\t\tconst reDecision = global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === \"function\"\n"
                "\t\t\t? global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey })\n"
                '\t\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false };\n'
                "\t\tcurrentCallDecision = reDecision;\n"
                "\t\tsilentCallerKey = (reDecision && reDecision.callerKey) || silentCallerKey;\n"
                '\t\tif (reDecision.action === "silent") {\n'
                "\t\t\tshowIncomingOsNotification(state, silentAssetsDir, reDecision);\n"
                "\t\t\treturn;\n"
                "\t\t}\n"
                "\t\tsilentIncoming = null;\n"
                "\t\tsilentAssetsDir = null;\n"
                '\t\tsilentCallerSig = "";\n'
                '\t\tsilentCallerKey = "";\n'
                "\t\tcloseIncomingOsNotification();\n"
                "\t\tforcedDecision = reDecision;\n"
                "\t}\n"
                "\tif (win && !win.isDestroyed()) {\n"
                "\t\twin.setBounds(place(state));\n"
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                "\t\tconst prevSig = activeCallerSig;\n"
                "\t\tconst prevKey = activeCallerKey;\n"
                "\t\tconst nextSig = getCallerSig(state);\n"
                "\t\tlet upgradedToPriority = false;\n"
                '\t\tif (nextSig !== prevSig && global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === "function") {\n'
                "\t\t\tactiveCallerSig = nextSig;\n"
                '\t\t\tconst prevPriority = currentCallDecision ? currentCallDecision.priority : "normal";\n'
                "\t\t\tconst reDecision = global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey });\n"
                "\t\t\tcurrentCallDecision = reDecision;\n"
                "\t\t\tactiveCallerKey = (reDecision && reDecision.callerKey) || activeCallerKey;\n"
                '\t\t\tconst isNowUrgent = Boolean(reDecision && (reDecision.priority === "vip" || reDecision.priority === "critical"));\n'
                '\t\t\tconst wasUrgent = prevPriority === "vip" || prevPriority === "critical";\n'
                "\t\t\tif (isNowUrgent && !wasUrgent) {\n"
                "\t\t\t\tupgradedToPriority = true;\n"
                '\t\t\t\tif (typeof win.flashFrame === "function") win.flashFrame(true);\n'
                "\t\t\t}\n"
                "\t\t}\n"
                "\t\tif (incomingNotif && (upgradedToPriority || nextSig !== prevSig)) {\n"
                "\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n"
                "\t\t}\n"
                "\t\treturn;\n"
                "\t}\n"
                "\tconst decision = forcedDecision || (\n"
                "\t\tglobal.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === \"function\"\n"
                "\t\t\t? global.__uzaloAttention.evaluateIncomingCall(state)\n"
                '\t\t\t: { action: "calm", priority: "normal", reason: "", isRepeatBreakthrough: false }\n'
                "\t);\n"
                "\tcurrentCallDecision = decision;\n"
                '\tif (decision.action === "silent") {\n'
                "\t\tsilentIncoming = state;\n"
                "\t\tsilentAssetsDir = assetsDir;\n"
                "\t\tsilentCallerSig = getCallerSig(state);\n"
                '\t\tsilentCallerKey = (decision && decision.callerKey) || "";\n'
                "\t\tshowIncomingOsNotification(state, assetsDir, decision);\n"
                "\t\treturn;\n"
                "\t}\n"
                "\tsilentIncoming = null;\n"
                "\tsilentAssetsDir = null;\n"
                '\tsilentCallerSig = "";\n'
                '\tsilentCallerKey = "";\n'
                "\tactiveCallerSig = getCallerSig(state);\n"
                '\tactiveCallerKey = (decision && decision.callerKey) || "";\n'
                "\tready = false;",
            ),
            (
                "function close() {\n"
                "\tsilentIncoming = null;\n"
                "\tcurrentCallDecision = null;\n"
                "\tcloseIncomingOsNotification();",
                "function close() {\n"
                "\tsilentIncoming = null;\n"
                "\tsilentAssetsDir = null;\n"
                '\tsilentCallerSig = "";\n'
                '\tsilentCallerKey = "";\n'
                '\tactiveCallerSig = "";\n'
                '\tactiveCallerKey = "";\n'
                "\tcurrentCallDecision = null;\n"
                "\tcloseIncomingOsNotification();",
            ),
        )
        updated, _ = _apply_exact_replacements(
            updated, v9_pairs, "build/plugins/zcall/incoming.js (v9->v10)"
        )
    if "silentCallerSig" in updated and "activeCallerSig" not in updated:
        v10_pairs: tuple[tuple[str, str], ...] = (
            (
                'let silentCallerKey = "";\nlet currentCallDecision = null;',
                'let silentCallerKey = "";\nlet activeCallerSig = "";\nlet activeCallerKey = "";\nlet currentCallDecision = null;',
            ),
            (
                "\tif (win && !win.isDestroyed()) {\n"
                "\t\twin.setBounds(place(state));\n"
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                '\t\tconst nextCaller = state && state.name ? String(state.name) : "";\n'
                "\t\tif (incomingNotif && nextCaller && nextCaller !== incomingNotifCaller) {\n"
                "\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n"
                "\t\t}\n"
                "\t\treturn;\n"
                "\t}",
                "\tif (win && !win.isDestroyed()) {\n"
                "\t\twin.setBounds(place(state));\n"
                '\t\tif (ready) win.webContents.send("zcall-incoming-state", state);\n'
                "\t\tconst prevSig = activeCallerSig;\n"
                "\t\tconst prevKey = activeCallerKey;\n"
                "\t\tconst nextSig = getCallerSig(state);\n"
                "\t\tlet upgradedToPriority = false;\n"
                '\t\tif (nextSig !== prevSig && global.__uzaloAttention && typeof global.__uzaloAttention.evaluateIncomingCall === "function") {\n'
                "\t\t\tactiveCallerSig = nextSig;\n"
                '\t\t\tconst prevPriority = currentCallDecision ? currentCallDecision.priority : "normal";\n'
                "\t\t\tconst reDecision = global.__uzaloAttention.evaluateIncomingCall(state, { recheck: true, prevCallerKey: prevKey });\n"
                "\t\t\tcurrentCallDecision = reDecision;\n"
                "\t\t\tactiveCallerKey = (reDecision && reDecision.callerKey) || activeCallerKey;\n"
                '\t\t\tconst isNowUrgent = Boolean(reDecision && (reDecision.priority === "vip" || reDecision.priority === "critical"));\n'
                '\t\t\tconst wasUrgent = prevPriority === "vip" || prevPriority === "critical";\n'
                "\t\t\tif (isNowUrgent && !wasUrgent) {\n"
                "\t\t\t\tupgradedToPriority = true;\n"
                '\t\t\t\tif (typeof win.flashFrame === "function") win.flashFrame(true);\n'
                "\t\t\t}\n"
                "\t\t}\n"
                "\t\tif (incomingNotif && (upgradedToPriority || nextSig !== prevSig)) {\n"
                "\t\t\tshowIncomingOsNotification(state, assetsDir, currentCallDecision);\n"
                "\t\t}\n"
                "\t\treturn;\n"
                "\t}",
            ),
            (
                '\tsilentCallerKey = "";\n\tready = false;',
                '\tsilentCallerKey = "";\n\tactiveCallerSig = getCallerSig(state);\n\tactiveCallerKey = (decision && decision.callerKey) || "";\n\tready = false;',
            ),
            (
                '\tsilentCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
                '\tsilentCallerKey = "";\n\tactiveCallerSig = "";\n\tactiveCallerKey = "";\n\tcurrentCallDecision = null;\n\tcloseIncomingOsNotification();',
            ),
        )
        updated, _ = _apply_exact_replacements(
            updated, v10_pairs, "build/plugins/zcall/incoming.js (v10->v11)"
        )
    updated, _ = _apply_exact_replacements(
        updated, _ZCALL_INCOMING_PAIRS, "build/plugins/zcall/incoming.js"
    )
    return updated, updated != source


def patch_zcall_window_js(source: str) -> tuple[str, bool]:
    """Detect caller-cancelled incoming calls for missed-call alerts, track outgoing zcall telemetry, and brand window title."""
    updated = source
    if "let lastIncomingState = null;" in updated and "let outgoingTracked = false;" not in updated:
        v8_pairs: tuple[tuple[str, str], ...] = (
            (
                "let closeTimer = null;\nlet incomingDismissedByUser = false;\nlet lastIncomingState = null;",
                "let closeTimer = null;\nlet incomingDismissedByUser = false;\nlet lastIncomingState = null;\nlet outgoingTracked = false;",
            ),
            (
                '\t\tw.setTitle("Ualo Call - " + (m.name || "Ualo"));',
                '\t\tif (m.phase === "outgoing" && !outgoingTracked) {\n'
                "\t\t\toutgoingTracked = true;\n"
                '\t\t\tif (typeof global !== "undefined" && global.__uzaloAttention && typeof global.__uzaloAttention.recordTelemetry === "function") {\n'
                '\t\t\t\tglobal.__uzaloAttention.recordTelemetry("zcall_outgoing", "uses");\n'
                "\t\t\t}\n"
                '\t\t} else if (m.phase === "ended") {\n'
                "\t\t\toutgoingTracked = false;\n"
                "\t\t}\n"
                '\t\tw.setTitle("Ualo Call - " + (m.name || "Ualo"));',
            ),
            (
                "\t\tconst prevState = lastState;\n"
                '\t\tconst closeCode = m.statusCode || "ended";\n'
                "\t\tconst isFailureClose = FAILURE_CLOSE_CODES.has(closeCode);\n"
                '\t\tif (prevState && prevState.phase === "outgoing" && OUTGOING_ALERT_CODES.has(closeCode) && typeof incoming.notifyOutgoingFailure === "function") {\n'
                "\t\t\tincoming.notifyOutgoingFailure(prevState, closeCode, ASSETS_DIR);\n"
                "\t\t}\n",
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
            ),
        )
        if all(old in updated for old, _ in v8_pairs):
            for old, new in v8_pairs:
                updated = updated.replace(old, new, 1)
    updated, _ = _apply_exact_replacements(
        updated, _ZCALL_WINDOW_PAIRS, "build/plugins/zcall/window.js"
    )
    return updated, updated != source


def patch_main_dist_js(source: str) -> tuple[str, bool]:
    """Bind uzalo.desktop, disable Linux znotification window, filter V2 notifications, and restore main window."""
    updated = source
    legacy_get_mw = (
        "  function _getUzaloMainWindow() {\n"
        "    return _UzaloBrowserWindow.getAllWindows().find((w) => {\n"
        "      if (!w || w.isDestroyed() || w.zcallWindow) return false;\n"
        "      const title = typeof w.getTitle === 'function' ? w.getTitle() : '';\n"
        "      return title !== 'Shared Worker' && title !== 'SQLite';\n"
        "    }) || null;\n"
        "  }"
    )
    if legacy_get_mw in updated and "_isUzaloCandidateWindow" not in updated:
        updated = updated.replace(legacy_get_mw, _MAIN_DIST_GET_MW_BLOCK, 1)
    updated, _ = _apply_exact_replacements(
        updated, _MAIN_DIST_PAIRS, "app/main-dist/main.js"
    )
    return updated, updated != source


def patch_zcall_binary_setup_timeout(raw: bytes) -> tuple[bytes, bool]:
    """Raise hardcoded CALL_SETUP_TIMEOUT in pinned zcall binary from 15s to 45s."""
    if _ZCALL_SETUP_TIMEOUT_NEW in raw and _ZCALL_SETUP_TIMEOUT_OLD not in raw:
        return raw, False
    count = raw.count(_ZCALL_SETUP_TIMEOUT_OLD)
    if count != 1:
        raise ValueError(
            f"Expected 1 occurrence for zcall CALL_SETUP_TIMEOUT anchor, found {count}"
        )
    return raw.replace(_ZCALL_SETUP_TIMEOUT_OLD, _ZCALL_SETUP_TIMEOUT_NEW, 1), True


def patch_compact_app_js(source: str) -> tuple[str, bool]:
    """Disable unused Linux znotification window and normalize call-v2 p2p ports in compact-app bundle."""
    return _apply_exact_replacements(
        source, _COMPACT_APP_PAIRS, "app/main-dist/compact-app.js"
    )


def patch_preload_render_js(source: str) -> tuple[str, bool]:
    """Expose window.__uzaloAttentionBridge safely across contextIsolation boundaries."""
    if "/* uzalo-attention-bridge */" in source:
        return source, False
    if "zalo-language-main-transport" not in source and "contextBridge" not in source:
        raise ValueError("Unable to locate preload contextBridge anchor in preload-render.js")
    return source + _PRELOAD_ATTENTION_BRIDGE, True


def _atomic_write_chunks(
    target: Path, chunks: Iterable[bytes], mode: int = 0o644
) -> None:
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}-", suffix=".tmp", dir=str(target.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            for chunk in chunks:
                handle.write(chunk)
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _atomic_write_bytes(target: Path, payload: bytes, mode: int = 0o644) -> None:
    _atomic_write_chunks(target, (payload,), mode=mode)


def _collect_leaf_entries(
    node: dict[str, object], prefix: str = ""
) -> list[tuple[str, dict[str, object]]]:
    entries: list[tuple[str, dict[str, object]]] = []
    files = node.get("files")
    if not isinstance(files, dict):
        return entries
    for name, child in files.items():
        if not isinstance(child, dict):
            continue
        rel_path = f"{prefix}/{name}" if prefix else name
        if "files" in child:
            entries.extend(_collect_leaf_entries(child, rel_path))
        else:
            entries.append((rel_path, child))
    return entries


def _update_sha256_integrity(entry: dict[str, object], payload: bytes) -> None:
    integrity = entry.get("integrity")
    if not isinstance(integrity, dict):
        return
    block_size_raw = integrity.get("blockSize")
    block_size = (
        int(block_size_raw)
        if isinstance(block_size_raw, int) and block_size_raw > 0
        else 4 * 1024 * 1024
    )
    integrity["algorithm"] = "SHA256"
    integrity["hash"] = hashlib.sha256(payload).hexdigest()
    if payload:
        integrity["blocks"] = [
            hashlib.sha256(payload[i : i + block_size]).hexdigest()
            for i in range(0, len(payload), block_size)
        ]
    else:
        integrity["blocks"] = [hashlib.sha256(b"").hexdigest()]


def patch_asar_files(
    asar_path: Path,
    transforms: dict[str, Callable[[bytes], tuple[bytes, bool]]],
) -> list[str]:
    """Patch matching files inside an ASAR archive, preserving Pickle framing and SHA-256."""
    raw = asar_path.read_bytes()
    if len(raw) < 16:
        raise ValueError(f"Invalid ASAR header in {asar_path}")

    header_flag, container_size, header_pickle_size, json_len = struct.unpack(
        "<IIII", raw[:16]
    )
    if header_flag != 4 or container_size != header_pickle_size + 4:
        raise ValueError(f"Unexpected ASAR Pickle layout in {asar_path}")

    data_offset = 8 + container_size
    if 16 + json_len > data_offset or data_offset > len(raw):
        raise ValueError(f"Corrupt ASAR header bounds in {asar_path}")

    header = json.loads(raw[16 : 16 + json_len].decode("utf-8"))
    leaf_entries = _collect_leaf_entries(header)

    changed_paths: list[str] = []
    rebuilt_chunks: list[tuple[dict[str, object], bytes, bool]] = []
    for rel_path, entry in leaf_entries:
        if entry.get("unpacked") or "link" in entry or "offset" not in entry:
            continue
        orig_offset = int(str(entry["offset"]))
        orig_size = int(str(entry["size"]))
        start = data_offset + orig_offset
        end = start + orig_size
        if start < data_offset or end > len(raw):
            raise ValueError(f"Out-of-bounds ASAR entry {rel_path} in {asar_path}")
        chunk = raw[start:end]
        file_changed = False
        if rel_path in transforms:
            chunk, file_changed = transforms[rel_path](chunk)
            if file_changed:
                changed_paths.append(rel_path)
        rebuilt_chunks.append((entry, chunk, file_changed))

    if not changed_paths:
        return []

    cursor = 0
    for entry, chunk, file_changed in rebuilt_chunks:
        entry["offset"] = str(cursor)
        entry["size"] = len(chunk)
        if file_changed:
            _update_sha256_integrity(entry, chunk)
        cursor += len(chunk)

    header_json = json.dumps(
        header, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    pad_len = (-len(header_json)) % 4
    padded_json = header_json + (b"\x00" * pad_len)
    new_pickle_size = 4 + len(padded_json)
    new_container_size = new_pickle_size + 4
    prefix = struct.pack(
        "<IIII", 4, new_container_size, new_pickle_size, len(header_json)
    )

    _atomic_write_chunks(
        asar_path,
        [prefix, padded_json, *(chunk for _entry, chunk, _file_changed in rebuilt_chunks)],
    )

    return changed_paths


def _wrap_text_transform(
    func: Callable[[str], tuple[str, bool]],
) -> Callable[[bytes], tuple[bytes, bool]]:
    def _transform(raw_bytes: bytes) -> tuple[bytes, bool]:
        updated, changed = func(raw_bytes.decode("utf-8"))
        return (updated.encode("utf-8") if changed else raw_bytes), changed

    return _transform


def apply_desktop_runtime_patches(appdir: Path = DESKTOP_APPDIR_PATH) -> list[str]:
    """Install uzalo-attention.js and patch extracted Ualo Desktop ASAR/main-dist bundles."""
    patched: list[str] = []

    attention_dst = appdir / "app" / "uzalo-attention.js"
    if _RUNTIME_ATTENTION_SRC.is_file() and (appdir / "app").is_dir():
        src_bytes = _RUNTIME_ATTENTION_SRC.read_bytes()
        dst_bytes = attention_dst.read_bytes() if attention_dst.is_file() else b""
        if dst_bytes != src_bytes:
            _atomic_write_bytes(attention_dst, src_bytes)
            patched.append("app/uzalo-attention.js")

    asar_path = appdir / "resources" / "app.asar"
    if asar_path.is_file():
        patched.extend(
            patch_asar_files(
                asar_path,
                {
                    "build/main.js": _wrap_text_transform(patch_build_main_js),
                    "build/plugins/tray-menu/index.js": _wrap_text_transform(
                        patch_tray_menu_js
                    ),
                    "build/plugins/tray-menu/locale.json": _wrap_text_transform(
                        patch_tray_menu_locale_json
                    ),
                    "build/plugins/launcher-badge/index.js": _wrap_text_transform(
                        patch_launcher_badge_js
                    ),
                    "build/plugins/tray-badge/index.js": _wrap_text_transform(
                        patch_tray_badge_js
                    ),
                    "build/plugins/tray-host/index.js": _wrap_text_transform(
                        patch_tray_host_js
                    ),
                    "build/plugins/zcall/incoming.js": _wrap_text_transform(
                        patch_zcall_incoming_js
                    ),
                    "build/plugins/zcall/window.js": _wrap_text_transform(
                        patch_zcall_window_js
                    ),
                    "build/plugins/zcall/ui/call.js": _wrap_text_transform(
                        patch_zcall_call_js
                    ),
                },
            )
        )

    main_dist_path = appdir / "app" / "main-dist" / "main.js"
    if main_dist_path.is_file():
        updated_main, main_changed = patch_main_dist_js(
            main_dist_path.read_text(encoding="utf-8")
        )
        if main_changed:
            _atomic_write_bytes(main_dist_path, updated_main.encode("utf-8"))
            patched.append("app/main-dist/main.js")

    compact_app_path = appdir / "app" / "main-dist" / "compact-app.js"
    if compact_app_path.is_file():
        updated_compact, compact_changed = patch_compact_app_js(
            compact_app_path.read_text(encoding="utf-8")
        )
        if compact_changed:
            _atomic_write_bytes(compact_app_path, updated_compact.encode("utf-8"))
            patched.append("app/main-dist/compact-app.js")

    preload_path = appdir / "app" / "main-dist" / "preload-render.js"
    if preload_path.is_file():
        updated_preload, preload_changed = patch_preload_render_js(
            preload_path.read_text(encoding="utf-8")
        )
        if preload_changed:
            _atomic_write_bytes(preload_path, updated_preload.encode("utf-8"))
            patched.append("app/main-dist/preload-render.js")

    zcall_bin_path = appdir / "app" / "native" / "zcall" / "zcall"
    if zcall_bin_path.is_file():
        updated_zcall, zcall_changed = patch_zcall_binary_setup_timeout(
            zcall_bin_path.read_bytes()
        )
        if zcall_changed:
            _atomic_write_bytes(zcall_bin_path, updated_zcall, mode=0o755)
            patched.append("app/native/zcall/zcall")

    return patched
