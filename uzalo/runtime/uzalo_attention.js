// @ts-nocheck
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFile, spawn } = require("child_process");

const ATTENTION_MODES = ["active", "calm", "deep_focus"];
const PRIORITY_RANK = {
	critical: 0,
	missed_call: 1,
	vip: 2,
	normal: 3
};
const DEFAULT_ATTENTION = Object.freeze({
	mode: "calm",
	snooze_until: 0,
	active_coalesce_sec: 10,
	active_sound_cooldown_sec: 8,
	calm_coalesce_sec: 15,
	calm_sound_cooldown_sec: 15,
	calm_call_no_focus_steal: true,
	vip_contacts: [],
	urgent_keywords: ["gấp", "khẩn", "urgent", "asap", "gọi ngay"],
	repeat_call_breakthrough: true,
	repeat_call_window_sec: 180,
	digest_enabled: true,
	checkin_times: ["11:30", "15:00", "17:30"],
	last_digest_slot: ""
});
const DISMISSED_TTL_SEC = 24 * 3600;
const MAX_INBOX_ITEMS = 50;
const TELEMETRY_ID_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
const TELEMETRY_KINDS = new Set(["uses", "errors", "timeouts", "aborts", "exposures"]);
const TELEMETRY_MAX_WEEKS = 26;
const MAX_NOTIF_ICON_BYTES = 4 * 1024 * 1024;
const DEFAULT_UALO_VERSION = "v0.1.2";
const SOUND_FILES = [
	"/usr/share/sounds/Yaru/stereo/message-new-instant.oga",
	"/usr/share/sounds/freedesktop/stereo/message-new-instant.oga"
];
const TIME_RE = /^([01]\d|2[0-3]):([0-5]\d)$/;
const AUXILIARY_WINDOW_TITLES = new Set([
	"Shared Worker",
	"SQLite",
	"Zalo App Usage",
	"Kiki Assistant - Authorization"
]);
const PRIMARY_MAIN_PAGE_RE = /\/pc-dist\/(?:index|login|compact-app)\.html(?:[?#]|$)/;
const AUXILIARY_PAGE_RE = /\/pc-dist\/(?:znotification|shared-worker|sqlite|popup-viewer|child)\.html(?:[?#]|$)/;
const ZNOTIFICATION_PAGE_RE = /\/pc-dist\/znotification\.html(?:[?#]|$)/;

function getWindowUrl(w) {
	try {
		if (w && w.webContents && typeof w.webContents.getURL === "function") {
			return String(w.webContents.getURL() || "");
		}
	} catch (_) {}
	return "";
}

function isAuxiliaryWindow(w) {
	if (!w) return true;
	try {
		if (typeof w.isDestroyed === "function" && w.isDestroyed()) return true;
	} catch (_) {
		return true;
	}
	if (w.zcallWindow || w.__uzaloSuppressedNotiWin) return true;
	let title = "";
	try {
		if (typeof w.getTitle === "function") title = String(w.getTitle() || "").trim();
	} catch (_) {}
	if (AUXILIARY_WINDOW_TITLES.has(title)) return true;
	const url = getWindowUrl(w);
	if (url && AUXILIARY_PAGE_RE.test(url)) return true;
	return false;
}

function selectMainWindow(windows, preferredWindow = null) {
	const list = Array.isArray(windows) ? windows : [];
	if (preferredWindow && !isAuxiliaryWindow(preferredWindow)) {
		const prefUrl = getWindowUrl(preferredWindow);
		if (!prefUrl || PRIMARY_MAIN_PAGE_RE.test(prefUrl)) {
			return preferredWindow;
		}
	}
	const primaryByUrl = list.find((w) => !isAuxiliaryWindow(w) && PRIMARY_MAIN_PAGE_RE.test(getWindowUrl(w)));
	if (primaryByUrl) return primaryByUrl;
	if (preferredWindow && !isAuxiliaryWindow(preferredWindow)) {
		return preferredWindow;
	}
	return list.find((w) => !isAuxiliaryWindow(w)) || null;
}

function normalizeMatchText(text) {
	if (!text || typeof text !== "string") return "";
	return text
		.replace(/đ/g, "d")
		.replace(/Đ/g, "D")
		.normalize("NFD")
		.replace(/[\u0300-\u036f]/g, "")
		.toLowerCase()
		.trim()
		.replace(/\s+/g, " ");
}

function clampInt(raw, fallback, minVal, maxVal) {
	if (typeof raw === "boolean" || typeof raw !== "number" || !Number.isFinite(raw)) {
		return fallback;
	}
	return Math.max(minVal, Math.min(maxVal, Math.trunc(raw)));
}

function sanitizeTerms(raw, fallback) {
	if (!Array.isArray(raw)) return fallback.slice();
	const seen = new Set();
	const out = [];
	for (const item of raw) {
		if (typeof item !== "string") continue;
		const cleaned = item.trim().replace(/\s+/g, " ");
		if (!cleaned || cleaned.length > 80) continue;
		const key = cleaned.toLowerCase();
		if (seen.has(key)) continue;
		seen.add(key);
		out.push(cleaned);
		if (out.length >= 50) break;
	}
	return out;
}

function parseCheckinTimes(raw, fallback = DEFAULT_ATTENTION.checkin_times) {
	if (!Array.isArray(raw)) return fallback.slice();
	const seen = new Set();
	const out = [];
	for (const item of raw) {
		if (typeof item !== "string") continue;
		const trimmed = item.trim();
		if (TIME_RE.test(trimmed) && !seen.has(trimmed)) {
			seen.add(trimmed);
			out.push(trimmed);
		}
	}
	if (out.length === 0) return fallback.slice();
	out.sort();
	return out.slice(0, 12);
}

function sanitizeAttention(raw) {
	const src = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
	return {
		mode: ATTENTION_MODES.includes(src.mode) ? src.mode : DEFAULT_ATTENTION.mode,
		snooze_until: clampInt(src.snooze_until, DEFAULT_ATTENTION.snooze_until, 0, 2 ** 32),
		active_coalesce_sec: clampInt(src.active_coalesce_sec, DEFAULT_ATTENTION.active_coalesce_sec, 0, 120),
		active_sound_cooldown_sec: clampInt(src.active_sound_cooldown_sec, DEFAULT_ATTENTION.active_sound_cooldown_sec, 0, 300),
		calm_coalesce_sec: clampInt(src.calm_coalesce_sec, DEFAULT_ATTENTION.calm_coalesce_sec, 0, 300),
		calm_sound_cooldown_sec: clampInt(src.calm_sound_cooldown_sec, DEFAULT_ATTENTION.calm_sound_cooldown_sec, 0, 600),
		calm_call_no_focus_steal: typeof src.calm_call_no_focus_steal === "boolean"
			? src.calm_call_no_focus_steal
			: DEFAULT_ATTENTION.calm_call_no_focus_steal,
		vip_contacts: sanitizeTerms(src.vip_contacts, DEFAULT_ATTENTION.vip_contacts),
		urgent_keywords: sanitizeTerms(src.urgent_keywords, DEFAULT_ATTENTION.urgent_keywords),
		repeat_call_breakthrough: typeof src.repeat_call_breakthrough === "boolean"
			? src.repeat_call_breakthrough
			: DEFAULT_ATTENTION.repeat_call_breakthrough,
		repeat_call_window_sec: clampInt(src.repeat_call_window_sec, DEFAULT_ATTENTION.repeat_call_window_sec, 30, 900),
		digest_enabled: typeof src.digest_enabled === "boolean"
			? src.digest_enabled
			: DEFAULT_ATTENTION.digest_enabled,
		checkin_times: parseCheckinTimes(src.checkin_times, DEFAULT_ATTENTION.checkin_times),
		last_digest_slot: typeof src.last_digest_slot === "string"
			? src.last_digest_slot.trim().slice(0, 32)
			: ""
	};
}

function nextCheckinEpoch(checkinTimes, nowDate = new Date()) {
	const slots = parseCheckinTimes(checkinTimes);
	let bestMs = Infinity;
	for (const hhmm of slots) {
		const [hStr, mStr] = hhmm.split(":");
		const candidate = new Date(nowDate.getTime());
		candidate.setHours(Number(hStr), Number(mStr), 0, 0);
		if (candidate.getTime() <= nowDate.getTime()) {
			candidate.setDate(candidate.getDate() + 1);
		}
		if (candidate.getTime() < bestMs) {
			bestMs = candidate.getTime();
		}
	}
	return Math.floor(bestMs / 1000);
}

function formatClock(epochSec) {
	const d = new Date(epochSec * 1000);
	const hh = String(d.getHours()).padStart(2, "0");
	const mm = String(d.getMinutes()).padStart(2, "0");
	return `${hh}:${mm}`;
}

function isoWeekKeyUtc(date) {
	const d = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
	const day = d.getUTCDay() || 7;
	d.setUTCDate(d.getUTCDate() + 4 - day);
	const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
	const week = Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
	return `${d.getUTCFullYear()}-W${String(week).padStart(2, "0")}`;
}

function atomicWriteJson(filePath, payload) {
	const dir = path.dirname(filePath);
	fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
	try {
		fs.chmodSync(dir, 0o700);
	} catch (_) {}
	const tmpPath = path.join(dir, `.${path.basename(filePath)}.${process.pid}.${Date.now()}.tmp`);
	const serialized = JSON.stringify(payload, null, 2) + "\n";
	try {
		fs.writeFileSync(tmpPath, serialized, { encoding: "utf8", mode: 0o600 });
		fs.chmodSync(tmpPath, 0o600);
		fs.renameSync(tmpPath, filePath);
	} catch (err) {
		try {
			fs.unlinkSync(tmpPath);
		} catch (_) {}
		throw err;
	}
}

function betterPriority(a, b) {
	const ra = Object.prototype.hasOwnProperty.call(PRIORITY_RANK, a) ? PRIORITY_RANK[a] : 99;
	const rb = Object.prototype.hasOwnProperty.call(PRIORITY_RANK, b) ? PRIORITY_RANK[b] : 99;
	return ra <= rb ? a : b;
}

function defaultSoundExecutor(file, args, opts, cb) {
	return execFile(file, args, opts, cb);
}

function parseRegisteredStatusNotifierItems(rawOutput) {
	const text = String(rawOutput || "");
	const items = [];
	const seen = new Set();
	const re = /'([^']+)'/g;
	let match;
	while ((match = re.exec(text)) !== null) {
		const raw = match[1].trim();
		if (!raw || seen.has(raw)) continue;
		seen.add(raw);
		const busName = raw.split("@")[0].split("/")[0].trim();
		if (!busName) continue;
		items.push({ raw, busName });
	}
	return items;
}

function checkProcessTrayRegistered(
	{ pid = process.pid, execFileFn = execFile, platform = process.platform } = {},
	callback
) {
	if (typeof callback !== "function") return;
	if (platform !== "linux") {
		callback({ watcherAvailable: true, registered: true });
		return;
	}

	execFileFn(
		"gdbus",
		[
			"call",
			"--session",
			"--dest",
			"org.kde.StatusNotifierWatcher",
			"--object-path",
			"/StatusNotifierWatcher",
			"--method",
			"org.freedesktop.DBus.Properties.Get",
			"org.kde.StatusNotifierWatcher",
			"RegisteredStatusNotifierItems"
		],
		{ timeout: 2000 },
		(err, stdout, stderr) => {
			if (err) {
				const detail = `${err.message || ""} ${stderr || ""}`;
				const definiteMissing = /ServiceUnknown|NameHasNoOwner|not provided by any \.service|UnknownObject|No such object/i.test(detail);
				if (definiteMissing) {
					callback({ watcherAvailable: false, registered: false });
				} else {
					callback({ watcherAvailable: true, registered: true, transientError: true });
				}
				return;
			}
			const items = parseRegisteredStatusNotifierItems(stdout);
			const wellKnownPrefix = `org.freedesktop.StatusNotifierItem-${pid}-`;
			if (
				items.some(
					(it) => it.raw.startsWith(wellKnownPrefix) || it.busName.startsWith(wellKnownPrefix)
				)
			) {
				callback({ watcherAvailable: true, registered: true });
				return;
			}

			const busNames = Array.from(
				new Set(items.map((it) => it.busName).filter(Boolean))
			).slice(0, 25);
			if (busNames.length === 0) {
				callback({ watcherAvailable: true, registered: false });
				return;
			}

			const targetPid = Number(pid);
			const probeNext = (idx) => {
				if (idx >= busNames.length) {
					callback({ watcherAvailable: true, registered: false });
					return;
				}
				execFileFn(
					"gdbus",
					[
						"call",
						"--session",
						"--dest",
						"org.freedesktop.DBus",
						"--object-path",
						"/org/freedesktop/DBus",
						"--method",
						"org.freedesktop.DBus.GetConnectionUnixProcessID",
						busNames[idx]
					],
					{ timeout: 1500 },
					(pidErr, pidOut) => {
						const match = !pidErr && /uint32\s+(\d+)/.exec(String(pidOut || ""));
						if (match && Number(match[1]) === targetPid) {
							callback({ watcherAvailable: true, registered: true });
							return;
						}
						probeNext(idx + 1);
					}
				);
			};

			probeNext(0);
		}
	);
}

function createAttentionController(options = {}) {
	const homeDir = options.homeDir || os.homedir();
	const settingsPath = options.settingsPath || path.join(homeDir, ".config", "ualo", "settings.json");
	const inboxPath = options.inboxPath || path.join(homeDir, ".local", "share", "ualo", "attention-inbox.json");
	const telemetryPath = options.telemetryPath || (
		options.homeDir
			? path.join(options.homeDir, ".local", "state", "ualo", "telemetry.json")
			: options.inboxPath
				? path.join(path.dirname(options.inboxPath), "telemetry.json")
				: path.join(homeDir, ".local", "state", "ualo", "telemetry.json")
	);
	const explicitVersion = typeof options.version === "string" && options.version
		? options.version
		: String(process.env.UALO_VERSION || "").trim();
	const nowFn = typeof options.nowFn === "function" ? options.nowFn : () => Date.now() / 1000;
	const execFileFn = typeof options.execFileFn === "function" ? options.execFileFn : defaultSoundExecutor;
	const spawnFn = typeof options.spawnFn === "function" ? options.spawnFn : spawn;
	const platform = options.platform || process.platform;
	const targetPid = options.pid || process.pid;
	const powerUnlockDelayMs = clampInt(options.powerUnlockDelayMs, 1500, 0, 10000);

	let cachedSettingsMtime = -1;
	let cachedSettings = {
		close_to_tray: true,
		dark_mode: true,
		focus_mode: false,
		lite_mode: true,
		window_height: 760,
		window_width: 1080,
		zoom_level: 1.0,
		attention: sanitizeAttention(null)
	};
	let lastSoundTs = 0;
	const burstByKey = new Map();
	const callHistory = new Map();

	function readSettings() {
		try {
			const stat = fs.statSync(settingsPath);
			if (stat.mtimeMs !== cachedSettingsMtime) {
				const parsed = JSON.parse(fs.readFileSync(settingsPath, "utf8"));
				if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
					cachedSettings = {
						...cachedSettings,
						...parsed,
						attention: sanitizeAttention(parsed.attention)
					};
				}
				cachedSettingsMtime = stat.mtimeMs;
			}
		} catch (_) {
			cachedSettings = {
				...cachedSettings,
				attention: sanitizeAttention(cachedSettings.attention)
			};
		}
		return cachedSettings;
	}

	function saveAttentionPatch(patch) {
		const root = readSettings();
		const nextAttention = sanitizeAttention({
			...root.attention,
			...patch
		});
		const nextRoot = {
			...root,
			attention: nextAttention
		};
		atomicWriteJson(settingsPath, nextRoot);
		cachedSettings = nextRoot;
		try {
			cachedSettingsMtime = fs.statSync(settingsPath).mtimeMs;
		} catch (_) {}
		return nextAttention;
	}

	function readInbox(nowSec) {
		try {
			const parsed = JSON.parse(fs.readFileSync(inboxPath, "utf8"));
			const rawItems = parsed && Array.isArray(parsed.items) ? parsed.items : [];
			const cleaned = [];
			for (const entry of rawItems) {
				if (!entry || typeof entry.id !== "string" || !entry.id) continue;
				const dismissedAt = clampInt(entry.dismissed_at, 0, 0, 2 ** 32);
				if (dismissedAt > 0 && nowSec - dismissedAt > DISMISSED_TTL_SEC) continue;
				cleaned.push({
					id: entry.id,
					kind: String(entry.kind || "message"),
					priority: String(entry.priority || "normal"),
					sender: String(entry.sender || "Ualo"),
					preview: String(entry.preview || ""),
					count: Math.max(1, clampInt(entry.count, 1, 1, 99999)),
					first_ts: clampInt(entry.first_ts, nowSec, 0, 2 ** 32),
					last_ts: clampInt(entry.last_ts, nowSec, 0, 2 ** 32),
					tag: String(entry.tag || ""),
					reason: String(entry.reason || ""),
					dismissed_at: dismissedAt
				});
			}
			return cleaned.slice(-MAX_INBOX_ITEMS);
		} catch (_) {
			return [];
		}
	}

	function recordInboxEvent({ id, kind, priority, sender, preview, tag, reason }, nowSec) {
		const items = readInbox(nowSec);
		const existing = items.find((it) => it.id === id && it.dismissed_at === 0);
		let target;
		if (existing) {
			existing.count += 1;
			if (preview) existing.preview = String(preview).slice(0, 240);
			if (sender) existing.sender = String(sender);
			existing.last_ts = nowSec;
			const nextPrio = betterPriority(existing.priority, priority);
			if (reason && nextPrio === priority) existing.reason = reason;
			existing.priority = nextPrio;
			target = existing;
		} else {
			target = {
				id,
				kind,
				priority,
				sender: String(sender || "Ualo"),
				preview: String(preview || "").slice(0, 240),
				count: 1,
				first_ts: nowSec,
				last_ts: nowSec,
				tag: String(tag || ""),
				reason: String(reason || ""),
				dismissed_at: 0
			};
			items.push(target);
		}
		if (items.length > MAX_INBOX_ITEMS) {
			items.sort((a, b) => {
				if ((a.dismissed_at === 0) !== (b.dismissed_at === 0)) {
					return a.dismissed_at === 0 ? -1 : 1;
				}
				return b.last_ts - a.last_ts;
			});
			items.length = MAX_INBOX_ITEMS;
		}
		atomicWriteJson(inboxPath, { version: 1, items });
		return target;
	}

	function getPendingItems() {
		const nowSec = Math.floor(nowFn());
		return readInbox(nowSec)
			.filter((it) => it.dismissed_at === 0)
			.sort((a, b) => {
				const pa = Object.prototype.hasOwnProperty.call(PRIORITY_RANK, a.priority) ? PRIORITY_RANK[a.priority] : 99;
				const pb = Object.prototype.hasOwnProperty.call(PRIORITY_RANK, b.priority) ? PRIORITY_RANK[b.priority] : 99;
				if (pa !== pb) return pa - pb;
				return b.last_ts - a.last_ts;
			});
	}

	function effectiveMode(nowSec = nowFn()) {
		const cfg = readSettings().attention;
		if (cfg.snooze_until > nowSec) {
			return { mode: "deep_focus", isSnoozed: true, snoozeUntil: cfg.snooze_until, cfg };
		}
		return { mode: cfg.mode, isSnoozed: false, snoozeUntil: 0, cfg };
	}

	function matchesAny(haystacks, needles) {
		const normH = haystacks.map(normalizeMatchText).filter(Boolean);
		for (const rawNeedle of needles) {
			const normN = normalizeMatchText(rawNeedle);
			if (!normN) continue;
			if (normH.some((h) => h.includes(normN))) return rawNeedle;
		}
		return null;
	}

	function classifyText(sender, body, cfg) {
		const kwHit = matchesAny([sender, body], cfg.urgent_keywords);
		if (kwHit) return { priority: "critical", reason: `Từ khóa khẩn: ${kwHit}` };
		const vipHit = matchesAny([sender], cfg.vip_contacts);
		if (vipHit) return { priority: "vip", reason: `VIP: ${vipHit}` };
		return { priority: "normal", reason: "" };
	}

	function playNotifySound() {
		if (process.platform !== "linux" && !options.allowSoundOnNonLinux) return;
		execFileFn("canberra-gtk-play", ["-i", "message-new-instant"], { timeout: 2e3 }, (err) => {
			if (!err) return;
			const soundFile = SOUND_FILES.find((p) => fs.existsSync(p));
			if (soundFile) execFileFn("pw-play", [soundFile], { timeout: 3e3 }, () => {});
		});
	}

	let NotificationRef = null;
	let BrowserWindowRef = null;
	let nativeImageRef = null;
	let showMainWindowFn = null;
	let getMainWindowFn = null;
	let onTrayMenuChangedFn = null;
	const activeOsNotifs = new Map();

	function dismissInboxItem(itemId) {
		if (!itemId) return false;
		const nowSec = Math.floor(nowFn());
		const items = readInbox(nowSec);
		let changed = false;
		for (const it of items) {
			if (it.id === itemId && it.dismissed_at === 0) {
				it.dismissed_at = nowSec;
				changed = true;
			}
		}
		if (changed) {
			atomicWriteJson(inboxPath, { version: 1, items });
		}
		return changed;
	}

	function findMainWindow() {
		let preferred = null;
		if (typeof getMainWindowFn === "function") {
			try {
				preferred = getMainWindowFn();
			} catch (_) {
				preferred = null;
			}
		}
		const all =
			BrowserWindowRef && typeof BrowserWindowRef.getAllWindows === "function"
				? BrowserWindowRef.getAllWindows()
				: [];
		return selectMainWindow(all, preferred);
	}

	function neutralizeZNotificationWindow(win) {
		if (platform !== "linux" || !win) return false;
		try {
			if (typeof win.isDestroyed === "function" && win.isDestroyed()) return false;
		} catch (_) {
			return false;
		}
		if (!ZNOTIFICATION_PAGE_RE.test(getWindowUrl(win))) return false;
		win.__uzaloSuppressedNotiWin = true;
		win.show = () => {};
		win.showInactive = () => {};
		win.focus = () => {};
		try {
			if (typeof win.isVisible === "function" && win.isVisible() && typeof win.hide === "function") {
				win.hide();
			}
		} catch (_) {}
		return true;
	}

	function focusAndOpenThread(tag) {
		if (typeof showMainWindowFn === "function") {
			try {
				showMainWindowFn();
			} catch (_) {}
		} else if (typeof global.__uzaloFocusMainWindow === "function") {
			try {
				global.__uzaloFocusMainWindow();
			} catch (_) {}
		}
		const mw = findMainWindow();
		if (mw) {
			try {
				if (typeof mw.isMinimized === "function" && mw.isMinimized()) mw.restore();
				if (typeof mw.isVisible === "function" && !mw.isVisible()) mw.show();
				if (typeof mw.focus === "function") mw.focus();
				if (typeof mw.moveTop === "function") mw.moveTop();
			} catch (_) {}
			const cleanTag = typeof tag === "string" ? tag.trim() : "";
			if (cleanTag && !cleanTag.startsWith("call:") && mw.webContents && typeof mw.webContents.send === "function") {
				try {
					mw.webContents.send("noti-click", {
						tag: cleanTag,
						isGroup: cleanTag.startsWith("g")
					});
				} catch (_) {}
			}
		}
	}

	function resolveNotificationIcon(rawIcon) {
		if (rawIcon && typeof rawIcon === "object") {
			if (typeof rawIcon.isEmpty !== "function" || !rawIcon.isEmpty()) {
				return rawIcon;
			}
		}
		if (typeof rawIcon === "string" && rawIcon) {
			if (rawIcon.startsWith("data:image/") && rawIcon.length <= MAX_NOTIF_ICON_BYTES) {
				if (nativeImageRef && typeof nativeImageRef.createFromDataURL === "function") {
					try {
						const img = nativeImageRef.createFromDataURL(rawIcon);
						if (img && (typeof img.isEmpty !== "function" || !img.isEmpty())) {
							return img;
						}
					} catch (_) {}
				}
			} else if (!rawIcon.startsWith("data:") && !rawIcon.startsWith("http://") && !rawIcon.startsWith("https://")) {
				try {
					const st = fs.statSync(rawIcon);
					if (st && st.isFile() && st.size > 0 && st.size <= MAX_NOTIF_ICON_BYTES) {
						return rawIcon;
					}
				} catch (_) {}
			}
		}
		const fallback = path.join(path.dirname(inboxPath), "tray-icons", "ualo-128.png");
		try {
			if (fs.existsSync(fallback)) return fallback;
		} catch (_) {}
		return undefined;
	}

	function showOsNotification({ key, itemId = "", tag = "", title, body = "", icon = null, urgency = "normal", onFallbackClick = null } = {}) {
		if (!NotificationRef || typeof NotificationRef.isSupported !== "function" || !NotificationRef.isSupported()) {
			return false;
		}
		const notifKey = String(key || itemId || tag || title || "ualo");
		if (activeOsNotifs.has(notifKey)) {
			const prev = activeOsNotifs.get(notifKey);
			// Delete before closing so prev's close listener does not dismiss itemId during replacement.
			activeOsNotifs.delete(notifKey);
			try {
				if (prev && typeof prev.close === "function") prev.close();
			} catch (_) {}
		}
		const notif = new NotificationRef({
			title: String(title || "Ualo"),
			body: String(body || ""),
			icon: resolveNotificationIcon(icon),
			silent: true,
			urgency: urgency || "normal"
		});
		activeOsNotifs.set(notifKey, notif);
		notif.on("click", () => {
			if (activeOsNotifs.get(notifKey) === notif) {
				activeOsNotifs.delete(notifKey);
			}
			if (itemId) dismissInboxItem(itemId);
			const cleanTag = typeof tag === "string" ? tag.trim() : "";
			if (cleanTag && !cleanTag.startsWith("call:")) {
				focusAndOpenThread(cleanTag);
			} else {
				focusAndOpenThread("");
				if (typeof onFallbackClick === "function") {
					try {
						onFallbackClick();
					} catch (_) {}
				}
			}
			if (typeof onTrayMenuChangedFn === "function") onTrayMenuChangedFn();
		});
		notif.on("close", () => {
			if (activeOsNotifs.get(notifKey) === notif) {
				activeOsNotifs.delete(notifKey);
				if (itemId) dismissInboxItem(itemId);
				if (typeof onTrayMenuChangedFn === "function") onTrayMenuChangedFn();
			}
		});
		try {
			notif.show();
			return true;
		} catch (_) {
			if (activeOsNotifs.get(notifKey) === notif) {
				activeOsNotifs.delete(notifKey);
			}
			return false;
		}
	}

	function evaluateMessage({ title, body = "", tag = "", silent = false } = {}) {
		const now = nowFn();
		const nowInt = Math.floor(now);
		const sender = String(title || "Ualo").trim() || "Ualo";
		const snippet = String(body || "").trim();
		const cleanTag = String(tag || "").trim();
		const { mode, cfg } = effectiveMode(now);
		const { priority, reason } = classifyText(sender, snippet, cfg);
		const normKey = normalizeMatchText(cleanTag || sender) || "unknown";
		const itemId = `msg:${normKey}`;

		const inboxEntry = recordInboxEvent({
			id: itemId,
			kind: "message",
			priority,
			sender,
			preview: snippet,
			tag: cleanTag,
			reason
		}, nowInt);
		const totalPending = inboxEntry.count;
		const isBreakthrough = priority === "critical" || priority === "vip";
		const prefix = priority === "critical" ? "[Khẩn] " : priority === "vip" ? "[VIP] " : "";
		const suffix = totalPending > 1 ? ` (${totalPending} tin)` : "";
		const displayTitle = `${prefix}${sender}${suffix}`;
		const displayBody = snippet || "Tin nhắn mới";

		if (mode === "deep_focus" && !isBreakthrough) {
			return {
				allowVisual: false,
				allowSound: false,
				allowFlash: false,
				urgent: false,
				urgency: "low",
				priority,
				reason,
				coalescedCount: totalPending,
				itemId,
				tag: cleanTag,
				displayTitle,
				displayBody,
				queuedForDigest: true
			};
		}

		const coalesceSec = mode === "active" ? cfg.active_coalesce_sec : cfg.calm_coalesce_sec;
		const soundCooldownSec = mode === "active" ? cfg.active_sound_cooldown_sec : cfg.calm_sound_cooldown_sec;

		const burst = burstByKey.get(itemId);
		let allowVisual;
		if (!burst || coalesceSec <= 0 || now - burst.visualTs >= coalesceSec) {
			allowVisual = true;
			burstByKey.set(itemId, { visualTs: now, count: 1 });
		} else {
			burst.count += 1;
			allowVisual = priority === "critical";
			if (allowVisual) burst.visualTs = now;
		}

		let allowSound = false;
		if (!silent) {
			if (priority === "critical") {
				allowSound = true;
				lastSoundTs = now;
			} else if ((allowVisual || isBreakthrough) && (soundCooldownSec <= 0 || now - lastSoundTs >= soundCooldownSec)) {
				allowSound = true;
				lastSoundTs = now;
			}
		}

		const allowFlash = mode === "active" ? allowVisual : allowVisual && isBreakthrough;
		const urgency = priority === "critical" ? "critical" : allowVisual ? "normal" : "low";

		return {
			allowVisual,
			allowSound,
			allowFlash,
			urgent: priority === "critical",
			urgency,
			priority,
			reason,
			coalescedCount: totalPending,
			itemId,
			tag: cleanTag,
			displayTitle,
			displayBody,
			queuedForDigest: false
		};
	}

	function evaluateIncomingCall(state = {}, opts = {}) {
		const now = nowFn();
		const { mode, cfg } = effectiveMode(now);
		const caller = String((state && state.name) || "");
		const inviter = String((state && state.inviter) || "");
		const callerKey = normalizeMatchText(caller || inviter) || "unknown";
		const windowSec = Math.max(30, cfg.repeat_call_window_sec);
		const isRecheck = Boolean(opts && opts.recheck);
		const prevCallerKey = isRecheck && typeof opts.prevCallerKey === "string" ? opts.prevCallerKey : "";

		let priorCount = 0;
		if (isRecheck && prevCallerKey && callerKey === prevCallerKey) {
			const existing = (callHistory.get(callerKey) || []).filter((ts) => now - ts <= windowSec);
			priorCount = Math.max(0, existing.length - 1);
			callHistory.set(callerKey, existing);
		} else {
			if (isRecheck && prevCallerKey && prevCallerKey !== callerKey && callerKey !== "unknown") {
				const prevHist = callHistory.get(prevCallerKey);
				if (prevHist && prevHist.length > 0) {
					prevHist.pop();
					if (prevHist.length === 0) callHistory.delete(prevCallerKey);
				}
			}
			const history = (callHistory.get(callerKey) || []).filter((ts) => now - ts <= windowSec);
			priorCount = history.length;
			if (!isRecheck || callerKey !== "unknown") {
				history.push(now);
				callHistory.set(callerKey, history);
			}
		}

		const isRepeat = Boolean(cfg.repeat_call_breakthrough && callerKey !== "unknown" && priorCount >= 1);
		const vipHit = matchesAny([caller, inviter], cfg.vip_contacts);

		let priority = "normal";
		let reason = "";
		if (isRepeat) {
			priority = "critical";
			reason = "Gọi lặp lại khẩn";
		} else if (vipHit) {
			priority = "vip";
			reason = `VIP: ${vipHit}`;
		}

		if (mode === "active") {
			return { action: "active", priority, reason, isRepeatBreakthrough: isRepeat, callerKey };
		}
		if (mode === "calm") {
			return {
				action: cfg.calm_call_no_focus_steal ? "calm" : "active",
				priority,
				reason,
				isRepeatBreakthrough: isRepeat,
				callerKey
			};
		}
		if (vipHit || isRepeat) {
			return {
				action: cfg.calm_call_no_focus_steal ? "calm" : "active",
				priority,
				reason,
				isRepeatBreakthrough: isRepeat,
				callerKey
			};
		}
		return {
			action: "silent",
			priority,
			reason: "Đã lưu vào Tóm tắt giờ nghỉ",
			isRepeatBreakthrough: false,
			callerKey
		};
	}

	function evaluateMissedCall(state = {}) {
		const now = nowFn();
		const nowInt = Math.floor(now);
		const { mode, cfg } = effectiveMode(now);
		const caller = String((state && state.name) || (state && state.inviter) || "Ai đó").trim() || "Ai đó";
		const inviter = String((state && state.inviter) || "");
		const peerTag = String((state && (state.peerUid || state.uid || state.userId)) || "").trim();
		const isVideo = Boolean(state && state.video);
		const callerKey = normalizeMatchText(caller) || "unknown";
		const itemId = `call:${callerKey}`;
		const vipHit = matchesAny([caller, inviter], cfg.vip_contacts);
		const reason = `Cuộc gọi ${isVideo ? "video " : ""}nhỡ` + (vipHit ? ` · VIP: ${vipHit}` : "");

		const inboxEntry = recordInboxEvent({
			id: itemId,
			kind: "missed_call",
			priority: "missed_call",
			sender: caller,
			preview: reason,
			tag: peerTag || itemId,
			reason
		}, nowInt);
		const count = inboxEntry.count;
		const prefix = vipHit ? "[VIP] " : "";
		const suffix = count > 1 ? ` (${count} lần)` : "";
		const displayTitle = `${prefix}Cuộc gọi nhỡ — ${caller}${suffix}`;

		if (mode === "deep_focus" && !vipHit) {
			return {
				allowVisual: false,
				allowSound: false,
				allowFlash: false,
				urgency: "low",
				priority: "missed_call",
				itemId,
				peerTag,
				count,
				displayTitle,
				displayBody: reason,
				reason
			};
		}
		if (mode === "active") {
			return {
				allowVisual: true,
				allowSound: true,
				allowFlash: true,
				urgency: "normal",
				priority: "missed_call",
				itemId,
				peerTag,
				count,
				displayTitle,
				displayBody: reason,
				reason
			};
		}
		return {
			allowVisual: true,
			allowSound: Boolean(vipHit),
			allowFlash: Boolean(vipHit),
			urgency: "normal",
			priority: "missed_call",
			itemId,
			peerTag,
			count,
			displayTitle,
			displayBody: reason,
			reason
		};
	}

	function recordTelemetry(featureId, kind = "uses") {
		if (process.env.APP_NO_TELEMETRY === "1" || !TELEMETRY_KINDS.has(kind) || !TELEMETRY_ID_RE.test(String(featureId || ""))) {
			return false;
		}
		try {
			const nowDate = new Date(Math.floor(nowFn() * 1000));
			const wkKey = isoWeekKeyUtc(nowDate);
			const ts = nowDate.toISOString();
			let raw = {};
			try {
				if (fs.existsSync(telemetryPath)) {
					const parsed = JSON.parse(fs.readFileSync(telemetryPath, "utf8"));
					if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) raw = parsed;
				}
			} catch (_) {
				raw = {};
			}
			const weeks = raw.weeks && typeof raw.weeks === "object" && !Array.isArray(raw.weeks) ? raw.weeks : {};
			const wk = weeks[wkKey] && typeof weeks[wkKey] === "object" && !Array.isArray(weeks[wkKey]) ? weeks[wkKey] : {};
			const feats = wk.features && typeof wk.features === "object" && !Array.isArray(wk.features) ? wk.features : {};
			const rec = feats[featureId] && typeof feats[featureId] === "object" && !Array.isArray(feats[featureId])
				? feats[featureId]
				: { uses: 0, errors: 0, timeouts: 0, aborts: 0 };
			const prev = typeof rec[kind] === "number" && Number.isFinite(rec[kind]) ? Math.trunc(rec[kind]) : 0;
			rec[kind] = prev + 1;
			rec.distinct_users = 1;
			rec.last_used_at = ts;
			const effVersion = explicitVersion || (typeof wk.version === "string" && wk.version ? wk.version : DEFAULT_UALO_VERSION);
			feats[featureId] = rec;
			weeks[wkKey] = { version: effVersion, active_users: 1, features: feats };
			const sortedWks = Object.keys(weeks).sort();
			for (const oldKey of sortedWks.slice(0, Math.max(0, sortedWks.length - TELEMETRY_MAX_WEEKS))) {
				delete weeks[oldKey];
			}
			atomicWriteJson(telemetryPath, {
				schema: "dragon.telemetry.v1",
				repo: "ualo",
				source: "local_counters",
				updated_at: ts,
				weeks
			});
			return true;
		} catch (_) {
			return false;
		}
	}

	function handleMessageNotification({ title, body = "", tag = "", icon = null, silent = false, onNativeClick = null } = {}) {
		const decision = evaluateMessage({ title, body, tag, silent });
		recordTelemetry("notifications", "uses");
		const cleanTag = String(tag || "").trim();
		const handledInMain = showOsNotification({
			key: cleanTag || decision.itemId,
			itemId: decision.itemId,
			tag: cleanTag,
			title: decision.displayTitle,
			body: decision.displayBody,
			icon,
			urgency: decision.urgency,
			onFallbackClick: onNativeClick
		});
		if (decision.allowSound) playNotifySound();
		if (decision.allowFlash && typeof global.__uzaloFlashMainWindow === "function") {
			global.__uzaloFlashMainWindow();
		}
		if (typeof onTrayMenuChangedFn === "function") onTrayMenuChangedFn();
		return { ...decision, handledInMain };
	}

	function handleV2Notification(opts = {}) {
		return handleMessageNotification(opts);
	}

	function handleMissedCallNotification({ state = {}, locale = "vi", icon = null } = {}) {
		const decision = evaluateMissedCall(state);
		recordTelemetry("notifications", "uses");
		const caller = String((state && state.name) || (state && state.inviter) || (locale === "en" ? "Someone" : "Ai đó")).trim();
		const isVideo = Boolean(state && state.video);
		const title = locale === "en"
			? `${decision.priority === "vip" ? "[VIP] " : ""}Missed call — ${caller}${decision.count > 1 ? ` (${decision.count}x)` : ""}`
			: decision.displayTitle;
		const body = locale === "en"
			? `You missed a ${isVideo ? "video " : ""}call on Ualo · Click to open`
			: `${decision.displayBody} · Nhấn để mở`;
		const handledInMain = showOsNotification({
			key: decision.itemId,
			itemId: decision.itemId,
			tag: decision.peerTag || "",
			title,
			body,
			icon,
			urgency: decision.urgency
		});
		if (decision.allowSound) playNotifySound();
		if (decision.allowFlash && typeof global.__uzaloFlashMainWindow === "function") {
			global.__uzaloFlashMainWindow();
		}
		if (typeof onTrayMenuChangedFn === "function") onTrayMenuChangedFn();
		return { ...decision, handledInMain };
	}

	function checkDueDigest(nowDate = new Date()) {
		const cfg = readSettings().attention;
		if (!cfg.digest_enabled) return null;
		const hh = String(nowDate.getHours()).padStart(2, "0");
		const mm = String(nowDate.getMinutes()).padStart(2, "0");
		const hhmm = `${hh}:${mm}`;
		if (!cfg.checkin_times.includes(hhmm)) return null;

		const yyyy = nowDate.getFullYear();
		const mon = String(nowDate.getMonth() + 1).padStart(2, "0");
		const day = String(nowDate.getDate()).padStart(2, "0");
		const slot = `${yyyy}-${mon}-${day} ${hhmm}`;
		if (cfg.last_digest_slot === slot) return null;

		const pending = getPendingItems();
		if (pending.length === 0) return null;

		saveAttentionPatch({ last_digest_slot: slot });
		recordTelemetry("break_time_digest", "uses");
		const vipCount = pending.filter((it) => it.priority === "vip" || it.priority === "critical").length;
		const missedCount = pending.filter((it) => it.kind === "missed_call").length;
		const topNames = pending.slice(0, 3).map((it) => it.sender).filter(Boolean).join(", ");
		const parts = [`${pending.length} tương tác đang chờ`];
		if (missedCount) parts.push(`${missedCount} cuộc gọi nhỡ`);
		if (vipCount) parts.push(`${vipCount} VIP/Khẩn`);
		let body = parts.join(" · ");
		if (topNames) body += ` (${topNames}). Nhấn để mở Ualo.`;
		return {
			slot,
			title: `Ualo — Tóm tắt giờ nghỉ (${hhmm})`,
			body,
			pendingCount: pending.length,
			vipCount,
			missedCount
		};
	}

	function setMode(mode) {
		if (!ATTENTION_MODES.includes(mode)) throw new Error(`Invalid attention mode: ${mode}`);
		return saveAttentionPatch({ mode, snooze_until: 0 });
	}

	function snoozeMinutes(mins) {
		const target = mins > 0 ? Math.floor(nowFn()) + Math.trunc(mins * 60) : 0;
		return saveAttentionPatch({ snooze_until: target });
	}

	function snoozeUntilNextCheckin(nowDate = new Date()) {
		const cfg = readSettings().attention;
		const target = nextCheckinEpoch(cfg.checkin_times, nowDate);
		return saveAttentionPatch({ snooze_until: target });
	}

	function buildCleanChildEnv() {
		const env = { ...process.env };
		delete env.LD_LIBRARY_PATH;
		delete env.GSETTINGS_SCHEMA_DIR;
		delete env.APPDIR;
		delete env.APPIMAGE;
		return env;
	}

	function resolveUzaloBin() {
		const candidate = path.join(homeDir, ".local", "bin", "ualo");
		if (fs.existsSync(candidate)) return candidate;
		return "ualo";
	}

	function spawnUzaloUi(flag) {
		try {
			const bin = resolveUzaloBin();
			const child = spawnFn(bin, [flag], {
				detached: true,
				stdio: "ignore",
				env: buildCleanChildEnv()
			});
			if (child && typeof child.unref === "function") child.unref();
		} catch (_) {}
	}

	function getTrayMenuItems({ onChanged } = {}) {
		const { mode, isSnoozed, snoozeUntil } = effectiveMode();
		const refresh = () => {
			if (typeof onChanged === "function") onChanged();
		};
		const snoozeSubmenu = [
			{
				label: "30 phút",
				click: () => {
					snoozeMinutes(30);
					refresh();
				}
			},
			{
				label: "1 giờ",
				click: () => {
					snoozeMinutes(60);
					refresh();
				}
			},
			{
				label: "Đến giờ nghỉ kế tiếp",
				click: () => {
					snoozeUntilNextCheckin();
					refresh();
				}
			}
		];
		if (isSnoozed) {
			snoozeSubmenu.push({ type: "separator" });
			snoozeSubmenu.push({
				label: `Hủy tạm yên lặng (đến ${formatClock(snoozeUntil)})`,
				click: () => {
					snoozeMinutes(0);
					refresh();
				}
			});
		}

		return [
			{
				label: "⚡ Tương tác nhanh (Active)",
				type: "radio",
				checked: !isSnoozed && mode === "active",
				click: () => {
					setMode("active");
					refresh();
				}
			},
			{
				label: "🌿 Cân bằng (Calm)",
				type: "radio",
				checked: !isSnoozed && mode === "calm",
				click: () => {
					setMode("calm");
					refresh();
				}
			},
			{
				label: "🔕 Tập trung sâu (Deep Focus)",
				type: "radio",
				checked: !isSnoozed && mode === "deep_focus",
				click: () => {
					setMode("deep_focus");
					refresh();
				}
			},
			{
				label: isSnoozed ? `⏱ Tạm yên lặng (đến ${formatClock(snoozeUntil)})` : "⏱ Tạm yên lặng...",
				submenu: snoozeSubmenu
			},
			{
				label: "⚙ Cài đặt Tập trung · Thông báo...",
				click: () => spawnUzaloUi("--settings")
			}
		];
	}

	function buildRendererGuardScript() {
		return `(() => {
  if (window.__uzaloAttentionGuardInstalled) return;
  window.__uzaloAttentionGuardInstalled = true;
  let lastV1SoundReqAt = 0;
  if (typeof HTMLAudioElement === "function" && HTMLAudioElement.prototype && typeof HTMLAudioElement.prototype.play === "function") {
    const origPlay = HTMLAudioElement.prototype.play;
    HTMLAudioElement.prototype.play = function () {
      try {
        const src = String((this && this.src) || "");
        if (src.includes("noti.mp3")) {
          lastV1SoundReqAt = Date.now();
          return Promise.resolve();
        }
      } catch (_) {}
      return origPlay.apply(this, arguments);
    };
  }
  if (typeof window.Notification === "function") {
    const NativeNotif = window.Notification;
    const StubNotif = function (title, options) {
      this.title = String(title || "");
      this.body = options && options.body ? String(options.body) : "";
      this.tag = options && options.tag ? String(options.tag) : "";
      this.silent = true;
    };
    StubNotif.prototype.close = function () {};
    StubNotif.prototype.addEventListener = function () {};
    StubNotif.prototype.removeEventListener = function () {};
    StubNotif.prototype.dispatchEvent = function () { return false; };

    const WrappedNotif = function (title, options) {
      const opts = options && typeof options === "object" ? options : {};
      const soundRequested = opts.silent === false || (Date.now() - lastV1SoundReqAt < 500);
      lastV1SoundReqAt = 0;
      const bridge = window.__uzaloAttentionBridge;
      let decision = null;
      if (bridge && typeof bridge.evaluateV1Notification === "function") {
        try {
          decision = bridge.evaluateV1Notification({
            title: String(title || "Ualo"),
            body: opts.body ? String(opts.body) : "",
            tag: opts.tag ? String(opts.tag) : "",
            icon: typeof opts.icon === "string" ? opts.icon : "",
            silent: !soundRequested
          });
        } catch (_) {}
      }
      if (decision && (decision.handledInMain || !decision.allowVisual)) {
        return new StubNotif(title, opts);
      }
      const nextTitle = decision && decision.displayTitle ? decision.displayTitle : title;
      const nextOpts = decision
        ? { ...opts, body: decision.displayBody || opts.body || "", silent: true }
        : opts;
      return new NativeNotif(nextTitle, nextOpts);
    };
    WrappedNotif.prototype = NativeNotif.prototype;
    try {
      Object.defineProperty(WrappedNotif, "permission", {
        get: () => NativeNotif.permission
      });
    } catch (_) {
      WrappedNotif.permission = NativeNotif.permission;
    }
    if (typeof NativeNotif.requestPermission === "function") {
      WrappedNotif.requestPermission = NativeNotif.requestPermission.bind(NativeNotif);
    }
    window.Notification = WrappedNotif;
  }
})();`;
	}

	function attachRendererGuard(win) {
		if (!win || !win.webContents) return;
		neutralizeZNotificationWindow(win);
		const guardCode = buildRendererGuardScript();
		const MAIN_PAGE_RE = /\/pc-dist\/(?:index|compact-app)\.html(?:[?#]|$)/;
		const injectIfMain = () => {
			try {
				if (win.isDestroyed()) return;
				if (neutralizeZNotificationWindow(win)) return;
				const url = win.webContents.getURL();
				if (!MAIN_PAGE_RE.test(url)) return;
				win.webContents.executeJavaScript(guardCode, true).catch(() => {});
			} catch (_) {}
		};
		if (typeof win.webContents.on === "function") {
			win.webContents.on("did-start-navigation", () => {
				neutralizeZNotificationWindow(win);
			});
			win.webContents.on("dom-ready", injectIfMain);
		}
	}

	function register({ app, ipcMain, BrowserWindow, powerMonitor, Notification, nativeImage, onTrayMenuChanged, rebuildTray, showMainWindow, getMainWindow } = {}) {
		global.__uzaloAttention = api;
		NotificationRef = Notification || null;
		BrowserWindowRef = BrowserWindow || null;
		nativeImageRef = nativeImage || null;
		showMainWindowFn = typeof showMainWindow === "function" ? showMainWindow : null;
		getMainWindowFn = typeof getMainWindow === "function" ? getMainWindow : null;
		onTrayMenuChangedFn = typeof onTrayMenuChanged === "function" ? onTrayMenuChanged : null;
		let lastDigestCheckKey = "";
		let lastMenuSig = "";
		let trayCheckInFlight = false;
		let lastRebuildAt = 0;
		let consecutiveFailedRebuilds = 0;
		let trayCheckTick = 0;
		let pendingUnlockTimer = null;
		let watcherWasUnavailable = false;
		let watcherUnavailableTicks = 0;
		const REBUILD_COOLDOWN_MS = 30000;
		const BACKOFF_COOLDOWN_MS = 300000;

		function verifyAndHealTray(reason, forceRebuild = false) {
			if (platform !== "linux" || typeof rebuildTray !== "function") return;
			if (trayCheckInFlight) return;
			const cooldown = consecutiveFailedRebuilds >= 5 ? BACKOFF_COOLDOWN_MS : REBUILD_COOLDOWN_MS;
			const nowMs = nowFn() * 1000;
			if (!forceRebuild && !watcherWasUnavailable && lastRebuildAt > 0 && nowMs - lastRebuildAt < cooldown) {
				return;
			}
			trayCheckInFlight = true;
			checkProcessTrayRegistered(
				{ pid: targetPid, execFileFn, platform },
				({ watcherAvailable, registered, transientError }) => {
					trayCheckInFlight = false;
					if (transientError) {
						return;
					}
					if (!watcherAvailable) {
						watcherWasUnavailable = true;
						watcherUnavailableTicks += 1;
						consecutiveFailedRebuilds = 0;
						return;
					}
					const watcherRestored = watcherWasUnavailable;
					watcherWasUnavailable = false;
					watcherUnavailableTicks = 0;
					if (registered && !forceRebuild && !watcherRestored) {
						consecutiveFailedRebuilds = 0;
						return;
					}
					const curMs = nowFn() * 1000;
					if (!forceRebuild && !watcherRestored && lastRebuildAt > 0 && curMs - lastRebuildAt < cooldown) {
						return;
					}
					lastRebuildAt = curMs;
					const effectiveReason = watcherRestored && !forceRebuild ? "watcher-restored" : reason;
					let ok = false;
					try {
						ok = Boolean(rebuildTray(effectiveReason));
					} catch (_) {
						ok = false;
					}
					recordTelemetry("tray_recovery", ok ? "uses" : "errors");
					if (ok) {
						consecutiveFailedRebuilds = watcherRestored ? 0 : consecutiveFailedRebuilds + 1;
					}
				}
			);
		}

		function schedulePowerRecovery(reason) {
			if (platform !== "linux" || typeof rebuildTray !== "function") return;
			if (pendingUnlockTimer) {
				clearTimeout(pendingUnlockTimer);
				pendingUnlockTimer = null;
			}
			pendingUnlockTimer = setTimeout(() => {
				pendingUnlockTimer = null;
				verifyAndHealTray(reason, true);
			}, powerUnlockDelayMs);
			if (pendingUnlockTimer && typeof pendingUnlockTimer.unref === "function") {
				pendingUnlockTimer.unref();
			}
		}

		if (ipcMain && typeof ipcMain.on === "function") {
			ipcMain.on("uzalo-attention:v1-notify", (event, payload) => {
				try {
					const raw = payload && typeof payload === "object" && !Array.isArray(payload) ? payload : {};
					const rawIcon = typeof raw.icon === "string" ? raw.icon : "";
					const safeIcon = rawIcon.startsWith("data:image/") && rawIcon.length <= MAX_NOTIF_ICON_BYTES ? rawIcon : null;
					event.returnValue = handleMessageNotification({
						title: typeof raw.title === "string" ? raw.title : "",
						body: typeof raw.body === "string" ? raw.body : "",
						tag: typeof raw.tag === "string" ? raw.tag : "",
						icon: safeIcon,
						silent: Boolean(raw.silent)
					});
				} catch (_) {
					event.returnValue = null;
				}
			});
		}

		if (app && typeof app.on === "function") {
			app.on("browser-window-created", (_evt, win) => {
				attachRendererGuard(win);
			});
			app.on("before-quit", () => {
				recordTelemetry("app_quit", "uses");
			});
		}
		if (BrowserWindow && typeof BrowserWindow.getAllWindows === "function") {
			for (const win of BrowserWindow.getAllWindows()) {
				attachRendererGuard(win);
			}
		}
		if (powerMonitor && typeof powerMonitor.on === "function") {
			powerMonitor.on("unlock-screen", () => schedulePowerRecovery("unlock-screen"));
			powerMonitor.on("resume", () => schedulePowerRecovery("resume"));
		}

		const timer = setInterval(() => {
			try {
				const { mode, isSnoozed, snoozeUntil } = effectiveMode();
				const sig = `${mode}:${isSnoozed}:${snoozeUntil}`;
				if (sig !== lastMenuSig) {
					lastMenuSig = sig;
					if (typeof onTrayMenuChanged === "function") onTrayMenuChanged();
				}
				trayCheckTick += 1;
				const shouldPollTray = watcherWasUnavailable
					? (watcherUnavailableTicks < 6 || trayCheckTick % 6 === 0)
					: trayCheckTick % 2 === 0;
				if (shouldPollTray) {
					verifyAndHealTray("dbus-missing", false);
				}
				const nowDate = new Date();
				const minuteKey = `${nowDate.getFullYear()}-${nowDate.getMonth()}-${nowDate.getDate()} ${nowDate.getHours()}:${nowDate.getMinutes()}`;
				if (minuteKey !== lastDigestCheckKey) {
					lastDigestCheckKey = minuteKey;
					const digest = checkDueDigest(nowDate);
					if (digest && Notification && Notification.isSupported()) {
						const iconCandidate = path.join(path.dirname(inboxPath), "tray-icons", "ualo-128.png");
						const notif = new Notification({
							title: digest.title,
							body: digest.body,
							icon: fs.existsSync(iconCandidate) ? iconCandidate : undefined,
							urgency: "normal",
							silent: true
						});
						notif.on("click", () => {
							const pending = getPendingItems();
							if (pending.length === 1 && pending[0].tag && !pending[0].tag.startsWith("call:")) {
								focusAndOpenThread(pending[0].tag);
							} else {
								focusAndOpenThread("");
							}
						});
						notif.show();
					}
				}
			} catch (_) {}
		}, 5000);
		if (typeof timer.unref === "function") timer.unref();
		return { verifyAndHealTray };
	}

	const api = {
		register,
		readSettings,
		getPendingItems,
		effectiveMode,
		evaluateMessage,
		evaluateIncomingCall,
		evaluateMissedCall,
		dismissInboxItem,
		findMainWindow,
		focusAndOpenThread,
		handleMessageNotification,
		handleV2Notification,
		handleMissedCallNotification,
		playNotifySound,
		recordTelemetry,
		checkDueDigest,
		setMode,
		snoozeMinutes,
		snoozeUntilNextCheckin,
		spawnUzaloUi,
		getTrayMenuItems
	};

	return api;
}

const defaultController = createAttentionController();

module.exports = {
	...defaultController,
	ATTENTION_MODES,
	DEFAULT_ATTENTION,
	normalizeMatchText,
	parseCheckinTimes,
	sanitizeAttention,
	nextCheckinEpoch,
	parseRegisteredStatusNotifierItems,
	checkProcessTrayRegistered,
	isAuxiliaryWindow,
	selectMainWindow,
	createAttentionController
};
