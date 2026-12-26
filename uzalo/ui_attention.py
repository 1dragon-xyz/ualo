"""Native GTK 3 Focus & Notification Settings window for Ualo."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

from uzalo.assets import ensure_all_installed_icons
from uzalo.attention import (
    InboxStore,
    list_recent_vip_candidates,
    next_checkin_epoch,
    normalize_match_text,
    parse_checkin_times,
    parse_csv_terms,
)
from uzalo.config import (
    APP_NAME,
    CONFIG_DIR,
    PRG_NAME,
    SettingsStore,
    _sanitize_terms,
)
from uzalo.telemetry import record_feature_event

ATTENTION_UI_APP_ID = "com.ualo.AttentionUI"

MODE_LABELS: dict[str, str] = {
    "active": "⚡ Tương tác nhanh",
    "calm": "🌿 Cân bằng",
    "deep_focus": "🔕 Tập trung sâu",
}

_UI_CSS = b"""
.uzalo-attention-root { padding: 12px; }
.uzalo-toolbar { margin-bottom: 4px; }
.uzalo-muted { opacity: 0.76; font-size: 12px; }
.uzalo-section-title { font-weight: 700; font-size: 13px; margin-top: 10px; margin-bottom: 4px; }
.uzalo-status-ok { color: #22c55e; font-weight: 600; }
.uzalo-snooze-banner {
  border-radius: 8px;
  padding: 6px 10px;
  background-color: rgba(51, 65, 85, 0.30);
  border: 1px solid rgba(148, 163, 184, 0.45);
}
"""


def build_attention_panel(
    *,
    settings_store: SettingsStore,
    inbox_store: InboxStore | None = None,
    initial_tab: str = "settings",
    on_open_uzalo: object | None = None,
    on_close: object | None = None,
):
    """Build the GTK 3 Focus & Notification Settings controller & root widget."""
    del initial_tab, on_open_uzalo, on_close
    resolved_inbox = inbox_store if inbox_store is not None else InboxStore()

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, Gtk

    provider = Gtk.CssProvider()
    provider.load_from_data(_UI_CSS)
    screen = Gdk.Screen.get_default()
    if screen is not None:
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    class _AttentionPanelController:
        def __init__(self) -> None:
            self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            self.root.get_style_context().add_class("uzalo-attention-root")
            self._syncing_mode = False

            mode_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            mode_row.get_style_context().add_class("uzalo-toolbar")
            self._mode_buttons: dict[str, Gtk.ToggleButton] = {}
            for key in ("active", "calm", "deep_focus"):
                btn = Gtk.ToggleButton(label=MODE_LABELS[key])
                btn.connect("toggled", self._on_mode_btn_toggled, key)
                mode_row.pack_start(btn, True, True, 0)
                self._mode_buttons[key] = btn
            self.root.pack_start(mode_row, False, False, 0)

            snooze_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._snooze_btn = Gtk.MenuButton(label="⏱ Tạm yên lặng")
            snooze_pop = Gtk.Popover()
            snooze_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            snooze_box.set_border_width(8)
            for label, mins in (
                ("30 phút", 30),
                ("1 giờ", 60),
                ("Đến giờ nghỉ kế tiếp", -1),
                ("Hủy tạm yên lặng", 0),
            ):
                b = Gtk.ModelButton(text=label)
                b.connect("clicked", self._on_snooze_choice, mins, snooze_pop)
                snooze_box.pack_start(b, False, False, 0)
            snooze_box.show_all()
            snooze_pop.add(snooze_box)
            self._snooze_btn.set_popover(snooze_pop)
            snooze_row.pack_start(self._snooze_btn, False, False, 0)

            hint_lbl = Gtk.Label(
                label="Tin nhắn & cuộc gọi nhỡ luôn nằm gọn trong Ubuntu Notifications — bấm vào thẻ để mở thẳng hội thoại."
            )
            hint_lbl.set_xalign(0.0)
            hint_lbl.set_line_wrap(True)
            hint_lbl.get_style_context().add_class("uzalo-muted")
            snooze_row.pack_start(hint_lbl, True, True, 0)
            self.root.pack_start(snooze_row, False, False, 0)

            self._snooze_banner = Gtk.Label()
            self._snooze_banner.set_xalign(0.0)
            self._snooze_banner.set_line_wrap(True)
            self._snooze_banner.get_style_context().add_class("uzalo-snooze-banner")
            self._snooze_banner.set_no_show_all(True)
            self.root.pack_start(self._snooze_banner, False, False, 0)

            self.root.pack_start(
                Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2
            )

            self.settings_box = self._build_settings_tab()
            self.root.pack_start(self.settings_box, True, True, 0)

            self.load_settings_into_form()

        def select_tab(self, tab_name: str) -> None:
            del tab_name
            self.load_settings_into_form()

        def _build_settings_tab(self):
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            form.set_margin_bottom(8)

            def _heading(text: str) -> Gtk.Label:
                lbl = Gtk.Label(label=text)
                lbl.set_xalign(0.0)
                lbl.get_style_context().add_class("uzalo-section-title")
                return lbl

            form.pack_start(_heading("1. Chế độ chú ý mặc định"), False, False, 0)
            self._mode_combo = Gtk.ComboBoxText()
            self._mode_combo.append(
                "active", "⚡ Tương tác nhanh (Sales / CS — hiện & báo sớm)"
            )
            self._mode_combo.append(
                "calm", "🌿 Cân bằng (Mặc định — gộp tin, không cướp phím)"
            )
            self._mode_combo.append(
                "deep_focus",
                "🔕 Tập trung sâu (Im lặng vào Ubuntu Notifications, chỉ báo VIP/Khẩn)",
            )
            form.pack_start(self._mode_combo, False, False, 0)

            form.pack_start(_heading("2. Chống spam thông báo & âm thanh"), False, False, 0)
            grid = Gtk.Grid(column_spacing=12, row_spacing=6)

            def _spin_row(row: int, label_text: str, min_v: int, max_v: int, step: int):
                lbl = Gtk.Label(label=label_text)
                lbl.set_xalign(0.0)
                lbl.set_hexpand(True)
                spin = Gtk.SpinButton.new_with_range(min_v, max_v, step)
                spin.set_numeric(True)
                grid.attach(lbl, 0, row, 1, 1)
                grid.attach(spin, 1, row, 1, 1)
                return spin

            self._active_coalesce_spin = _spin_row(
                0, "Gộp tin liên tiếp — Tương tác nhanh (giây):", 0, 120, 1
            )
            self._active_cooldown_spin = _spin_row(
                1, "Giãn âm thanh — Tương tác nhanh (giây):", 0, 300, 1
            )
            self._calm_coalesce_spin = _spin_row(
                2, "Gộp tin liên tiếp — Cân bằng (giây):", 0, 300, 1
            )
            self._calm_cooldown_spin = _spin_row(
                3, "Giãn âm thanh — Cân bằng (giây):", 0, 600, 1
            )
            form.pack_start(grid, False, False, 0)

            no_steal_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            no_steal_lbl = Gtk.Label(
                label="Không cướp phím đang gõ khi có cuộc gọi đến (Cân bằng)"
            )
            no_steal_lbl.set_xalign(0.0)
            no_steal_lbl.set_line_wrap(True)
            self._no_focus_steal_switch = Gtk.Switch()
            no_steal_row.pack_start(no_steal_lbl, True, True, 0)
            no_steal_row.pack_end(self._no_focus_steal_switch, False, False, 0)
            form.pack_start(no_steal_row, False, False, 0)

            form.pack_start(
                _heading("3. Ngoại lệ xuyên qua Tập trung (Breakthrough)"),
                False,
                False,
                0,
            )
            vip_lbl = Gtk.Label(label="Liên hệ / Nhóm VIP (cách nhau bởi dấu phẩy):")
            vip_lbl.set_xalign(0.0)
            vip_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self._vip_entry = Gtk.Entry()
            self._vip_entry.set_placeholder_text("vd: Sếp An, Mẹ, Khách VIP")
            vip_row.pack_start(self._vip_entry, True, True, 0)

            self._recent_vip_pop = Gtk.Popover()
            self._recent_vip_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            self._recent_vip_box.set_border_width(8)
            self._recent_vip_pop.add(self._recent_vip_box)
            self._recent_vip_btn = Gtk.MenuButton(label="+ Gần đây")
            self._recent_vip_btn.set_tooltip_text(
                "Chọn nhanh người vừa nhắn tin hoặc gọi đến gần đây để thêm vào VIP"
            )
            self._recent_vip_btn.set_popover(self._recent_vip_pop)
            self._recent_vip_btn.connect("clicked", lambda *_: self._refresh_recent_vip_menu())
            vip_row.pack_end(self._recent_vip_btn, False, False, 0)

            form.pack_start(vip_lbl, False, False, 0)
            form.pack_start(vip_row, False, False, 0)

            kw_lbl = Gtk.Label(label="Từ khóa khẩn cấp (cách nhau bởi dấu phẩy):")
            kw_lbl.set_xalign(0.0)
            self._keywords_entry = Gtk.Entry()
            self._keywords_entry.set_placeholder_text("gấp, khẩn, urgent, asap, gọi ngay")
            form.pack_start(kw_lbl, False, False, 0)
            form.pack_start(self._keywords_entry, False, False, 0)

            repeat_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            repeat_lbl = Gtk.Label(
                label="Cho phép cuộc gọi lặp lại từ cùng một người (2 lần trong 3 phút)"
            )
            repeat_lbl.set_xalign(0.0)
            repeat_lbl.set_line_wrap(True)
            self._repeat_call_switch = Gtk.Switch()
            repeat_row.pack_start(repeat_lbl, True, True, 0)
            repeat_row.pack_end(self._repeat_call_switch, False, False, 0)
            form.pack_start(repeat_row, False, False, 0)

            form.pack_start(
                _heading("4. Tóm tắt vào giờ nghỉ (Check-in Digest)"), False, False, 0
            )
            digest_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            digest_lbl = Gtk.Label(label="Bật thông báo tóm tắt định kỳ")
            digest_lbl.set_xalign(0.0)
            self._digest_switch = Gtk.Switch()
            digest_row.pack_start(digest_lbl, True, True, 0)
            digest_row.pack_end(self._digest_switch, False, False, 0)
            form.pack_start(digest_row, False, False, 0)

            times_lbl = Gtk.Label(label="Các khung giờ check-in (HH:MM, cách nhau dấu phẩy):")
            times_lbl.set_xalign(0.0)
            self._checkin_entry = Gtk.Entry()
            self._checkin_entry.set_placeholder_text("11:30, 15:00, 17:30")
            form.pack_start(times_lbl, False, False, 0)
            form.pack_start(self._checkin_entry, False, False, 0)

            save_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            save_row.set_margin_top(6)
            save_btn = Gtk.Button(label="Lưu cài đặt")
            save_btn.get_style_context().add_class("suggested-action")
            save_btn.connect("clicked", self._on_save_settings)
            self._save_status = Gtk.Label()
            self._save_status.set_xalign(0.0)
            save_row.pack_start(save_btn, False, False, 0)
            save_row.pack_start(self._save_status, True, True, 0)
            form.pack_start(save_row, False, False, 0)

            scrolled.add(form)
            return scrolled

        def _sync_mode_header(self) -> None:
            settings_store.load()
            att = settings_store.settings.attention
            now = time.time()
            is_snoozed = att.snooze_until > now
            self._syncing_mode = True
            try:
                for key, btn in self._mode_buttons.items():
                    btn.set_active((not is_snoozed) and att.mode == key)
            finally:
                self._syncing_mode = False

            if is_snoozed:
                until_str = datetime.fromtimestamp(att.snooze_until).strftime("%H:%M")
                self._snooze_banner.set_text(
                    f"⏱ Đang tạm yên lặng đến {until_str} (chỉ cuộc gọi VIP / gọi lặp khẩn được lọt qua; tin khác vào Ubuntu Notifications)"
                )
                self._snooze_banner.show()
                self._snooze_btn.set_label(f"⏱ Đến {until_str}")
            else:
                self._snooze_banner.hide()
                self._snooze_btn.set_label("⏱ Tạm yên lặng")

        def _on_mode_btn_toggled(self, btn: Gtk.ToggleButton, mode_key: str) -> None:
            if self._syncing_mode:
                return
            if not btn.get_active():
                self._sync_mode_header()
                return
            settings_store.load()
            settings_store.settings.attention.mode = mode_key
            settings_store.settings.attention.snooze_until = 0
            settings_store.save()
            self._mode_combo.set_active_id(mode_key)
            self._sync_mode_header()

        def _on_snooze_choice(self, _btn: object, mins: int, popover: Gtk.Popover) -> None:
            popover.popdown()
            settings_store.load()
            att = settings_store.settings.attention
            if mins < 0:
                att.snooze_until = next_checkin_epoch(att.checkin_times)
            elif mins == 0:
                att.snooze_until = 0
            else:
                att.snooze_until = int(time.time()) + mins * 60
            settings_store.save()
            self._refresh_recent_vip_menu()
            self._sync_mode_header()

        def _refresh_recent_vip_menu(self) -> list[dict[str, str]]:
            for child in list(self._recent_vip_box.get_children()):
                self._recent_vip_box.remove(child)
            current_vips = parse_csv_terms(self._vip_entry.get_text())
            candidates = list_recent_vip_candidates(resolved_inbox, current_vips)
            if not candidates:
                empty_lbl = Gtk.Label(
                    label="Chưa có liên hệ gần đây nào mới\n(tự cập nhật từ thông báo & cuộc gọi đến)"
                )
                empty_lbl.set_xalign(0.0)
                empty_lbl.get_style_context().add_class("uzalo-muted")
                self._recent_vip_box.pack_start(empty_lbl, False, False, 0)
            else:
                for cand in candidates:
                    prefix = "📞 " if cand["kind"] == "missed_call" else "💬 "
                    btn = Gtk.ModelButton(text=f"{prefix}{cand['sender'].replace('_', '__')}")
                    btn.connect(
                        "clicked",
                        lambda _w, name=cand["sender"]: self._add_vip_contact(name),
                    )
                    self._recent_vip_box.pack_start(btn, False, False, 0)
            self._recent_vip_box.show_all()
            return candidates

        def _add_vip_contact(self, name: str) -> None:
            self._recent_vip_pop.popdown()
            clean_name = " ".join(str(name).replace(",", " ").strip().split())
            existing = parse_csv_terms(self._vip_entry.get_text())
            merged = _sanitize_terms(existing + ([clean_name] if clean_name else []), [])
            norm_clean = normalize_match_text(clean_name)
            added = bool(
                norm_clean
                and any(
                    normalize_match_text(term) == norm_clean
                    or (normalize_match_text(term) and normalize_match_text(term) in norm_clean)
                    for term in merged
                )
            )
            if not added:
                self._save_status.get_style_context().remove_class("uzalo-status-ok")
                self._save_status.set_text(
                    "Không thể thêm VIP (tên > 80 ký tự hoặc đã đạt giới hạn 50 mục)"
                )
                return
            self._vip_entry.set_text(", ".join(merged))
            settings_store.load()
            settings_store.settings.attention.vip_contacts = merged
            settings_store.save()
            record_feature_event("recent_vip_quick_add")
            self._save_status.get_style_context().add_class("uzalo-status-ok")
            self._save_status.set_text(f'✓ Đã thêm "{clean_name}" vào VIP')
            self._refresh_recent_vip_menu()

        def load_settings_into_form(self) -> None:
            settings_store.load()
            att = settings_store.settings.attention
            self._mode_combo.set_active_id(att.mode)
            self._active_coalesce_spin.set_value(att.active_coalesce_sec)
            self._active_cooldown_spin.set_value(att.active_sound_cooldown_sec)
            self._calm_coalesce_spin.set_value(att.calm_coalesce_sec)
            self._calm_cooldown_spin.set_value(att.calm_sound_cooldown_sec)
            self._no_focus_steal_switch.set_active(att.calm_call_no_focus_steal)
            self._vip_entry.set_text(", ".join(att.vip_contacts))
            self._keywords_entry.set_text(", ".join(att.urgent_keywords))
            self._repeat_call_switch.set_active(att.repeat_call_breakthrough)
            self._digest_switch.set_active(att.digest_enabled)
            self._checkin_entry.set_text(", ".join(att.checkin_times))
            self._save_status.set_text("")
            self._refresh_recent_vip_menu()
            self._sync_mode_header()

        def save_settings_from_form(self) -> None:
            settings_store.load()
            att = settings_store.settings.attention
            selected_mode = self._mode_combo.get_active_id()
            if selected_mode in ("active", "calm", "deep_focus"):
                att.mode = selected_mode
            att.active_coalesce_sec = self._active_coalesce_spin.get_value_as_int()
            att.active_sound_cooldown_sec = self._active_cooldown_spin.get_value_as_int()
            att.calm_coalesce_sec = self._calm_coalesce_spin.get_value_as_int()
            att.calm_sound_cooldown_sec = self._calm_cooldown_spin.get_value_as_int()
            att.calm_call_no_focus_steal = self._no_focus_steal_switch.get_active()
            att.vip_contacts = parse_csv_terms(self._vip_entry.get_text())
            att.urgent_keywords = parse_csv_terms(self._keywords_entry.get_text())
            att.repeat_call_breakthrough = self._repeat_call_switch.get_active()
            att.digest_enabled = self._digest_switch.get_active()
            att.checkin_times = parse_checkin_times(
                self._checkin_entry.get_text(),
                tuple(att.checkin_times or ("11:30", "15:00", "17:30")),
            )
            self._checkin_entry.set_text(", ".join(att.checkin_times))
            settings_store.save()
            self._refresh_recent_vip_menu()
            self._sync_mode_header()

        def _on_save_settings(self, *_args: object) -> None:
            self.save_settings_from_form()
            self._save_status.get_style_context().add_class("uzalo-status-ok")
            self._save_status.set_text("✓ Đã lưu và áp dụng ngay")

    return _AttentionPanelController()


def run_attention_ui(
    initial_tab: str = "settings",
    *,
    config_dir: Path = CONFIG_DIR,
    inbox_path: Path | None = None,
) -> int:
    """Run single-instance GTK 3 Focus & Notification Settings window."""
    del initial_tab
    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, Gio, GLib, Gtk

    class _AttentionUIApp(Gtk.Application):
        def __init__(self) -> None:
            super().__init__(
                application_id=ATTENTION_UI_APP_ID,
                flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
            )
            self._window: Gtk.ApplicationWindow | None = None
            self._panel = None
            self._store = SettingsStore(config_dir=config_dir)
            self._inbox = (
                InboxStore(path=inbox_path) if inbox_path is not None else InboxStore()
            )
            self._icons = ensure_all_installed_icons()

        def do_startup(self) -> None:
            Gtk.Application.do_startup(self)
            gtk_settings = Gtk.Settings.get_default()
            if gtk_settings is not None:
                gtk_settings.set_property(
                    "gtk-application-prefer-dark-theme", self._store.settings.dark_mode
                )

            self._panel = build_attention_panel(
                settings_store=self._store, inbox_store=self._inbox
            )
            win = Gtk.ApplicationWindow(
                application=self, title=f"{APP_NAME} — Cài đặt Tập trung & Thông báo"
            )
            win.set_default_size(520, 620)
            try:
                win.set_icon_from_file(str(self._icons["png_128"]))
            except Exception:
                pass

            header = Gtk.HeaderBar()
            header.set_show_close_button(True)
            header.set_title(f"{APP_NAME} — Cài đặt Tập trung")
            win.set_titlebar(header)
            win.add(self._panel.root)
            win.connect("key-press-event", self._on_key_press)
            self._window = win

        def _on_key_press(self, _win: Gtk.Widget, event: Gdk.EventKey) -> bool:
            if event.keyval == Gdk.KEY_Escape:
                self.quit()
                return True
            return False

        def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
            del command_line
            if self._panel is not None:
                self._panel.load_settings_into_form()
            self.do_activate()
            return 0

        def do_activate(self) -> None:
            if self._window is not None:
                self._window.show_all()
                self._window.present()

    GLib.set_prgname(PRG_NAME)
    GLib.set_application_name(APP_NAME)
    app = _AttentionUIApp()
    return app.run([PRG_NAME, "settings"])


def run_attention_ui_smoke_test(
    *, config_dir: Path, inbox_path: Path | None = None
) -> bool:
    """Headlessly instantiate Focus Settings inside an unmapped Gtk.Window and verify save."""
    os.environ.setdefault("GDK_BACKEND", "wayland,x11")
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    store = SettingsStore(config_dir=config_dir)
    inbox = InboxStore(path=inbox_path) if inbox_path is not None else InboxStore()
    panel = build_attention_panel(settings_store=store, inbox_store=inbox)
    win = Gtk.Window()
    win.add(panel.root)
    panel.root.show_all()
    panel._mode_buttons["active"].set_active(True)
    assert SettingsStore(config_dir=config_dir).settings.attention.mode == "active"
    panel._mode_combo.set_active_id("deep_focus")
    panel.save_settings_from_form()
    assert SettingsStore(config_dir=config_dir).settings.attention.mode == "deep_focus"
    win.destroy()
    return True


if __name__ == "__main__":
    raise SystemExit(run_attention_ui())
