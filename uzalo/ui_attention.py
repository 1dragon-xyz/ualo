"""Native GTK 3 Quick Glance triage and Focus Settings window for UZalo."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from uzalo.attention import (
    InboxStore,
    format_relative_time,
    next_checkin_epoch,
    parse_checkin_times,
    parse_csv_terms,
)
from uzalo.assets import ensure_all_installed_icons
from uzalo.config import (
    APP_ID,
    APP_NAME,
    ATTENTION_INBOX_PATH,
    CONFIG_DIR,
    DESKTOP_APPRUN_PATH,
    SettingsStore,
)

ATTENTION_UI_APP_ID = "com.uzalo.AttentionUI"

MODE_LABELS: dict[str, str] = {
    "active": "⚡ Tương tác nhanh",
    "calm": "🌿 Cân bằng",
    "deep_focus": "🔕 Tập trung sâu",
}

PRIORITY_META: dict[str, tuple[str, str]] = {
    "critical": ("KHẨN", "prio-critical"),
    "missed_call": ("GỌI NHỠ", "prio-missed"),
    "vip": ("VIP", "prio-vip"),
    "normal": ("TIN NHẮN", "prio-normal"),
}

_UI_CSS = b"""
.uzalo-attention-root { padding: 12px; }
.uzalo-toolbar { margin-bottom: 8px; }
.uzalo-card {
  border-radius: 10px;
  padding: 10px 12px;
  border: 1px solid alpha(@theme_fg_color, 0.14);
  background-color: alpha(@theme_fg_color, 0.04);
}
.uzalo-pill {
  border-radius: 999px;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 700;
  color: #ffffff;
}
.prio-critical { background-color: #e11d48; }
.prio-missed { background-color: #ea580c; }
.prio-vip { background-color: #7c3aed; }
.prio-normal { background-color: #64748b; }
.uzalo-count-pill {
  border-radius: 999px;
  padding: 1px 7px;
  font-size: 11px;
  font-weight: 600;
  background-color: rgba(233, 84, 32, 0.18);
  color: #e95420;
}
.uzalo-muted { opacity: 0.72; font-size: 12px; }
.uzalo-section-title { font-weight: 700; font-size: 13px; margin-top: 10px; margin-bottom: 4px; }
.uzalo-status-ok { color: #22c55e; font-weight: 600; }
.uzalo-snooze-banner {
  border-radius: 8px;
  padding: 6px 10px;
  background-color: rgba(119, 33, 111, 0.22);
  border: 1px solid rgba(119, 33, 111, 0.45);
}
"""


def bring_main_uzalo_to_front() -> None:
    """Activate running UZalo Web (D-Bus) or Desktop instance safely without AppDir env leakage."""
    try:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        web_app = Gio.Application(
            application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE
        )
        web_app.register(None)
        if web_app.get_is_remote():
            web_app.activate()
            return
    except Exception:
        pass

    clean_env = os.environ.copy()
    for var in ("LD_LIBRARY_PATH", "GSETTINGS_SCHEMA_DIR", "APPDIR", "APPIMAGE"):
        clean_env.pop(var, None)

    uzalo_bin = Path.home() / ".local" / "bin" / "uzalo"
    cmd: list[str]
    if uzalo_bin.is_file() and os.access(uzalo_bin, os.X_OK):
        cmd = [str(uzalo_bin)]
    elif DESKTOP_APPRUN_PATH.is_file() and os.access(DESKTOP_APPRUN_PATH, os.X_OK):
        cmd = [str(DESKTOP_APPRUN_PATH), "--no-sandbox"]
    else:
        found = shutil.which("uzalo")
        if not found:
            return
        cmd = [found]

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


def build_attention_panel(
    *,
    settings_store: SettingsStore,
    inbox_store: InboxStore,
    initial_tab: str = "glance",
    on_open_uzalo: object | None = None,
    on_close: object | None = None,
):
    """Build the GTK 3 two-tab (Quick Glance + Focus Settings) controller & root widget."""
    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("GLib", "2.0")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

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

            self.stack = Gtk.Stack()
            self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.stack.set_transition_duration(120)

            self.switcher = Gtk.StackSwitcher(stack=self.stack)
            self.switcher.set_halign(Gtk.Align.CENTER)

            self._syncing_mode = False
            self._filter_key = "all"
            self._last_inbox_sig: str = ""

            self.glance_box = self._build_glance_tab()
            self.settings_box = self._build_settings_tab()
            self.stack.add_titled(self.glance_box, "glance", "Xem nhanh (Quick Glance)")
            self.stack.add_titled(self.settings_box, "settings", "Cài đặt Tập trung")
            self.root.pack_start(self.stack, True, True, 0)

            self.select_tab(initial_tab)
            self.refresh_glance(force=True)
            self.load_settings_into_form()

        def select_tab(self, tab_name: str) -> None:
            target = "settings" if tab_name == "settings" else "glance"
            self.stack.set_visible_child_name(target)
            if target == "glance":
                self.refresh_glance(force=True)
            else:
                self.load_settings_into_form()

        def _build_glance_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

            mode_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            mode_row.get_style_context().add_class("uzalo-toolbar")
            self._mode_buttons: dict[str, Gtk.ToggleButton] = {}
            for key in ("active", "calm", "deep_focus"):
                btn = Gtk.ToggleButton(label=MODE_LABELS[key])
                btn.connect("toggled", self._on_mode_btn_toggled, key)
                mode_row.pack_start(btn, True, True, 0)
                self._mode_buttons[key] = btn
            box.pack_start(mode_row, False, False, 0)

            action_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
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
            action_row.pack_start(self._snooze_btn, False, False, 0)

            self._clear_all_btn = Gtk.Button(label="Đã xem hết")
            self._clear_all_btn.connect("clicked", self._on_dismiss_all)
            action_row.pack_end(self._clear_all_btn, False, False, 0)
            box.pack_start(action_row, False, False, 0)

            self._snooze_banner = Gtk.Label()
            self._snooze_banner.set_xalign(0.0)
            self._snooze_banner.get_style_context().add_class("uzalo-snooze-banner")
            self._snooze_banner.set_no_show_all(True)
            box.pack_start(self._snooze_banner, False, False, 0)

            filter_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self._filter_buttons: dict[str, Gtk.ToggleButton] = {}
            for fkey, flabel in (
                ("all", "Tất cả"),
                ("vip_urgent", "VIP / Khẩn"),
                ("missed_call", "Cuộc gọi nhỡ"),
            ):
                fb = Gtk.ToggleButton(label=flabel)
                fb.set_active(fkey == "all")
                fb.connect("toggled", self._on_filter_toggled, fkey)
                filter_row.pack_start(fb, False, False, 0)
                self._filter_buttons[fkey] = fb
            box.pack_start(filter_row, False, False, 0)

            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            self._cards_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            scrolled.add(self._cards_box)
            box.pack_start(scrolled, True, True, 0)
            return box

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
            self._mode_combo.append("active", "⚡ Tương tác nhanh (Sales / CS — hiện & báo sớm)")
            self._mode_combo.append("calm", "🌿 Cân bằng (Mặc định — gộp tin, không cướp phím)")
            self._mode_combo.append("deep_focus", "🔕 Tập trung sâu (Im lặng, chỉ lọt VIP/Khẩn)")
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

            form.pack_start(_heading("3. Ngoại lệ xuyên qua Tập trung (Breakthrough)"), False, False, 0)
            vip_lbl = Gtk.Label(label="Liên hệ / Nhóm VIP (cách nhau bởi dấu phẩy):")
            vip_lbl.set_xalign(0.0)
            self._vip_entry = Gtk.Entry()
            self._vip_entry.set_placeholder_text("vd: Sếp An, Mẹ, Khách VIP")
            form.pack_start(vip_lbl, False, False, 0)
            form.pack_start(self._vip_entry, False, False, 0)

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

            form.pack_start(_heading("4. Tóm tắt vào giờ nghỉ (Check-in Digest)"), False, False, 0)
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
            self.refresh_glance(force=True)

        def _on_save_settings(self, *_args: object) -> None:
            self.save_settings_from_form()
            self._save_status.get_style_context().add_class("uzalo-status-ok")
            self._save_status.set_text("✓ Đã lưu và áp dụng ngay")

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
                    f"⏱ Đang tạm yên lặng đến {until_str} (chỉ cuộc gọi VIP / gọi lặp khẩn được lọt qua)"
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
            self.refresh_glance(force=True)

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
            self.refresh_glance(force=True)

        def _on_filter_toggled(self, btn: Gtk.ToggleButton, filter_key: str) -> None:
            if not btn.get_active():
                if self._filter_key == filter_key:
                    btn.set_active(True)
                return
            self._filter_key = filter_key
            for key, other in self._filter_buttons.items():
                if key != filter_key and other.get_active():
                    other.set_active(False)
            self.refresh_glance(force=True)

        def _on_dismiss_item(self, _btn: object, item_id: str) -> None:
            inbox_store.dismiss_item(item_id)
            self.refresh_glance(force=True)

        def _on_open_item(self, _btn: object, item_id: str) -> None:
            inbox_store.dismiss_item(item_id)
            if callable(on_open_uzalo):
                on_open_uzalo()
            else:
                bring_main_uzalo_to_front()
            self.refresh_glance(force=True)

        def _on_dismiss_all(self, *_args: object) -> None:
            inbox_store.dismiss_all()
            self.refresh_glance(force=True)

        def refresh_glance(self, force: bool = False) -> None:
            self._sync_mode_header()
            items = inbox_store.list_items(include_dismissed=False)
            sig = f"{self._filter_key}:" + "|".join(
                f"{it['id']}:{it['count']}:{it['last_ts']}:{it['priority']}"
                for it in items
            )
            if not force and sig == self._last_inbox_sig:
                return
            self._last_inbox_sig = sig

            total = len(items)
            vip_cnt = sum(1 for it in items if it.get("priority") in ("critical", "vip"))
            missed_cnt = sum(1 for it in items if it.get("kind") == "missed_call")
            self._filter_buttons["all"].set_label(f"Tất cả ({total})")
            self._filter_buttons["vip_urgent"].set_label(f"VIP / Khẩn ({vip_cnt})")
            self._filter_buttons["missed_call"].set_label(f"Cuộc gọi nhỡ ({missed_cnt})")
            self._clear_all_btn.set_sensitive(total > 0)

            filtered = items
            if self._filter_key == "vip_urgent":
                filtered = [it for it in items if it.get("priority") in ("critical", "vip")]
            elif self._filter_key == "missed_call":
                filtered = [it for it in items if it.get("kind") == "missed_call"]

            for child in self._cards_box.get_children():
                self._cards_box.remove(child)

            if not filtered:
                empty = Gtk.Label(
                    label="Mọi thứ đang gọn gàng — không có tương tác nào đang chờ."
                )
                empty.set_line_wrap(True)
                empty.set_margin_top(48)
                empty.get_style_context().add_class("uzalo-muted")
                self._cards_box.pack_start(empty, False, False, 0)
                self._cards_box.show_all()
                return

            now_ts = int(time.time())
            for it in filtered:
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                card.get_style_context().add_class("uzalo-card")

                top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                prio = str(it.get("priority") or "normal")
                badge_text, badge_cls = PRIORITY_META.get(prio, ("TIN NHẮN", "prio-normal"))
                pill = Gtk.Label(label=badge_text)
                pill.get_style_context().add_class("uzalo-pill")
                pill.get_style_context().add_class(badge_cls)
                top.pack_start(pill, False, False, 0)

                sender_lbl = Gtk.Label()
                sender_lbl.set_markup(
                    f"<b>{GLib.markup_escape_text(str(it.get('sender') or 'UZalo'))}</b>"
                )
                sender_lbl.set_xalign(0.0)
                sender_lbl.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
                top.pack_start(sender_lbl, True, True, 0)

                cnt = int(it.get("count") or 1)
                if cnt > 1:
                    cnt_pill = Gtk.Label(label=f"{cnt} tin")
                    cnt_pill.get_style_context().add_class("uzalo-count-pill")
                    top.pack_start(cnt_pill, False, False, 0)

                time_lbl = Gtk.Label(
                    label=format_relative_time(int(it.get("last_ts") or now_ts), now_ts)
                )
                time_lbl.get_style_context().add_class("uzalo-muted")
                top.pack_end(time_lbl, False, False, 0)
                card.pack_start(top, False, False, 0)

                preview_text = str(it.get("preview") or "").strip()
                if preview_text:
                    prev_lbl = Gtk.Label(label=preview_text)
                    prev_lbl.set_xalign(0.0)
                    prev_lbl.set_line_wrap(True)
                    prev_lbl.set_max_width_chars(52)
                    card.pack_start(prev_lbl, False, False, 0)

                bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                reason_text = str(it.get("reason") or "")
                if reason_text:
                    rsn = Gtk.Label(label=reason_text)
                    rsn.set_xalign(0.0)
                    rsn.get_style_context().add_class("uzalo-muted")
                    bottom.pack_start(rsn, True, True, 0)
                else:
                    bottom.pack_start(Gtk.Box(), True, True, 0)

                item_id = str(it.get("id"))
                dismiss_btn = Gtk.Button(label="Bỏ qua")
                dismiss_btn.connect("clicked", self._on_dismiss_item, item_id)
                open_btn = Gtk.Button(label="Mở UZalo")
                open_btn.connect("clicked", self._on_open_item, item_id)
                bottom.pack_end(dismiss_btn, False, False, 0)
                bottom.pack_end(open_btn, False, False, 0)
                card.pack_start(bottom, False, False, 0)

                self._cards_box.pack_start(card, False, False, 0)

            self._cards_box.show_all()

    return _AttentionPanelController()


def run_attention_ui(
    initial_tab: str = "glance",
    *,
    config_dir: Path = CONFIG_DIR,
    inbox_path: Path = ATTENTION_INBOX_PATH,
) -> int:
    """Run single-instance GTK 3 Quick Glance & Focus Settings window."""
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
            self._requested_tab = initial_tab
            self._store = SettingsStore(config_dir=config_dir)
            self._inbox = InboxStore(path=inbox_path)
            self._icons = ensure_all_installed_icons()

        def do_startup(self) -> None:
            Gtk.Application.do_startup(self)
            gtk_settings = Gtk.Settings.get_default()
            if gtk_settings is not None:
                gtk_settings.set_property(
                    "gtk-application-prefer-dark-theme", self._store.settings.dark_mode
                )

            self._panel = build_attention_panel(
                settings_store=self._store,
                inbox_store=self._inbox,
                initial_tab=self._requested_tab,
            )
            win = Gtk.ApplicationWindow(
                application=self, title=f"{APP_NAME} — Điều phối Tập trung"
            )
            win.set_default_size(500, 620)
            try:
                win.set_icon_from_file(str(self._icons["png_128"]))
            except Exception:
                pass

            header = Gtk.HeaderBar()
            header.set_show_close_button(True)
            header.set_custom_title(self._panel.switcher)
            win.set_titlebar(header)
            win.add(self._panel.root)
            win.connect("key-press-event", self._on_key_press)
            self._window = win

            GLib.timeout_add(1500, self._on_tick)

        def _on_tick(self) -> bool:
            if self._panel is not None and self._window is not None and self._window.get_visible():
                if self._panel.stack.get_visible_child_name() == "glance":
                    self._panel.refresh_glance(force=False)
            return True

        def _on_key_press(self, _win: Gtk.Widget, event: Gdk.EventKey) -> bool:
            if event.keyval == Gdk.KEY_Escape:
                self.quit()
                return True
            return False

        def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
            args = command_line.get_arguments()
            tab = self._requested_tab
            if "settings" in args or "--settings" in args:
                tab = "settings"
            elif "glance" in args or "--glance" in args:
                tab = "glance"
            if self._panel is not None:
                self._panel.select_tab(tab)
            self.do_activate()
            return 0

        def do_activate(self) -> None:
            if self._window is not None:
                self._window.show_all()
                self._window.present()

    GLib.set_prgname("uzalo")
    GLib.set_application_name(APP_NAME)
    app = _AttentionUIApp()
    return app.run(["uzalo", initial_tab])


def run_attention_ui_smoke_test(
    *, config_dir: Path, inbox_path: Path
) -> bool:
    """Headlessly instantiate both tabs inside an unmapped Gtk.Window and assert clean construction."""
    os.environ.setdefault("GDK_BACKEND", "wayland,x11")
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    store = SettingsStore(config_dir=config_dir)
    inbox = InboxStore(path=inbox_path)
    inbox.record_event(
        item_id="msg:vip-tester",
        kind="message",
        priority="vip",
        sender="Tester VIP",
        preview="Kiểm tra giao diện Xem nhanh",
    )
    panel = build_attention_panel(
        settings_store=store, inbox_store=inbox, initial_tab="glance"
    )
    win = Gtk.Window()
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.pack_start(panel.switcher, False, False, 0)
    box.pack_start(panel.root, True, True, 0)
    win.add(box)
    box.show_all()
    panel.select_tab("settings")
    panel.save_settings_from_form()
    panel.select_tab("glance")
    assert panel.stack.get_visible_child_name() == "glance"
    win.destroy()
    return True


if __name__ == "__main__":
    req_tab = sys.argv[1] if len(sys.argv) > 1 else "glance"
    raise SystemExit(run_attention_ui(initial_tab=req_tab))
