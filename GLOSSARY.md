# GLOSSARY.md — Ualo

Canonical EN/VN terms shared across product UI (`uzalo/ui_attention.py`, tray menu, CLI), [README.md](./README.md), [DESIGN.md](./DESIGN.md), and release copy.

| Canonical Term | Vietnamese UI / Docs Label | Meaning & Boundaries |
| :--- | :--- | :--- |
| **Ualo** | **Ualo** (*for Zalo on Ubuntu*) | Independent, unofficial Ubuntu desktop client for Zalo. Never `"official Zalo"`, `"Zalo chính thức"`, `"Chính chủ 100%"`, or legacy `UZalo` / `zalo-lite`. |
| **Desktop Call Mode** (`ualo` / `--desktop`) | **Chế độ Desktop Gọi Điện** | Default mode running the SHA-256-verified `VN-Linux-Family/zalo-for-linux` AppDir with PipeWire/Opus calling, ZaDark, Wayland `zcap`, `fcitx5`, and Ualo patches. |
| **Web Lite Mode** (`ualo --web`) | **Chế độ Web Siêu Nhẹ** | Lightweight GTK 3 + WebKit2GTK 4.1 wrapper around `chat.zalo.me` with PC-banner cleanup, clipboard paste, Focus Mode, and quick handoff to Desktop calling. |
| **Chrome Fallback** (`ualo --chrome`) | **Chế độ Chrome dự phòng** | Isolated Google Chrome `--app` profile fallback when native WebKit2GTK is unavailable. |
| **Attention Profile** (`--mode`) | **Chế độ chú ý** | User-selected interruption policy across Desktop & Web: `active` (**Tương tác nhanh**), `calm` (**Cân bằng**, default), `deep_focus` (**Tập trung sâu**). |
| **Snooze** (`--snooze <min>`) | **Tạm yên lặng** | Temporary silence window (`30m`, `1h`, or until next check-in time) without permanently switching the saved Attention Profile. |
| **Breakthrough** | **Ưu tiên vượt chặn** | Controlled exceptions that still alert during `calm` / `deep_focus`: VIP contacts/groups (diacritic-insensitive), urgent keywords, and repeat calls (`2` calls within `3` minutes). |
| **Check-in Digest** | **Tóm tắt giờ nghỉ** | Scheduled break-time summary (`11:30, 15:00, 17:30` default) grouping silenced messages/missed calls. |
| **Ubuntu Notification Center** | **Thông báo Ubuntu** | Persistent per-conversation native Ubuntu notifications; clicking a card focuses Ualo and opens that thread. |
| **Focus Mode** (`Ctrl+Shift+M`) | **Chế độ Tập trung (Web)** | Hides the far-left navigation rail in Web Lite Mode to maximize reading/typing space. |
| **Self-Test** (`ualo --self-test`) | **Kiểm tra nhanh hệ thống** | Built-in diagnostic verifying WebView, Tray, Settings, and `desktop_engine_installed=True` (`SELF_TEST_OK`). |
