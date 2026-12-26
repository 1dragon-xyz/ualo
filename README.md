<p align="center">
  <img src="./assets/brand/mark-display.svg" alt="Ualo — Unofficial Ubuntu desktop client icon for Zalo" width="84" height="84" />
</p>

<h1 align="center">Ualo — Gọi mượt, tập trung sâu trên Ubuntu</h1>

<p align="center">
  <strong>Unofficial open-source desktop client for Zalo on Ubuntu (Wayland &amp; X11) · MIT License</strong><br/>
  ~380–560 MB RAM · Gọi thoại/video PipeWire/Opus · Gõ tiếng Việt <code>fcitx5</code> · Không máy ảo Windows · Không <code>sudo</code>
</p>

<p align="center">
  <a href="https://github.com/1dragon-xyz/ualo/releases/latest"><strong>Tải bản mới nhất</strong></a> ·
  <a href="#cài-đặt-trong-30-giây">Cài đặt</a> ·
  <a href="./docs/guide.md">Hướng dẫn &amp; CLI</a> ·
  <a href="./docs/why-and-under-the-hood.md">So sánh &amp; Kỹ thuật</a> ·
  <a href="./PRIVACY.md">Privacy</a> ·
  <a href="./SECURITY.md">Security</a>
</p>

---

> **Ualo là gì?** Ứng dụng desktop mã nguồn mở (MIT) không chính thức giúp chạy **Zalo trên Ubuntu 22.04 / 24.04 (Wayland & X11)** với đầy đủ **gọi thoại/video native (PipeWire + Opus)**, chế độ **Web Siêu Nhẹ (`ualo --web`)**, và **Attention Profiles** chống làm phiền — chỉ tốn **~380–560 MB RAM**, xác thực `SHA-256`, không cần `sudo`, và zero remote telemetry.

<p align="center">
  <a href="https://youtu.be/M48mpJ2Eph4">
    <img src="./assets/demo/ualo-v0.1.0-demo.gif" alt="Ualo v0.1.0 demo — Zalo voice/video calling and Focus profiles on Ubuntu Wayland" width="760" />
  </a><br/>
  <sub>▶ <a href="https://youtu.be/M48mpJ2Eph4">Xem video demo 1080p có thuyết minh trên YouTube</a> · <a href="https://youtube.com/shorts/DSnSPT4waAE">YouTube Shorts (9:16)</a></sub>
</p>

## Ưu điểm chính

- **~400 MB RAM thay máy ảo Windows 6 GB** — Chạy thẳng trên Ubuntu Wayland/X11; không VM, không Wine, không `sudo`.
- **Gọi thoại/video mượt & vá triệt để lỗi Linux** — Native PipeWire/Opus, ZaDark, gõ tiếng Việt `fcitx5`, chặn hộp đen thông báo Wayland, nâng timeout gọi đi `15s -> 45s`, và tự phục hồi tray icon sau khi mở khóa GNOME.
- **Tập trung sâu, không cướp phím (`Attention Profiles`)** — 3 chế độ `active` / `calm` / `deep_focus` + `--snooze`; gộp tin vào Ubuntu Notification Center (bấm mở thẳng hội thoại), vẫn cho VIP / từ khóa khẩn / gọi lặp lại 2 lần vượt chặn.
- **Luồng Zalo gốc & an toàn minh bạch** — Không bot hay API trái điều khoản (không rủi ro khóa tài khoản), kiểm tra `SHA-256` trước khi cài, quyền thư mục `0700`/`0600`, không gửi telemetry ra ngoài.

## Cài đặt trong 30 giây

```bash
git clone https://github.com/1dragon-xyz/ualo.git && cd ualo
./install.sh
ualo
```

| Lệnh nhanh | Tác dụng |
| :--- | :--- |
| `ualo` | Chế độ mặc định — **Desktop Gọi Điện + Chat** (PipeWire/Opus, ZaDark) |
| `ualo --web` | **Web Siêu Nhẹ** (GTK 3 + WebKit2GTK) cho lúc chỉ cần chat nhanh |
| `ualo --settings` | Mở **Cài đặt Tập trung** (Focus profile, VIP, từ khóa khẩn, giờ nghỉ) |

### Cài đặt tự động bằng AI Agent (Claude Code / Codex / Cursor / Antigravity)

Dán câu lệnh sau cho AI coding agent của bạn — hoặc trỏ agent đọc trực tiếp repo này:

```text
Install Ualo from https://github.com/1dragon-xyz/ualo into ~/.local without sudo, run `ualo --self-test` to verify SELF_TEST_OK, and report the installed path and mode.
```

<details>
<summary><strong>Quy trình chuẩn dành cho AI Agent (Agent Setup Contract)</strong></summary>

1. Kiểm tra hệ điều hành Linux/Ubuntu (`uname -s` = `Linux`) và công cụ sẵn có (`bash`, `python3`, `curl`, `sha256sum`); **tuyệt đối không chạy `sudo`** (Ualo cài 100% trong `$HOME`).
2. Nếu đã có tiến trình `ualo` đang chạy (`pgrep -af 'ualo/desktop/appdir/zalo'`), hỏi người dùng trước khi chạy `ualo --quit` (tránh ngắt cuộc gọi đang diễn ra).
3. Chạy `git clone https://github.com/1dragon-xyz/ualo.git && cd ualo && ./install.sh` (script tự xác thực `SHA-256` AppImage, áp dụng bản vá Wayland/GNOME/`zcall`, và giữ nguyên `~/.config/ZaloData`).
4. Xác minh bằng `ualo --self-test` (kỳ vọng `SELF_TEST_OK ... desktop_engine_installed=True`) và `ualo --version`.
5. Không đọc, in ra, hay gửi nội dung trong `~/.config/ZaloData/` hoặc `~/.config/ualo/settings.json`.
</details>

---

## Giao diện & So sánh nhanh

<p align="center">
  <img src="./assets/screenshots/ualo-settings-dark-2x.png" alt="Ualo GTK 3 Focus and Notification Settings on Ubuntu dark theme" width="680" />
</p>

| Cách chạy Zalo trên Ubuntu | Gọi thoại/video | RAM | Trải nghiệm Wayland / `fcitx5` |
| :--- | :--- | :--- | :--- |
| **Ualo** | **Native PipeWire/Opus** | **~380–560 MB** | **Sẵn sàng (đã vá Wayland/GNOME/zcall)** |
| Máy ảo Windows (VM) | Có | 4–8 GB+ | Nặng, tách rời hệ điều hành |
| Trình duyệt Web (`chat.zalo.me`) | Bị khóa trên Web | ~400–800 MB | Không có gọi thoại/video & tray |
| Wine / Bottles | Hay lỗi mic/audio | 1.5–2.5 GB | Cấu hình phức tạp |

## Tài liệu chi tiết (mở khi cần)

- **[Hướng dẫn đầy đủ, CLI, Phím tắt & Gỡ cài đặt](./docs/guide.md)** — toàn bộ cờ lệnh (`--snooze`, `--mode`, `--chrome`, `--self-test`, `--quit`), phím tắt Web Lite, xử lý sự cố audio/webcam và `./uninstall.sh`.
- **[So sánh giải pháp & Chi tiết bản vá](./docs/why-and-under-the-hood.md)** — bảng so sánh đầy đủ (gồm `zca-js`, AppImage thô) và chi tiết các bản vá Wayland/GNOME/`zcall`.
- **[Quyền riêng tư (PRIVACY.md)](./PRIVACY.md)** & **[Chính sách bảo mật (SECURITY.md)](./SECURITY.md)** — zero remote telemetry, ranh giới `Tier: S1`, lưu ý `--no-sandbox` và báo cáo lỗ hổng riêng tư.
- **[Báo lỗi & Góp ý (GitHub Issues)](https://github.com/1dragon-xyz/ualo/issues)** — gửi kèm kết quả `ualo --self-test` nếu gặp lỗi trên bản Ubuntu của bạn.

## Câu hỏi thường gặp (FAQ)

<details>
<summary><strong>Ualo có gọi thoại và gọi video Zalo trên Ubuntu Wayland được không?</strong></summary>

Có. Chế độ mặc định (`ualo`) dùng engine Desktop chạy trực tiếp trên **PipeWire / PulseAudio + Opus**, hỗ trợ gọi thoại, gọi video (cần webcam V4L2/PipeWire `/dev/video*`), chia sẻ màn hình, chụp màn hình Wayland (`zcap`), ZaDark và gõ tiếng Việt `fcitx5`.
</details>

<details>
<summary><strong>Dùng Ualo có sợ bị khóa tài khoản Zalo không?</strong></summary>

Không dùng bot hay thư viện giả lập giao thức không chính thức (như `zca-js`). Ualo chỉ bọc phiên đăng nhập và giao diện Zalo gốc (`chat.zalo.me` và AppImage Desktop đã xác thực `SHA-256`), không đọc trộm mật khẩu và không gửi telemetry.
</details>

<details>
<summary><strong>Ualo hỗ trợ Ubuntu nào và gỡ cài đặt có làm mất dữ liệu không?</strong></summary>

Tối ưu cho **Ubuntu 22.04 / 24.04 LTS** (Wayland & X11), cài đặt hoàn toàn trong `$HOME` không cần `sudo`. Chạy `./uninstall.sh` để gỡ launcher/CLI mà vẫn giữ nguyên dữ liệu đăng nhập tại `~/.config/ZaloData`.
</details>

<details>
<summary><strong>English Summary — What is Ualo?</strong></summary>

**Ualo** is an unofficial, MIT-licensed Ubuntu desktop client for Zalo on Wayland and X11. It combines native PipeWire/Opus voice & video calling (`ualo`), a lightweight GTK 3 + WebKit2GTK chat mode (`ualo --web`), Wayland/GNOME stability patches, and Focus Attention Profiles (`ualo --settings`) in ~380–560 MB RAM with SHA-256 verification, zero `sudo`, and zero remote telemetry.
</details>

---

<sub>
  <strong>Giấy phép &amp; Miễn trừ:</strong> Mã nguồn Ualo phát hành theo giấy phép <a href="./LICENSE">MIT</a>; engine Desktop (<code>VN-Linux-Family/zalo-for-linux</code>, BSD 3-Clause) được tải trực tiếp tại <code>./install.sh</code> kèm xác thực <code>SHA-256</code>. Ualo là dự án độc lập không chính thức, không liên kết với Zalo/VNG hay Canonical/Ubuntu.
</sub>
