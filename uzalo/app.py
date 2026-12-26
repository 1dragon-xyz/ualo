"""Main GTK 3 + WebKit2GTK 4.1 application, system tray, and CLI entry points."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from uzalo import __version__
from uzalo.config import (
    APP_ID,
    APP_NAME,
    ATTENTION_MODES,
    CACHE_DIR,
    CONFIG_DIR,
    DATA_DIR,
    DESKTOP_APPDIR_PATH,
    DESKTOP_APPIMAGE_PATH,
    DESKTOP_APPRUN_PATH,
    PRG_NAME,
    ZALO_URL,
    SettingsStore,
    ensure_app_dirs,
    get_downloads_dir,
    is_allowed_zalo_host,
    is_safe_external_url,
    parse_unread_count,
    resolve_unique_download_path,
)
from uzalo.telemetry import record_feature_event


def _configure_env_before_webkit(self_test: bool = False) -> None:
    """Apply WebKit2GTK environment flags before importing Gdk/WebKit2."""
    if self_test:
        os.environ["WEBKIT_DISABLE_DMABUF_RENDERER"] = "1"
        os.environ["WEBKIT_DISABLE_COMPOSITING_MODE"] = "1"
    elif (
        os.environ.get("UZALO_ENABLE_DMABUF") != "1"
        and os.environ.get("ZALO_LITE_ENABLE_DMABUF") != "1"
    ):
        # Avoid NVIDIA + Wayland EGL/DMABUF context failures while keeping compositing active
        os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")


def _spawn_detached(
    cmd: list[str], extra_env: dict[str, str] | None = None
) -> None:
    """Spawn a GUI process isolated via systemd-run --user, falling back to Popen."""
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    systemd_run = shutil.which("systemd-run")
    if systemd_run:
        setenv_args = [f"--setenv={k}={v}" for k, v in (extra_env or {}).items()]
        # Escape `$` as `$$` so systemd-run service mode does not expand `${VAR}` in URIs.
        escaped_cmd = [arg.replace("$", "$$") for arg in cmd]
        launch_cmd = [
            systemd_run,
            "--user",
            "--no-block",
            "--collect",
            *setenv_args,
            "--",
            *escaped_cmd,
        ]
        try:
            proc = subprocess.run(
                launch_cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0:
                return
        except (OSError, subprocess.SubprocessError):
            pass
    subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        env=env,
    )


def _decide_web_navigation_action(uri: str, *, is_user_gesture: bool) -> str:
    """Classify WebKit2GTK navigation URIs into desktop_uri, allow, open_external, or block."""
    if not uri or not isinstance(uri, str):
        return "block"
    cleaned = uri.strip()
    if cleaned.lower().startswith("zalo://"):
        return "desktop_uri"
    if is_allowed_zalo_host(cleaned):
        return "allow"
    return "open_external" if is_user_gesture else "block"


_SOUND_LOCK = threading.Lock()
_LAST_NOTIFY_SOUND_AT = 0.0
_FALLBACK_SOUND_PATHS = (
    "/usr/share/sounds/Yaru/stereo/message-new-instant.oga",
    "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga",
)


def _play_linux_notification_sound(min_interval: float = 0.6) -> None:
    """Play a non-blocking desktop message cue on Linux, throttled against bursts."""
    global _LAST_NOTIFY_SOUND_AT
    now = time.monotonic()
    with _SOUND_LOCK:
        if now - _LAST_NOTIFY_SOUND_AT < min_interval:
            return
        _LAST_NOTIFY_SOUND_AT = now

    canberra = shutil.which("canberra-gtk-play")
    pw_play = shutil.which("pw-play")
    fallback_file = next(
        (path for path in _FALLBACK_SOUND_PATHS if os.path.isfile(path)), None
    )
    if not canberra and not (pw_play and fallback_file):
        return

    def _runner() -> None:
        if canberra:
            try:
                proc = subprocess.run(
                    [canberra, "-i", "message-new-instant"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=2,
                    check=False,
                )
                if proc.returncode == 0:
                    return
            except Exception:
                pass
        if pw_play and fallback_file:
            try:
                subprocess.run(
                    [pw_play, fallback_file],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    check=False,
                )
            except Exception:
                pass

    threading.Thread(target=_runner, daemon=True).start()


_BADGE_TELEMETRY_SENT = False


def _publish_unity_badge(count: int, *, wait: bool = False) -> None:
    """Emit com.canonical.Unity.LauncherEntry.Update for uzalo.desktop on D-Bus."""
    global _BADGE_TELEMETRY_SENT
    gdbus = shutil.which("gdbus")
    if not gdbus:
        return
    normalized = max(0, min(9999, int(count)))
    if normalized > 0 and not _BADGE_TELEMETRY_SENT:
        _BADGE_TELEMETRY_SENT = True
        record_feature_event("launcher_badge_sync")
    visible = "true" if normalized > 0 else "false"
    payload = f"{{ 'count': <int64 {normalized}>, 'count-visible': <{visible}> }}"
    cmd = [
        gdbus,
        "emit",
        "--session",
        "--object-path",
        "/com/canonical/Unity/LauncherEntry",
        "--signal",
        "com.canonical.Unity.LauncherEntry.Update",
        f"application://{PRG_NAME}.desktop",
        payload,
    ]

    def _emit() -> None:
        try:
            subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=1,
                check=False,
            )
        except Exception:
            pass

    if wait:
        _emit()
    else:
        threading.Thread(target=_emit, daemon=True).start()


def _resolve_desktop_launch() -> tuple[Path, dict[str, str]] | None:
    """Resolve the extracted Ualo-branded AppDir launcher or fallback AppImage."""
    desktop_env = {
        "ZALO_DESKTOP_FILE": f"{PRG_NAME}.desktop",
        "CHROME_DESKTOP": f"{PRG_NAME}.desktop",
        "UALO_VERSION": f"v{__version__}",
    }
    if DESKTOP_APPRUN_PATH.is_file() and os.access(DESKTOP_APPRUN_PATH, os.X_OK):
        return (
            DESKTOP_APPRUN_PATH,
            {"APPDIR": str(DESKTOP_APPDIR_PATH), **desktop_env},
        )
    if DESKTOP_APPIMAGE_PATH.is_file() and os.access(DESKTOP_APPIMAGE_PATH, os.X_OK):
        return (DESKTOP_APPIMAGE_PATH, desktop_env)
    return None


def _launch_desktop_mode(
    minimized: bool = False,
    detach: bool = False,
    extra_args: list[str] | None = None,
) -> int:
    """Launch the call-enabled Ualo Desktop Linux engine."""
    resolved = _resolve_desktop_launch()
    if resolved is None:
        record_feature_event("desktop_launch", kind="errors")
        print(
            "Không tìm thấy bộ gọi điện Ualo Desktop. Hãy chạy ./install.sh trong thư mục mã nguồn để tải về.",
            file=sys.stderr,
        )
        return 1

    record_feature_event("desktop_launch")
    exe_path, extra_env = resolved
    cmd = [str(exe_path), "--no-sandbox"]
    if minimized:
        cmd.append("--hidden")
    if extra_args:
        cmd.extend(extra_args)

    if detach:
        _spawn_detached(cmd, extra_env=extra_env)
        return 0
    env = os.environ.copy()
    env.update(extra_env)
    os.execvpe(cmd[0], cmd, env)
    return 0


def _launch_chrome_mode(detach: bool = False) -> int:
    """Launch an isolated minimalist Google Chrome --app window for chat.zalo.me."""
    chrome_bin = (
        shutil.which("google-chrome-stable")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if not chrome_bin:
        record_feature_event("chrome_backup_mode", kind="errors")
        print(
            "Không tìm thấy google-chrome-stable hoặc chromium trên hệ thống.",
            file=sys.stderr,
        )
        return 1

    record_feature_event("chrome_backup_mode")
    _, data_dir, _ = ensure_app_dirs()
    profile_dir = data_dir / "chrome-profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(profile_dir, 0o700)

    cmd = [
        chrome_bin,
        f"--user-data-dir={profile_dir}",
        f"--app={ZALO_URL}",
        f"--class={PRG_NAME}",
        "--enable-features=UseOzonePlatform",
        "--ozone-platform=wayland",
        "--enable-wayland-ime",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if detach:
        _spawn_detached(cmd)
        return 0
    os.execvp(chrome_bin, cmd)
    return 0


def _quit_running_instance() -> int:
    """Ask running Ualo Web (D-Bus) and Desktop AppImage instances to quit cleanly."""
    try:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        for app_id in (APP_ID, "com.uzalo.App", "com.zalolite.App"):
            app = Gio.Application(
                application_id=app_id, flags=Gio.ApplicationFlags.FLAGS_NONE
            )
            app.register(None)
            if app.get_is_remote():
                app.activate_action("quit", None)
    except Exception:
        pass

    uid = str(os.getuid())
    subprocess.run(
        ["pkill", "-TERM", "-u", uid, "-f", f"^{re.escape(str(DESKTOP_APPIMAGE_PATH))}( |$)"],
        check=False,
    )
    subprocess.run(
        ["pkill", "-TERM", "-u", uid, "-f", f"^{re.escape(str(DESKTOP_APPDIR_PATH / 'zalo'))}( |$)"],
        check=False,
    )
    subprocess.run(
        [
            "pkill",
            "-TERM",
            "-u",
            uid,
            "-f",
            r"^(/[^ ]*)?net\.vietnamlinuxfamily\.zalo_for_linux|^/tmp/\.mount_[^ ]*/zalo --no-sandbox( |$)",
        ],
        check=False,
    )
    systemctl = shutil.which("systemctl")
    if systemctl:
        subprocess.run(
            [
                systemctl,
                "--user",
                "stop",
                "ualo-gui.service",
                "uzalo-gui.service",
                "zalo-lite-gui.service",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        scopes_proc = subprocess.run(
            [
                systemctl,
                "--user",
                "list-units",
                "--type=scope",
                "--plain",
                "--no-legend",
                "app-ualo-*.scope",
                "app-uzalo-*.scope",
                "app-zalo-*.scope",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        scopes = [
            line.split()[0]
            for line in scopes_proc.stdout.splitlines()
            if line.strip()
        ]
        if scopes:
            subprocess.run(
                [systemctl, "--user", "stop", *scopes],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
    return 0


def _run_self_test() -> int:
    """Headless/offscreen smoke test verifying icons, tray, Notify, and chat.zalo.me load."""
    _configure_env_before_webkit(self_test=True)

    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("WebKit2", "4.1")
    gi.require_version("AyatanaAppIndicator3", "0.1")
    gi.require_version("Notify", "0.7")
    from gi.repository import AyatanaAppIndicator3, GLib, Gtk, Notify, WebKit2

    from uzalo.assets import ensure_all_installed_icons
    from uzalo.injected import LITE_CSS, build_bridge_js

    ensure_app_dirs()
    store = SettingsStore()
    store.load()
    icons = ensure_all_installed_icons()
    for key in ("svg", "png_64", "png_128", "unread_png"):
        assert icons[key].is_file(), f"Missing icon: {icons[key]}"

    Notify.init(APP_NAME)
    indicator = AyatanaAppIndicator3.Indicator.new(
        PRG_NAME,
        PRG_NAME,
        AyatanaAppIndicator3.IndicatorCategory.COMMUNICATIONS,
    )
    indicator.set_icon_theme_path(str(icons["png_64"].parent))
    indicator.set_status(AyatanaAppIndicator3.IndicatorStatus.ACTIVE)

    ucm = WebKit2.UserContentManager()
    ucm.add_style_sheet(
        WebKit2.UserStyleSheet(
            LITE_CSS,
            WebKit2.UserContentInjectedFrames.TOP_FRAME,
            WebKit2.UserStyleLevel.USER,
            ["https://chat.zalo.me/*"],
            None,
        )
    )
    ucm.add_script(
        WebKit2.UserScript(
            build_bridge_js(
                store.settings.lite_mode,
                store.settings.focus_mode,
                store.settings.dark_mode,
            ),
            WebKit2.UserContentInjectedFrames.TOP_FRAME,
            WebKit2.UserScriptInjectionTime.START,
            ["https://chat.zalo.me/*"],
            None,
        )
    )

    ctx = WebKit2.WebContext.new_ephemeral()
    webview = WebKit2.WebView(web_context=ctx, user_content_manager=ucm)
    settings = webview.get_settings()
    settings.set_hardware_acceleration_policy(
        WebKit2.HardwareAccelerationPolicy.NEVER
    )
    settings.set_enable_javascript(True)
    settings.set_enable_webrtc(True)
    settings.set_enable_media_stream(True)

    win = Gtk.OffscreenWindow()
    win.set_default_size(1000, 700)
    win.add(webview)
    win.show_all()

    result: dict[str, object] = {"ok": False, "title": "", "error": ""}

    def _finish_eval(wv: WebKit2.WebView, res: object, _data: object) -> None:
        try:
            js_val = wv.evaluate_javascript_finish(res)
            title = js_val.to_string() if js_val else ""
            result["title"] = title
            result["ok"] = bool(title and title != "undefined")
        except Exception as exc:
            result["error"] = str(exc)
        Gtk.main_quit()

    def _query_title() -> bool:
        webview.evaluate_javascript(
            "document.title", -1, None, None, None, _finish_eval, None
        )
        return False

    def _on_load_changed(wv: WebKit2.WebView, load_event: WebKit2.LoadEvent) -> None:
        if load_event == WebKit2.LoadEvent.FINISHED:
            GLib.timeout_add(400, _query_title)

    def _on_timeout() -> bool:
        if not result["ok"] and not result["error"]:
            webview.evaluate_javascript(
                "document.title", -1, None, None, None, _finish_eval, None
            )
        return False

    webview.connect("load-changed", _on_load_changed)
    webview.load_uri(ZALO_URL)
    GLib.timeout_add_seconds(8, _on_timeout)
    Gtk.main()

    win.destroy()
    desktop_engine_installed = _resolve_desktop_launch() is not None
    if DESKTOP_APPIMAGE_PATH.exists():
        assert DESKTOP_APPIMAGE_PATH.is_file() and os.access(
            DESKTOP_APPIMAGE_PATH, os.X_OK
        ), f"Desktop engine is not executable: {DESKTOP_APPIMAGE_PATH}"

    if not result["ok"]:
        record_feature_event("self_test", kind="errors")
        print(
            f"SELF_TEST_FAIL: title={result['title']!r} error={result['error']!r}",
            file=sys.stderr,
        )
        return 1

    record_feature_event("self_test")
    print(
        f"SELF_TEST_OK title={result['title']!r} desktop_engine_installed={desktop_engine_installed}"
    )
    return 0


def _build_and_run_app(start_minimized: bool = False) -> int:
    """Import GTK/WebKit stack and run the single-instance UaloApp."""
    _configure_env_before_webkit(self_test=False)

    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("WebKit2", "4.1")
    gi.require_version("AyatanaAppIndicator3", "0.1")
    gi.require_version("Notify", "0.7")
    from gi.repository import (
        AyatanaAppIndicator3,
        Gdk,
        Gio,
        GLib,
        Gtk,
        Notify,
        WebKit2,
    )

    from uzalo.assets import ensure_all_installed_icons
    from uzalo.attention import AttentionEngine, InboxStore, next_checkin_epoch
    from uzalo.injected import LITE_CSS, build_bridge_js

    class UaloApp(Gtk.Application):
        """Native single-instance GTK 3 + WebKit2GTK 4.1 shell for Zalo Web."""

        def __init__(self, minimized: bool = False) -> None:
            super().__init__(
                application_id=APP_ID,
                flags=Gio.ApplicationFlags.FLAGS_NONE,
            )
            self._start_minimized = minimized
            self._first_activation_done = False
            self._force_quitting = False
            self._syncing_controls = False
            self._tray_hint_shown = False
            self._call_prompt_open = False
            self._unread_count = 0
            self._active_notifications: set[object] = set()
            self._notifications_by_key: dict[str, object] = {}

            self.settings_store: SettingsStore
            self.attention: AttentionEngine
            self.icons: dict[str, Path] = {}
            self.window: Gtk.ApplicationWindow
            self.header: Gtk.HeaderBar
            self.focus_btn: Gtk.ToggleButton
            self.dark_btn: Gtk.ToggleButton
            self.mode_btn: Gtk.MenuButton
            self.webview: WebKit2.WebView
            self.indicator: AyatanaAppIndicator3.Indicator | None = None
            self._tray_menu: Gtk.Menu | None = None
            self._focus_menu_item: Gtk.CheckMenuItem | None = None
            self._dark_menu_item: Gtk.CheckMenuItem | None = None
            self._snooze_menu_item: Gtk.MenuItem | None = None
            self._snooze_cancel_item: Gtk.MenuItem | None = None
            self._att_mode_items: dict[str, Gtk.RadioMenuItem] = {}

        def do_startup(self) -> None:
            Gtk.Application.do_startup(self)
            record_feature_event("web_lite_mode")
            ensure_app_dirs()
            self.settings_store = SettingsStore()
            self.attention = AttentionEngine(self.settings_store, InboxStore())
            self.icons = ensure_all_installed_icons()
            Notify.init(APP_NAME)

            quit_action = Gio.SimpleAction.new("quit", None)
            quit_action.connect("activate", lambda *_: self.quit_app())
            self.add_action(quit_action)

            self._apply_gtk_theme()
            self._build_window()
            self._build_webview()
            self._build_tray()
            self._sync_ui_toggles()
            self._refresh_attention_ui()
            GLib.timeout_add_seconds(15, self._on_attention_tick)

            # Realize webview before optional hide so initial load connects immediately
            self.window.show_all()
            if self._start_minimized:
                self.window.hide()
            self.webview.load_uri(ZALO_URL)

        def do_activate(self) -> None:
            if not self._first_activation_done:
                self._first_activation_done = True
                if self._start_minimized:
                    return
            self.show_window()

        @property
        def settings(self):
            return self.settings_store.settings

        def _apply_gtk_theme(self) -> None:
            gtk_settings = Gtk.Settings.get_default()
            if gtk_settings is not None:
                gtk_settings.set_property(
                    "gtk-application-prefer-dark-theme", self.settings.dark_mode
                )

        def _build_window(self) -> None:
            self.window = Gtk.ApplicationWindow(application=self, title=APP_NAME)
            self.window.set_wmclass(PRG_NAME, APP_NAME)
            self.window.set_default_size(
                self.settings.window_width, self.settings.window_height
            )
            try:
                self.window.set_icon_from_file(str(self.icons["png_128"]))
            except Exception:
                pass

            self.header = Gtk.HeaderBar()
            self.header.set_show_close_button(True)
            self.header.set_title(APP_NAME)

            self.focus_btn = Gtk.ToggleButton(label="Focus")
            self.focus_btn.set_tooltip_text(
                "Ẩn thanh công cụ bên trái để mở rộng khung chat (Ctrl+Shift+M)"
            )
            self.focus_btn.connect("toggled", self._on_focus_btn_toggled)
            self.header.pack_start(self.focus_btn)

            self.dark_btn = Gtk.ToggleButton(label="Dark")
            self.dark_btn.set_tooltip_text(
                "Chuyển chế độ Tối / Sáng (Ctrl+Shift+D)"
            )
            self.dark_btn.connect("toggled", self._on_dark_btn_toggled)
            self.header.pack_start(self.dark_btn)

            call_btn = Gtk.Button(label="📞 Gọi điện")
            call_btn.set_tooltip_text(
                "Chuyển sang chế độ Ualo Desktop để Gọi Thoại / Gọi Video"
            )
            call_btn.connect("clicked", lambda *_: self._switch_to_desktop_call_mode())
            self.header.pack_start(call_btn)

            self.mode_btn = Gtk.MenuButton(label="🌿 Cân bằng")
            self.mode_btn.set_tooltip_text("Chế độ chú ý, Tạm yên lặng & Cài đặt Tập trung")
            mode_pop = Gtk.Popover()
            pop_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            pop_box.set_border_width(8)
            for mkey, mlabel in (
                ("active", "⚡ Tương tác nhanh (Active)"),
                ("calm", "🌿 Cân bằng (Calm)"),
                ("deep_focus", "🔕 Tập trung sâu (Deep Focus)"),
            ):
                b = Gtk.ModelButton(text=mlabel)
                b.connect("clicked", lambda _w, k=mkey, p=mode_pop: (p.popdown(), self._set_attention_mode(k)))
                pop_box.pack_start(b, False, False, 0)
            pop_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)
            for s_label, s_mins in (("⏱ Tạm yên lặng 30 phút", 30), ("⏱ Tạm yên lặng 1 giờ", 60), ("⏱ Đến giờ nghỉ kế tiếp", -1), ("✕ Hủy tạm yên lặng", 0)):
                sb = Gtk.ModelButton(text=s_label)
                sb.connect("clicked", lambda _w, m=s_mins, p=mode_pop: (p.popdown(), self._snooze_attention(m)))
                pop_box.pack_start(sb, False, False, 0)
            pop_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)
            setb = Gtk.ModelButton(text="⚙ Cài đặt Tập trung...")
            setb.connect("clicked", lambda _w, p=mode_pop: (p.popdown(), _spawn_attention_ui("settings")))
            pop_box.pack_start(setb, False, False, 0)
            pop_box.show_all()
            mode_pop.add(pop_box)
            self.mode_btn.set_popover(mode_pop)
            self.header.pack_end(self.mode_btn)

            reload_btn = Gtk.Button.new_from_icon_name(
                "view-refresh-symbolic", Gtk.IconSize.BUTTON
            )
            reload_btn.set_tooltip_text("Tải lại Ualo (Ctrl+R)")
            reload_btn.connect("clicked", lambda *_: self.webview.reload())
            self.header.pack_end(reload_btn)

            self.window.set_titlebar(self.header)
            self.window.connect("delete-event", self._on_window_delete)
            self.window.connect("key-press-event", self._on_key_press)
            self.window.connect(
                "focus-in-event",
                lambda *_: (self.window.set_urgency_hint(False), False)[1],
            )

        def _build_webview(self) -> None:
            data_mgr = WebKit2.WebsiteDataManager(
                base_data_directory=str(DATA_DIR / "webkit-data"),
                base_cache_directory=str(CACHE_DIR / "webkit-cache"),
            )
            web_ctx = WebKit2.WebContext.new_with_website_data_manager(data_mgr)
            cookie_mgr = web_ctx.get_cookie_manager()
            cookie_mgr.set_persistent_storage(
                str(DATA_DIR / "cookies.sqlite"),
                WebKit2.CookiePersistentStorage.SQLITE,
            )
            # ALWAYS required because Zalo SSO authenticates across id.zalo.me & zdn.vn
            cookie_mgr.set_accept_policy(WebKit2.CookieAcceptPolicy.ALWAYS)
            web_ctx.connect("download-started", self._on_download_started)

            ucm = WebKit2.UserContentManager()
            ucm.add_style_sheet(
                WebKit2.UserStyleSheet(
                    LITE_CSS,
                    WebKit2.UserContentInjectedFrames.TOP_FRAME,
                    WebKit2.UserStyleLevel.USER,
                    ["https://chat.zalo.me/*"],
                    None,
                )
            )
            ucm.add_script(
                WebKit2.UserScript(
                    build_bridge_js(
                        self.settings.lite_mode,
                        self.settings.focus_mode,
                        self.settings.dark_mode,
                    ),
                    WebKit2.UserContentInjectedFrames.TOP_FRAME,
                    WebKit2.UserScriptInjectionTime.START,
                    ["https://chat.zalo.me/*"],
                    None,
                )
            )
            ucm.register_script_message_handler("uzalo")
            ucm.connect("script-message-received::uzalo", self._on_script_message)

            self.webview = WebKit2.WebView(
                web_context=web_ctx, user_content_manager=ucm
            )
            wk_settings = self.webview.get_settings()
            wk_settings.set_enable_javascript(True)
            wk_settings.set_enable_webrtc(True)
            wk_settings.set_enable_media_stream(True)
            wk_settings.set_enable_html5_local_storage(True)
            wk_settings.set_javascript_can_access_clipboard(True)
            wk_settings.set_enable_smooth_scrolling(True)
            wk_settings.set_enable_back_forward_navigation_gestures(False)

            self.webview.set_zoom_level(self.settings.zoom_level)
            self.webview.connect("decide-policy", self._on_decide_policy)
            self.webview.connect("create", self._on_create_popup)
            self.webview.connect("permission-request", self._on_permission_request)
            self.webview.connect("notify::title", self._on_title_notify)
            self.webview.connect("load-changed", self._on_load_changed)
            self.webview.connect(
                "web-process-terminated", self._on_web_process_terminated
            )

            self.window.add(self.webview)

        def _build_tray(self) -> None:
            tray_dir = self.icons["png_64"].parent
            indicator = AyatanaAppIndicator3.Indicator.new(
                PRG_NAME,
                PRG_NAME,
                AyatanaAppIndicator3.IndicatorCategory.COMMUNICATIONS,
            )
            indicator.set_icon_theme_path(str(tray_dir))
            indicator.set_icon_full(PRG_NAME, APP_NAME)
            indicator.set_status(AyatanaAppIndicator3.IndicatorStatus.ACTIVE)

            menu = Gtk.Menu()

            toggle_item = Gtk.MenuItem(label="Hiện / Ẩn Ualo")
            toggle_item.connect("activate", lambda *_: self.toggle_window())
            menu.append(toggle_item)

            menu.append(Gtk.SeparatorMenuItem())

            self._att_mode_items = {}
            group_anchor: Gtk.RadioMenuItem | None = None
            for mkey, mlabel in (
                ("active", "⚡ Tương tác nhanh (Active)"),
                ("calm", "🌿 Cân bằng (Calm)"),
                ("deep_focus", "🔕 Tập trung sâu (Deep Focus)"),
            ):
                ritem = Gtk.RadioMenuItem.new_with_label_from_widget(group_anchor, mlabel)
                if group_anchor is None:
                    group_anchor = ritem
                ritem.connect("toggled", self._on_att_mode_toggled, mkey)
                menu.append(ritem)
                self._att_mode_items[mkey] = ritem

            self._snooze_menu_item = Gtk.MenuItem(label="⏱ Tạm yên lặng...")
            snooze_sub = Gtk.Menu()
            for slabel, smins in (("30 phút", 30), ("1 giờ", 60), ("Đến giờ nghỉ kế tiếp", -1)):
                sitem = Gtk.MenuItem(label=slabel)
                sitem.connect("activate", lambda _w, m=smins: self._snooze_attention(m))
                snooze_sub.append(sitem)
            snooze_sub.append(Gtk.SeparatorMenuItem())
            self._snooze_cancel_item = Gtk.MenuItem(label="Hủy tạm yên lặng")
            self._snooze_cancel_item.connect("activate", lambda *_: self._snooze_attention(0))
            snooze_sub.append(self._snooze_cancel_item)
            self._snooze_menu_item.set_submenu(snooze_sub)
            menu.append(self._snooze_menu_item)

            att_settings_item = Gtk.MenuItem(label="⚙ Cài đặt Tập trung · Thông báo...")
            att_settings_item.connect("activate", lambda *_: _spawn_attention_ui("settings"))
            menu.append(att_settings_item)

            menu.append(Gtk.SeparatorMenuItem())

            self._focus_menu_item = Gtk.CheckMenuItem(
                label="Chế độ Focus gọn nhẹ (Ctrl+Shift+M)"
            )
            self._focus_menu_item.connect("toggled", self._on_focus_menu_toggled)
            menu.append(self._focus_menu_item)

            self._dark_menu_item = Gtk.CheckMenuItem(
                label="Giao diện Tối (Ctrl+Shift+D)"
            )
            self._dark_menu_item.connect("toggled", self._on_dark_menu_toggled)
            menu.append(self._dark_menu_item)

            menu.append(Gtk.SeparatorMenuItem())

            dl_item = Gtk.MenuItem(label="Mở thư mục Tải xuống")
            dl_item.connect("activate", lambda *_: self._open_downloads_dir())
            menu.append(dl_item)

            desktop_item = Gtk.MenuItem(label="Mở bản Gọi Điện & Video (Desktop)")
            desktop_item.connect(
                "activate", lambda *_: self._switch_to_desktop_call_mode()
            )
            menu.append(desktop_item)

            chrome_item = Gtk.MenuItem(
                label="Chế độ Chrome (Web Backup)"
            )
            chrome_item.connect("activate", lambda *_: _launch_chrome_mode(detach=True))
            menu.append(chrome_item)

            menu.append(Gtk.SeparatorMenuItem())

            quit_item = Gtk.MenuItem(label="Thoát hẳn (Ctrl+Q)")
            quit_item.connect("activate", lambda *_: self.quit_app())
            menu.append(quit_item)

            menu.show_all()
            indicator.set_menu(menu)
            self._tray_menu = menu
            self.indicator = indicator

        def _set_attention_mode(self, mode_key: str) -> None:
            self.settings_store.load()
            self.settings.attention.mode = mode_key
            self.settings.attention.snooze_until = 0
            self.settings_store.save()
            self._refresh_attention_ui()

        def _snooze_attention(self, mins: int) -> None:
            self.settings_store.load()
            if mins < 0:
                self.settings.attention.snooze_until = next_checkin_epoch(
                    self.settings.attention.checkin_times
                )
            elif mins == 0:
                self.settings.attention.snooze_until = 0
            else:
                self.settings.attention.snooze_until = int(time.time()) + mins * 60
            self.settings_store.save()
            self._refresh_attention_ui()

        def _on_att_mode_toggled(self, item: Gtk.RadioMenuItem, mode_key: str) -> None:
            if not self._syncing_controls and item.get_active():
                self._set_attention_mode(mode_key)

        def _refresh_attention_ui(self) -> None:
            self.settings_store.load()
            eff_mode, is_snoozed = self.attention.effective_mode()
            pending = self.attention.inbox_store.pending_count()
            mode_short = {
                "active": "⚡ Tương tác",
                "calm": "🌿 Cân bằng",
                "deep_focus": "🔕 Tập trung",
            }.get(eff_mode, "🌿 Cân bằng")
            if is_snoozed:
                self.mode_btn.set_label(
                    f"⏱ Yên lặng ({pending})" if pending else "⏱ Yên lặng"
                )
            else:
                self.mode_btn.set_label(
                    f"{mode_short} ({pending})" if pending else mode_short
                )
            self._syncing_controls = True
            try:
                for k, ritem in self._att_mode_items.items():
                    ritem.set_active((not is_snoozed) and self.settings.attention.mode == k)
                if self._snooze_cancel_item is not None:
                    self._snooze_cancel_item.set_sensitive(is_snoozed)
            finally:
                self._syncing_controls = False

        def _on_attention_tick(self) -> bool:
            self._refresh_attention_ui()
            digest = self.attention.check_due_digest()
            if digest is not None:
                record_feature_event("break_time_digest")
                def _on_digest_activate() -> None:
                    pending_items = self.attention.inbox_store.list_items(
                        include_dismissed=False
                    )
                    if len(pending_items) == 1:
                        sole_tag = str(pending_items[0].get("tag") or "").strip()
                        if sole_tag and not sole_tag.startswith("call:"):
                            self.open_thread(sole_tag)
                            return
                    self.show_window()

                self._send_notification(
                    digest.title,
                    digest.body,
                    category="im.received",
                    urgency="normal",
                    play_sound=False,
                    on_activate=_on_digest_activate,
                )
            return True

        def _sync_ui_toggles(self) -> None:
            self._syncing_controls = True
            try:
                self.focus_btn.set_active(self.settings.focus_mode)
                self.dark_btn.set_active(self.settings.dark_mode)
                if self._focus_menu_item is not None:
                    self._focus_menu_item.set_active(self.settings.focus_mode)
                if self._dark_menu_item is not None:
                    self._dark_menu_item.set_active(self.settings.dark_mode)
            finally:
                self._syncing_controls = False

        def _push_js_state(self, update_theme: bool = False) -> None:
            payload: dict[str, bool] = {
                "liteMode": self.settings.lite_mode,
                "focusMode": self.settings.focus_mode,
            }
            if update_theme:
                payload["darkMode"] = self.settings.dark_mode
            js = f"window.__uzaloApplyState && window.__uzaloApplyState({json.dumps(payload)});"
            self.webview.evaluate_javascript(js, -1, None, None, None, None, None)

        def set_focus_mode(self, enabled: bool) -> None:
            self.settings.focus_mode = enabled
            self.settings_store.save()
            record_feature_event("focus_dark_toggles")
            self._sync_ui_toggles()
            self._push_js_state(update_theme=False)

        def set_dark_mode(self, enabled: bool) -> None:
            if self.settings.dark_mode == enabled:
                return
            self.settings.dark_mode = enabled
            self.settings_store.save()
            record_feature_event("focus_dark_toggles")
            self._apply_gtk_theme()
            self._sync_ui_toggles()
            self._push_js_state(update_theme=True)
            GLib.timeout_add(120, lambda: (self.webview.reload(), False)[1])

        def _on_focus_btn_toggled(self, btn: Gtk.ToggleButton) -> None:
            if not self._syncing_controls:
                self.set_focus_mode(btn.get_active())

        def _on_dark_btn_toggled(self, btn: Gtk.ToggleButton) -> None:
            if not self._syncing_controls:
                self.set_dark_mode(btn.get_active())

        def _on_focus_menu_toggled(self, item: Gtk.CheckMenuItem) -> None:
            if not self._syncing_controls:
                self.set_focus_mode(item.get_active())

        def _on_dark_menu_toggled(self, item: Gtk.CheckMenuItem) -> None:
            if not self._syncing_controls:
                self.set_dark_mode(item.get_active())

        def show_window(self) -> None:
            self.window.show_all()
            self.window.deiconify()
            self.window.present()

        def toggle_window(self) -> None:
            if self.window.get_visible() and self.window.is_active():
                self._capture_window_size()
                self.window.hide()
            elif self.window.get_visible():
                self.show_window()
            else:
                self.show_window()

        def _capture_window_size(self) -> None:
            if self.window.get_visible():
                width, height = self.window.get_size()
                if width >= 400 and height >= 300:
                    self.settings.window_width = width
                    self.settings.window_height = height

        def _on_window_delete(self, *_args: object) -> bool:
            self._capture_window_size()
            if (
                self.settings.close_to_tray
                and self.indicator is not None
                and not self._force_quitting
            ):
                self.settings_store.save()
                self.window.hide()
                if not self._tray_hint_shown:
                    self._tray_hint_shown = True
                    self._send_notification(
                        "Ualo đang chạy dưới khay hệ thống",
                        "Nhấp icon Ualo ở thanh trạng thái để mở lại (Ctrl+Q để thoát hẳn).",
                    )
                return True
            self.quit_app()
            return False

        def quit_app(self) -> None:
            self._force_quitting = True
            self._capture_window_size()
            self.settings_store.save()
            record_feature_event("app_quit")
            _publish_unity_badge(0, wait=True)
            self.quit()

        def _open_external(self, uri: str) -> None:
            if is_safe_external_url(uri):
                try:
                    Gio.AppInfo.launch_default_for_uri(uri, None)
                except Exception as exc:
                    print(f"Không thể mở liên kết ngoài {uri}: {exc}", file=sys.stderr)

        def _open_downloads_dir(self) -> None:
            dl_dir = get_downloads_dir()
            dl_dir.mkdir(parents=True, exist_ok=True)
            try:
                Gio.AppInfo.launch_default_for_uri(dl_dir.as_uri(), None)
            except Exception as exc:
                print(f"Không thể mở thư mục Tải xuống: {exc}", file=sys.stderr)

        def open_thread(self, key: str) -> None:
            self.show_window()
            clean_key = (key or "").strip()
            if clean_key:
                js = f"window.__uzaloOpenThread && window.__uzaloOpenThread({json.dumps(clean_key)});"
                self.webview.evaluate_javascript(js, -1, None, None, None, None, None)

        def _send_notification(
            self,
            title: str,
            body: str = "",
            *,
            category: str = "im.received",
            urgent: bool = False,
            urgency: str | None = None,
            play_sound: bool = False,
            replace_key: str | None = None,
            on_activate: object | None = None,
            on_close: object | None = None,
        ) -> None:
            try:
                if replace_key:
                    prev = self._notifications_by_key.pop(replace_key, None)
                    if prev is not None:
                        self._active_notifications.discard(prev)
                        try:
                            prev.close()
                        except Exception:
                            pass

                eff_urgency = urgency or ("critical" if urgent else "normal")
                urgency_map = {
                    "low": Notify.Urgency.LOW,
                    "normal": Notify.Urgency.NORMAL,
                    "critical": Notify.Urgency.CRITICAL,
                }
                notif = Notify.Notification.new(
                    title, body, str(self.icons["png_128"])
                )
                notif.set_hint("desktop-entry", GLib.Variant("s", PRG_NAME))
                notif.set_hint("category", GLib.Variant("s", category))
                notif.set_urgency(urgency_map.get(eff_urgency, Notify.Urgency.NORMAL))
                activate_cb = on_activate if callable(on_activate) else self.show_window
                notif.add_action(
                    "default",
                    "Mở Ualo",
                    lambda _n, _a, _u=None: GLib.idle_add(lambda: (activate_cb(), False)[1]),
                    None,
                )
                if replace_key:
                    self._notifications_by_key[replace_key] = notif
                else:
                    self._active_notifications.add(notif)

                def _handle_closed(n: object) -> None:
                    self._active_notifications.discard(n)
                    if replace_key and self._notifications_by_key.get(replace_key) is n:
                        self._notifications_by_key.pop(replace_key, None)
                        if callable(on_close):
                            GLib.idle_add(lambda: (on_close(), False)[1])

                notif.connect("closed", _handle_closed)
                if play_sound:
                    notif.set_hint(
                        "sound-name", GLib.Variant("s", "message-new-instant")
                    )
                    _play_linux_notification_sound()
                notif.show()
            except Exception:
                pass

        def _update_unread_state(self, title: str) -> None:
            count = parse_unread_count(title)
            if count == self._unread_count:
                return
            self._unread_count = count
            _publish_unity_badge(count)
            self.window.set_urgency_hint(count > 0 and not self.window.is_active())
            if count > 0:
                self.header.set_subtitle(f"{count} tin nhắn chưa đọc")
                if self.indicator is not None:
                    self.indicator.set_icon_full(
                        f"{PRG_NAME}-unread", f"{APP_NAME} ({count} chưa đọc)"
                    )
                    self.indicator.set_label(f" {count}", "")
            else:
                self.header.set_subtitle(None)
                if self.indicator is not None:
                    self.indicator.set_icon_full(PRG_NAME, APP_NAME)
                    self.indicator.set_label("", "")

        def _switch_to_desktop_call_mode(
            self, extra_args: list[str] | None = None
        ) -> None:
            if _resolve_desktop_launch() is not None:
                record_feature_event("zcall_outgoing")
                _launch_desktop_mode(detach=True, extra_args=extra_args)
                self._send_notification(
                    APP_NAME, "Đang mở Ualo (Chế độ Gọi Điện & Video)..."
                )
            else:
                record_feature_event("zcall_outgoing", kind="errors")
                dialog = Gtk.MessageDialog(
                    transient_for=self.window,
                    flags=Gtk.DialogFlags.MODAL,
                    message_type=Gtk.MessageType.INFO,
                    buttons=Gtk.ButtonsType.OK,
                    text="Chưa cài đặt bộ gọi điện Ualo Desktop. Hãy chạy ./install.sh trong thư mục mã nguồn.",
                )
                dialog.run()
                dialog.destroy()

        def _prompt_switch_to_desktop_call(self) -> None:
            if self._call_prompt_open:
                return
            self._call_prompt_open = True
            try:
                dialog = Gtk.MessageDialog(
                    transient_for=self.window,
                    flags=Gtk.DialogFlags.MODAL,
                    message_type=Gtk.MessageType.QUESTION,
                    buttons=Gtk.ButtonsType.YES_NO,
                    text="Zalo Web bị VNG khóa tính năng gọi điện. Bạn có muốn mở ngay bản Ualo Desktop (hỗ trợ Gọi Thoại, Gọi Video & Gọi lại) không?",
                )
                response = dialog.run()
                dialog.destroy()
                if response == Gtk.ResponseType.YES:
                    self._switch_to_desktop_call_mode()
            finally:
                self._call_prompt_open = False

        def _on_script_message(self, _ucm: object, js_result: object) -> None:
            try:
                val = (
                    js_result.get_js_value()
                    if hasattr(js_result, "get_js_value")
                    else js_result
                )
                data = json.loads(val.to_string())
            except Exception:
                return
            msg_type = data.get("type")
            if msg_type == "title":
                self._update_unread_state(str(data.get("title") or ""))
            elif msg_type == "notify":
                if not self.window.is_active():
                    record_feature_event("notifications")
                    raw_title = str(data.get("title") or APP_NAME)
                    raw_tag = str(data.get("tag") or "")
                    notif_key = str(data.get("key") or raw_tag or raw_title)
                    decision = self.attention.evaluate_message(
                        raw_title,
                        str(data.get("body") or ""),
                        tag=raw_tag,
                        silent=bool(data.get("silent")),
                    )
                    self._refresh_attention_ui()

                    def _activate() -> None:
                        self.attention.inbox_store.dismiss_item(decision.item_id)
                        self.open_thread(notif_key)
                        self._refresh_attention_ui()

                    def _closed() -> None:
                        self.attention.inbox_store.dismiss_item(decision.item_id)
                        self._refresh_attention_ui()

                    self._send_notification(
                        decision.display_title,
                        decision.display_body,
                        urgency=decision.urgency,
                        play_sound=decision.allow_sound,
                        replace_key=notif_key,
                        on_activate=_activate,
                        on_close=_closed,
                    )
                    if decision.allow_flash:
                        self.window.set_urgency_hint(True)
            elif msg_type == "call_requested":
                GLib.idle_add(lambda: (self._prompt_switch_to_desktop_call(), False)[1])

        def _on_title_notify(self, wv: WebKit2.WebView, _pspec: object) -> None:
            self._update_unread_state(wv.get_title() or "")

        def _on_load_changed(
            self, _wv: WebKit2.WebView, load_event: WebKit2.LoadEvent
        ) -> None:
            if load_event == WebKit2.LoadEvent.FINISHED:
                self._push_js_state(update_theme=False)

        def _on_decide_policy(
            self,
            _wv: WebKit2.WebView,
            decision: WebKit2.PolicyDecision,
            decision_type: WebKit2.PolicyDecisionType,
        ) -> bool:
            if decision_type == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
                nav_action = decision.get_navigation_action()
                req = nav_action.get_request() if nav_action else decision.get_request()
                uri = req.get_uri() if req else ""
                if uri.lower().startswith("zalo://"):
                    decision.ignore()
                    self._switch_to_desktop_call_mode(extra_args=[uri])
                    return True
                if not is_allowed_zalo_host(uri):
                    decision.ignore()
                    self._open_external(uri)
                    return True
                return False

            if decision_type == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
                nav_action = decision.get_navigation_action()
                req = nav_action.get_request() if nav_action else decision.get_request()
                uri = req.get_uri() if req else ""
                action = _decide_web_navigation_action(
                    uri,
                    is_user_gesture=bool(
                        nav_action is not None and nav_action.is_user_gesture()
                    ),
                )
                if action == "desktop_uri":
                    decision.ignore()
                    self._switch_to_desktop_call_mode(extra_args=[uri])
                    return True
                if action == "open_external":
                    decision.ignore()
                    self._open_external(uri)
                    return True
                if action == "block":
                    decision.ignore()
                    return True
                return False

            if decision_type == WebKit2.PolicyDecisionType.RESPONSE:
                if not decision.is_mime_type_supported():
                    decision.download()
                    return True

            return False

        def _on_create_popup(
            self, _wv: WebKit2.WebView, navigation_action: WebKit2.NavigationAction
        ) -> None:
            req = navigation_action.get_request() if navigation_action else None
            uri = req.get_uri() if req else ""
            if uri.lower().startswith("zalo://"):
                self._switch_to_desktop_call_mode(extra_args=[uri])
            elif uri and not is_allowed_zalo_host(uri):
                self._open_external(uri)
            elif uri and is_allowed_zalo_host(uri) and uri != "about:blank":
                self.webview.load_uri(uri)
            return None

        def _on_permission_request(
            self, _wv: WebKit2.WebView, request: WebKit2.PermissionRequest
        ) -> bool:
            if isinstance(request, WebKit2.NotificationPermissionRequest):
                request.allow()
                return True
            if isinstance(request, WebKit2.UserMediaPermissionRequest):
                current_uri = _wv.get_uri() or ""
                if not is_allowed_zalo_host(current_uri):
                    request.deny()
                    return True
                origin_host = urlparse(current_uri).hostname or "Zalo"
                dialog = Gtk.MessageDialog(
                    transient_for=self.window,
                    flags=Gtk.DialogFlags.MODAL,
                    message_type=Gtk.MessageType.QUESTION,
                    buttons=Gtk.ButtonsType.YES_NO,
                    text=f"Cho phép {origin_host} sử dụng Micro / Camera cho cuộc gọi?",
                )
                response = dialog.run()
                dialog.destroy()
                if response == Gtk.ResponseType.YES:
                    request.allow()
                else:
                    request.deny()
                return True
            return False

        def _on_download_started(
            self, _ctx: WebKit2.WebContext, download: WebKit2.Download
        ) -> None:
            state: dict[str, str] = {"filename": "ualo-download"}

            def _decide_dest(_dl: WebKit2.Download, suggested: str) -> bool:
                dest = resolve_unique_download_path(get_downloads_dir(), suggested)
                state["filename"] = dest.name
                download.set_destination(GLib.filename_to_uri(str(dest), None))
                return True

            def _finished(_dl: WebKit2.Download) -> None:
                self._send_notification(
                    "Ualo — Đã tải xuống", state["filename"]
                )

            def _failed(_dl: WebKit2.Download, error: GLib.Error) -> None:
                print(f"Lỗi tải file Zalo: {error.message}", file=sys.stderr)

            download.connect("decide-destination", _decide_dest)
            download.connect("finished", _finished)
            download.connect("failed", _failed)

        def _on_web_process_terminated(
            self, _wv: WebKit2.WebView, reason: WebKit2.WebProcessTerminationReason
        ) -> None:
            print(
                f"WebKit process terminated ({reason}), reloading Zalo...",
                file=sys.stderr,
            )
            GLib.timeout_add_seconds(
                1, lambda: (self.webview.load_uri(ZALO_URL), False)[1]
            )

        def _adjust_zoom(self, delta: float | None = None) -> None:
            if delta is None:
                next_zoom = 1.0
            else:
                next_zoom = max(
                    0.5, min(2.5, round(self.settings.zoom_level + delta, 2))
                )
            self.settings.zoom_level = next_zoom
            self.webview.set_zoom_level(next_zoom)
            self.settings_store.save()

        def _paste_clipboard_image_if_available(self) -> bool:
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            if (
                clipboard.wait_is_image_available()
                and not clipboard.wait_is_text_available()
            ):
                pixbuf = clipboard.wait_for_image()
                if pixbuf is not None:
                    ok, png_bytes = pixbuf.save_to_bufferv("png", [], [])
                    if ok and png_bytes:
                        b64 = base64.b64encode(png_bytes).decode("ascii")
                        self.webview.evaluate_javascript(
                            f"window.__uzaloPastePngBase64({json.dumps(b64)});",
                            -1,
                            None,
                            None,
                            None,
                            None,
                            None,
                        )
                        return True
            return False

        def _on_key_press(self, _win: Gtk.Widget, event: Gdk.EventKey) -> bool:
            mods = event.state & Gtk.accelerator_get_default_mod_mask()
            ctrl = bool(mods & Gdk.ModifierType.CONTROL_MASK)
            shift = bool(mods & Gdk.ModifierType.SHIFT_MASK)
            alt = bool(mods & Gdk.ModifierType.MOD1_MASK)
            key = Gdk.keyval_to_lower(event.keyval)

            if ctrl and not shift and not alt and key == Gdk.KEY_v:
                return self._paste_clipboard_image_if_available()

            if ctrl and shift and not alt and key == Gdk.KEY_m:
                self.set_focus_mode(not self.settings.focus_mode)
                return True

            if ctrl and shift and not alt and key == Gdk.KEY_d:
                self.set_dark_mode(not self.settings.dark_mode)
                return True

            if (ctrl and not shift and not alt and key == Gdk.KEY_r) or (
                not ctrl and not shift and not alt and event.keyval == Gdk.KEY_F5
            ):
                self.webview.reload()
                return True

            if ctrl and not alt and event.keyval in (
                Gdk.KEY_plus,
                Gdk.KEY_equal,
                Gdk.KEY_KP_Add,
            ):
                self._adjust_zoom(0.1)
                return True

            if ctrl and not alt and event.keyval in (
                Gdk.KEY_minus,
                Gdk.KEY_underscore,
                Gdk.KEY_KP_Subtract,
            ):
                self._adjust_zoom(-0.1)
                return True

            if ctrl and not shift and not alt and event.keyval in (
                Gdk.KEY_0,
                Gdk.KEY_KP_0,
            ):
                self._adjust_zoom(None)
                return True

            if ctrl and not shift and not alt and key == Gdk.KEY_w:
                self._on_window_delete()
                return True

            if ctrl and not shift and not alt and key == Gdk.KEY_q:
                self.quit_app()
                return True

            return False

    GLib.set_prgname(PRG_NAME)
    GLib.set_application_name(APP_NAME)
    app = UaloApp(minimized=start_minimized)
    return app.run([])


def _spawn_attention_ui(tab: str = "settings") -> None:
    """Launch Focus Settings window in a clean child environment."""
    clean_env = os.environ.copy()
    for var in ("LD_LIBRARY_PATH", "GSETTINGS_SCHEMA_DIR", "APPDIR", "APPIMAGE"):
        clean_env.pop(var, None)
    ualo_bin = Path.home() / ".local" / "bin" / PRG_NAME
    cmd = (
        [str(ualo_bin), "--settings"]
        if ualo_bin.is_file() and os.access(ualo_bin, os.X_OK)
        else [sys.executable, "-m", "uzalo.ui_attention", "settings"]
    )
    try:
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=clean_env,
        )
    except Exception:
        pass


def _apply_mode_cli(mode: str, config_dir: Path = CONFIG_DIR) -> int:
    store = SettingsStore(config_dir=config_dir)
    store.settings.attention.mode = mode
    store.settings.attention.snooze_until = 0
    store.save()
    labels = {
        "active": "Tương tác nhanh (Active)",
        "calm": "Cân bằng (Calm)",
        "deep_focus": "Tập trung sâu (Deep Focus)",
    }
    print(f"Đã chuyển Ualo sang chế độ: {labels.get(mode, mode)}")
    return 0


def _apply_snooze_cli(minutes: int, config_dir: Path = CONFIG_DIR) -> int:
    if minutes < 0:
        print("Số phút tạm yên lặng không được âm.", file=sys.stderr)
        return 2
    store = SettingsStore(config_dir=config_dir)
    if minutes == 0:
        store.settings.attention.snooze_until = 0
        store.save()
        print("Đã hủy chế độ tạm yên lặng.")
        return 0
    target = int(time.time()) + minutes * 60
    store.settings.attention.snooze_until = target
    store.save()
    until_str = time.strftime("%H:%M", time.localtime(target))
    print(f"Đã bật Tạm yên lặng {minutes} phút (đến {until_str}).")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Ualo."""
    parser = argparse.ArgumentParser(
        prog=PRG_NAME,
        description="Ualo — ứng dụng nhắn tin & gọi điện tối ưu cho Zalo trên Ubuntu",
    )
    parser.add_argument(
        "--desktop",
        action="store_true",
        help="Launch full Voice/Video Call Desktop engine (default)",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Launch ultra-light WebKit2GTK chat-only mode",
    )
    parser.add_argument(
        "--chrome",
        action="store_true",
        help="Launch isolated Google Chrome --app mode",
    )
    parser.add_argument(
        "--glance",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--settings",
        action="store_true",
        help="Open Focus & Notification Settings window",
    )
    parser.add_argument(
        "--mode",
        choices=ATTENTION_MODES,
        default=None,
        help="Switch Ualo Attention mode (active, calm, deep_focus)",
    )
    parser.add_argument(
        "--snooze",
        type=int,
        default=None,
        metavar="MINUTES",
        help="Snooze non-urgent alerts for MINUTES (0 to cancel)",
    )
    parser.add_argument(
        "--minimized",
        "--hidden",
        action="store_true",
        help="Start minimized in the Ubuntu System Tray",
    )
    parser.add_argument(
        "--quit",
        action="store_true",
        help="Quit running Ualo instances cleanly",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run offscreen WebKit2GTK + tray + settings verification and exit",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {__version__}",
    )
    parser.add_argument(
        "uri",
        nargs="?",
        default=None,
        help="Optional zalo:// protocol URI to handle",
    )
    args = parser.parse_args(argv)

    if args.mode is not None:
        record_feature_event("attention_settings_ui")
        return _apply_mode_cli(args.mode)
    if args.snooze is not None:
        record_feature_event("attention_settings_ui")
        return _apply_snooze_cli(args.snooze)
    if args.glance or args.settings:
        record_feature_event("attention_settings_ui")
        from uzalo.ui_attention import run_attention_ui

        return run_attention_ui(initial_tab="settings")
    if args.chrome:
        return _launch_chrome_mode(detach=False)
    if args.quit:
        record_feature_event("app_quit")
        return _quit_running_instance()
    if args.self_test:
        return _run_self_test()
    if args.web:
        return _build_and_run_app(start_minimized=args.minimized)

    extra = [args.uri] if args.uri else None
    if args.desktop or _resolve_desktop_launch() is not None:
        return _launch_desktop_mode(
            minimized=args.minimized, detach=True, extra_args=extra
        )
    return _build_and_run_app(start_minimized=args.minimized)


if __name__ == "__main__":
    raise SystemExit(main())
