# UZalo `v0.1.0` — Public Release, Brand & Growth Kit

> **Posture:** **Active Public Release (`M1 -> Direct Public M3`)** — dogfooded daily on Ubuntu Wayland; publishing `v0.1.0` directly to GitHub to gather real Ubuntu user feedback (`48h / 7d / 14d` checkpoints).
> **Quarantine Rule:** Every external action below (GitHub repo creation/push/release, `1dragon.xyz` card sync, or community/social share) MUST stage separately via `/home/anhdhnguyen/code/onedragon/os/guardrails.py stage` and wait for explicit owner approval.

---

## 1. Canonical Release Brief (Single Source for All Surfaces)

- **Product & Version:** `UZalo` (*Zalo cho Ubuntu*) · `v0.1.0` · MIT License.
- **Target Users:** Vietnamese developers, PMs, and knowledge workers using Ubuntu (Wayland/X11) daily who need reliable Zalo voice/video calling and calm chat without booting a 4–8 GB Windows VM.
- **Lived Friction Solved:** Running Zalo on Ubuntu usually forces an ugly trade-off — a heavy Windows VM (`4–8 GB` RAM), fragile Wine audio/mic setups, browser tabs that block voice/video calls, risky unofficial API libraries (`zca-js`), or raw AppImages that spawn blank black `znotification` boxes on Wayland, lose tray icons after GNOME screen lock, and drop outgoing `zcall` setups at 15 seconds.
- **First Observable Value:** Run `./install.sh` (zero `sudo`, SHA-256 verified) -> launch `uzalo` for native PipeWire/Opus calling + Wayland `zcap` + `fcitx5` Vietnamese typing, or `uzalo --web` for lightweight chat, and switch Attention Profiles (`active` / `calm` / `deep_focus`) from the tray or `uzalo --settings`.
- **Honest Limits:** Built for Ubuntu (Wayland/X11); unofficial MIT wrapper around official Zalo Web (`chat.zalo.me`) and the SHA-256-verified `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) Desktop AppImage; video calls require a V4L2/PipeWire webcam (`/dev/video*`).
- **Single Feedback Channel:** `https://github.com/1dragon-xyz/uzalo/issues`

---

## 2. Ready-to-Stage Copy (Lived-Friction, Natural VN & EN)

### A. GitHub `v0.1.0` Release Notes
```markdown
## UZalo v0.1.0 — Zalo cho Ubuntu (Desktop Gọi Điện + Web Siêu Nhẹ + Attention Profiles)

Bản phát hành công khai đầu tiên sau quá trình dùng hằng ngày (dogfooding) trên Ubuntu Wayland — giải quyết trực tiếp các lỗi thực tế khi dùng Zalo trên Linux mà không cần máy ảo Windows hay quyền `sudo`.

### Có gì trong `v0.1.0`
- **Dual-Mode trong 1 lệnh `uzalo`:**
  - `uzalo` / `uzalo --desktop`: Chế độ Desktop Gọi Điện native (PipeWire/PulseAudio + Opus, ZaDark, E2EE, `zcap` Wayland, gõ tiếng Việt `fcitx5`, ~380–560 MB RAM).
  - `uzalo --web`: Chế độ Web Siêu Nhẹ (GTK 3 + WebKit2GTK 4.1, chặn banner tải PC, `Ctrl+V` dán ảnh, Focus Mode `Ctrl+Shift+M`, nút chuyển nhanh sang gọi điện).
  - `uzalo --chrome`: Chế độ dự phòng Google Chrome `--app` profile riêng.
- **Bản vá ổn định thực tế cho Ubuntu Wayland/GNOME:**
  - Chặn cửa sổ thông báo rỗng `znotification.html` gây hộp đen trên Wayland và chuẩn hóa điều hướng cửa sổ chính.
  - Nâng timeout thiết lập cuộc gọi đi `zcall` từ `15s -> 45s`, chuẩn hóa cổng P2P, bỏ cảnh báo giả `"Kết nối không ổn định"` khi đang đổ chuông.
  - Tự phục hồi icon khay hệ thống sau khi GNOME mở khóa màn hình và dọn sạch `app-uzalo-*.scope` khi chạy `uzalo --quit`.
- **Attention Profiles (Điều phối tập trung):** 3 chế độ `active` (Tương tác nhanh), `calm` (Cân bằng — mặc định, không cướp phím), `deep_focus` (Tập trung sâu) + `--snooze`, gộp tin vào Ubuntu Notification Center (bấm thẻ mở thẳng hội thoại), Breakthrough cho VIP / từ khóa khẩn / gọi lặp lại 2 lần trong 3 phút, và Tóm tắt giờ nghỉ.
- **An toàn & cài đặt gọn sạch:** Xác thực SHA-256 AppImage trước khi giải nén, thư mục cấu hình quyền `0700`/`0600`, zero telemetry (xem `PRIVACY.md`), không cần `sudo`, gỡ gọn bằng `./uninstall.sh`.

### Cài đặt nhanh (5 bước)
1. Clone repo: `git clone https://github.com/1dragon-xyz/uzalo.git && cd uzalo`
2. Cài đặt (không cần `sudo`): `./install.sh`
3. Kiểm tra hệ thống: `uzalo --self-test` (kỳ vọng `SELF_TEST_OK`)
4. Chạy mặc định (có gọi điện): `uzalo` (hoặc `uzalo --web` chỉ chat)
5. Tuỳ chỉnh tập trung: `uzalo --settings`

### Giấy phép & Góp ý
- Mã nguồn UZalo theo giấy phép MIT; engine Desktop (`VN-Linux-Family/zalo-for-linux`, BSD 3-Clause) tải trực tiếp khi cài đặt và kiểm tra SHA-256.
- UZalo là dự án độc lập không chính thức, không liên kết với Zalo/VNG hay Canonical/Ubuntu.
- Mọi lỗi trên máy Ubuntu của bạn hoặc đề xuất cải tiến xin gửi tại [GitHub Issues](https://github.com/1dragon-xyz/uzalo/issues).
```

### B. Cộng đồng Ubuntu / Linux Việt Nam (Facebook / Reddit / Forum — Natural VN)
```text
Mình dùng Ubuntu Wayland làm việc hằng ngày nhưng vẫn phải dùng Zalo gọi điện và nhắn tin với khách/gia đình. Chạy máy ảo Windows thì tốn 4–8 GB RAM, mở trình duyệt thì không gọi được, còn chạy AppImage thô thì dính hộp đen thông báo trên Wayland, khóa màn hình xong mất tray icon và hay tự ngắt cuộc gọi đi sau 15 giây.

Mình gom toàn bộ mấy bản vá dùng hằng ngày thành UZalo v0.1.0 (mã nguồn mở MIT, cài không cần sudo):
- 1 lệnh `uzalo` có cả chế độ Desktop Gọi Điện (PipeWire/Opus, ZaDark, gõ tiếng Việt fcitx5) lẫn chế độ Web Siêu Nhẹ (`uzalo --web`)
- Đã vá hộp đen `znotification` trên Wayland, tự phục hồi tray icon sau khi mở khóa GNOME, và nâng timeout gọi đi `zcall` lên 45s
- Tích hợp Attention Profiles (`active` / `calm` / `deep_focus` + `--snooze`): gộp thông báo vào Ubuntu Notification Center, bấm vào nhảy thẳng hội thoại, vẫn cho phép VIP / từ khóa khẩn / gọi lại 2 lần vượt chặn
- Không dùng bot/API trái phép, không telemetry, kiểm tra SHA-256 AppImage khi cài đặt, gỡ sạch bằng `./uninstall.sh`

Bản này mình mới mở public để nhận góp ý thực tế trên các bản Ubuntu khác nhau. Anh em dùng Ubuntu test thử có lỗi gì cứ mở Issue giúp mình tại: https://github.com/1dragon-xyz/uzalo
```

### C. X Post (`243` chars — `<= 280` verified; link goes in reply!)
```text
Using Zalo on Ubuntu Wayland meant choosing between a 6GB Windows VM, broken Wine audio, or browser tabs with no calls.

Open-sourced UZalo v0.1.0 (MIT, zero sudo): PipeWire calling, lightweight Web mode, Wayland fixes, and Focus profiles.
```
*Reply (`1` link):* `Open-source MIT repo + install guide (Ubuntu Wayland/X11, feedback welcome in Issues): https://github.com/1dragon-xyz/uzalo`

### D. LinkedIn Release Note (`172` char hook fold; zero engagement bait)
```text
Daily-driving Ubuntu Wayland while working in Vietnam means solving Zalo without burning 6 GB of RAM on a Windows VM or losing voice calls in a browser tab.

After dogfooding my own patches for weeks, I'm open-sourcing UZalo v0.1.0 (MIT, zero sudo):
• Dual-mode CLI: native PipeWire/Opus Desktop calling (`uzalo`) + lightweight WebKit2GTK chat (`uzalo --web`)
• Real Wayland/GNOME fixes: suppressed blank `znotification` popups, GNOME lock-screen tray recovery, and 45s `zcall` outgoing setup timeout
• Attention Profiles (`active` / `calm` / `deep_focus` + snooze): quiet Ubuntu Notification Center thread cards with VIP/repeat-call breakthrough
• SHA-256 verified upstream AppImage install, 0700/0600 private dirs, zero telemetry, official Zalo sessions only

Releasing publicly now to gather real-world feedback across Ubuntu setups.

Repo & quickstart: https://github.com/1dragon-xyz/uzalo
```

### E. `1dragon.xyz` Portfolio Card Sync (`blocked_until: live_url`)
- Wait until `https://github.com/1dragon-xyz/uzalo` is live, then stage a separate `1dragon-website-uzalo-card` Outbox update linking the live GitHub URL with honest subtitle: *"Ubuntu-native dual-mode Zalo client with PipeWire calling, Wayland fixes, and Attention Profiles (MIT)."*

---

## 3. 30s Editorial Demo Video Storyboard (Optional Follow-Up on Live GUI)

Capture over real Ubuntu Wayland desktop (`16:9`, `-14 LUFS`, WCAG 1.2 captions, zero mockup bezels):

| # | Beat | Scale / Framing | Move | Cut | Length | VO / Caption (`<= 10` words) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Macro Hook** | Terminal showing `6.2 GB` Windows VM vs `420 MB` UZalo | Tight zoom | — | `3.0s` | Dùng Zalo trên Ubuntu không cần bật máy ảo nặng. |
| 2 | **Wide Context** | Terminal running `./install.sh` -> SHA-256 OK -> `uzalo` launches | Clean scroll | Hard cut (`0s`) | `4.5s` | Cài một lệnh không cần sudo, xác thực SHA-256 sẵn. |
| 3 | **Close Proof** | GTK `uzalo --settings` switching `calm` -> `deep_focus` + VIP rule | Click toggle | Hard cut (`0s`) | `3.5s` | Chọn chế độ Tập trung sâu, chỉ ưu tiên VIP. |
| 4 | **Wide Proof** | Ubuntu Notification Center card -> click jumps directly into thread | Live click | Hard cut (`0s`) | `5.0s` | Gom thông báo gọn, bấm là mở đúng hội thoại. |
| 5 | **Close Payoff** | Quick switch `uzalo --web` + native calling status ready | Instant toggle | Hard cut (`0s`) | `4.5s` | Vừa gọi điện native vừa có chế độ Web nhẹ. |
| 6 | **Closing CTA** | UZalo squircle mark + `github.com/1dragon-xyz/uzalo` (MIT) | Calm hold | Hard cut (`0s`) | `5.5s` | Mã nguồn mở MIT cho Ubuntu, tải ngay trên GitHub. |

---

## 4. Public Feedback Growth Accounting (`48h / 7d / 14d`)

Track strictly **`Reach -> Attempts -> Confirmed Completions`** (`unknown` stays `unknown`; stars/clones != completions):

| Window | Version | Channel | Reach | Attempts | Confirmed Completions | Issues / Feedback | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 0 (Publish)** | `v0.1.0` | GitHub `1dragon-xyz/uzalo` | `0` | `0` | `0` | `0` | Publish via Outbox approval `uzalo-v0.1.0-github` |
| **48h Check** | `v0.1.0` | GitHub + Ubuntu VN share | `unknown` | `unknown` | `unknown` | `[check]` | Fix broken install/README blocker immediately |
| **7d Check** | `v0.1.0` | GitHub Issues + replies | `unknown` | `unknown` | `unknown` | `[count]` | Triage #1 Ubuntu distro/Wayland issue into `v0.1.1` |
| **14d Retro** | `v0.1.0` | All channels | `unknown` | `unknown` | `unknown` | `[count]` | Log confirmed completions in `GROWTH_PLAN.md` + run `/learn` ratchet |
