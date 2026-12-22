# UZalo `v0.1.0` — Public Launch & Wave-B Growth Packet (Playbook `v3.1`)

> **Posture & Launch Tier:** **Active (`M1 -> Direct Public M3 -> M4/M5`)** · **`Public Launch`** — dogfooded daily on Ubuntu Wayland; publishing `v0.1.0` directly to GitHub with pre-loaded **Wave-B** rendered media, hub card spec, and channel distribution runbook ready to fire at `T-0`.
> **Quarantine Rule:** Wave A (GitHub repo/push/release) and Wave B (`1dragon.xyz` card sync, Ubuntu VN community share, X/LinkedIn posts) MUST stage separately via `/home/anhdhnguyen/code/onedragon/os/guardrails.py stage` and execute ONLY after explicit owner approval.

---

## 1. Canonical Release Brief & Baseline Counts

- **Product & Version:** `UZalo` (*Zalo cho Ubuntu*) · `v0.1.0` · MIT License.
- **Target Users:** Vietnamese developers, PMs, and knowledge workers using Ubuntu (Wayland/X11) daily who need reliable Zalo voice/video calling and calm chat without booting a 4–8 GB Windows VM.
- **Lived Friction Solved:** Running Zalo on Ubuntu usually forces an ugly trade-off — a heavy Windows VM (`4–8 GB` RAM), fragile Wine audio/mic setups, browser tabs that block voice/video calls, risky unofficial API libraries (`zca-js`), or raw AppImages that spawn blank black `znotification` boxes on Wayland, lose tray icons after GNOME screen lock, and drop outgoing `zcall` setups at 15 seconds.
- **First Observable Value:** Run `./install.sh` (zero `sudo`, SHA-256 verified) -> launch `uzalo` for native PipeWire/Opus calling + Wayland `zcap` + `fcitx5` Vietnamese typing, or `uzalo --web` for lightweight chat, and switch Attention Profiles (`active` / `calm` / `deep_focus`) from the tray or `uzalo --settings`.
- **Honest Limits:** Built for Ubuntu (Wayland/X11); unofficial MIT wrapper around official Zalo Web (`chat.zalo.me`) and the SHA-256-verified `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) Desktop AppImage; video calls require a V4L2/PipeWire webcam (`/dev/video*`).
- **Verified Feedback & Capture CTA:** `https://github.com/1dragon-xyz/uzalo/issues` (single feedback/bug/feature intake channel for `v0.1.0`; zero paywall/login friction).
- **Pre-Launch Baseline (`2026-12-21`):** `observed`: `1` owner daily dogfood · external Reach `0` · external Attempts `0` · external Confirmed Completions `0` · GitHub Stars/Issues `0`.

---

## 2. Rendered Launch Media Manifest (`G1` Item 5 / Wave B)

All launch media rendered locally (`$0` cloud SaaS, zero `ffmpeg zoompan` static-PNG slideshows; all social PNGs verified via `design-gate assets` -> `4/4 PASS, 0 FAIL, 0 SKIP`):

| Asset | Path | Spec & Role |
| :--- | :--- | :--- |
| **Master Vector Mark** | [assets/brand/mark.svg](../assets/brand/mark.svg) | Single-source `64×64` Quiet Slate squircle SVG (`#475569 -> #1E293B -> #0F172A`, `#0D9488` `U` accent) |
| **26.7s Launch Promo (`16:9`)** | [assets/demo/uzalo-v0.1.0-demo.mp4](../assets/demo/uzalo-v0.1.0-demo.mp4) | `1920×1080`, `30 fps`, H.264 `yuv420p` (`+faststart`), `G5` `HyperFrames` + `VieNeu-TTS` (`-14.3 LUFS / -1.7 dBTP`), real `2×` GTK 3 capture, `Q_det=100`, `6/6` Vision PASS |
| **26.7s Vertical Promo (`9:16`)** | [assets/demo/uzalo-v0.1.0-demo-9x16.mp4](../assets/demo/uzalo-v0.1.0-demo-9x16.mp4) | `1080×1920`, `30 fps`, `-14.3 LUFS`, `0` danger pixels inside `250/640/65/176px` Reels/Shorts/TikTok safe zones |
| **Lightweight Demo GIF** | [assets/demo/uzalo-v0.1.0-demo.gif](../assets/demo/uzalo-v0.1.0-demo.gif) | `640px` wide, `10 fps` 2-pass palette-optimized GIF (`~6.2 MB`) derived from `G5` `16:9` master for GitHub Release / README / forums |
| **WCAG 1.2 Captions** | [assets/demo/uzalo-v0.1.0-demo.vtt](../assets/demo/uzalo-v0.1.0-demo.vtt) | Audio-First time-synced Vietnamese WebVTT caption sidecar matching all 6 beats |
| **GitHub Social Card** | [store-assets/github-social-1280x640.png](../store-assets/github-social-1280x640.png) | `1280×640` flat RGB (`github-social` profile) |
| **Open Graph Card** | [store-assets/og-image-1200x630.png](../store-assets/og-image-1200x630.png) | `1200×630` flat RGB (`og-image` profile — also source for `1dragon.xyz` preview) |
| **X / Twitter Card** | [store-assets/x-card-1200x628.png](../store-assets/x-card-1200x628.png) | `1200×628` flat RGB (`x-card` profile) |
| **LinkedIn Card** | [store-assets/linkedin-card-1200x627.png](../store-assets/linkedin-card-1200x627.png) | `1200×627` flat RGB (`linkedin-card` profile) |

*Disclosure note (C2PA / Provenance):* Beat 1 (`0–3.66s`) uses a synthetic architectural `"6 GB VM"` visual metaphor (`Nano Banana 3` keyframe + watermark-free `Veo 3.1-Lite` `4s` I2V upscaled locally via `RelayVSR x2`); Beat 3 uses real `2×` Retina headless GTK 3 captures of `uzalo --settings` against an isolated temporary config directory (`0` personal chats); Beats 2/4/5/6 are deterministic `HyperFrames` UI demonstrations with `VieNeu-TTS` Vietnamese voiceover (`-14.3 LUFS`) and CC0 SFX/BGM.

---

## 3. Named Channel Distribution Runbook (`T-0` / `T+48h` — Wave B)

| Window | Channel | Target Audience | Media Attached | Copy Ref | Gate / Owner Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`T-0` (Wave A)** | GitHub `1dragon-xyz/uzalo` + Release `v0.1.0` | Ubuntu/Linux devs searching GitHub (`ubuntu`, `zalo`, `wayland`, `linux`, `pipewire`, `gtk3`) | `github-social-1280x640.png` + `uzalo-v0.1.0-demo.gif` | §4A | Outbox `uzalo-v0.1.0-github` |
| **`T-0` (Wave B-1)** | `1dragon.xyz` Hub (`#05` portfolio card) | Studio visitors & GitHub profile traffic | `og-image-1200x630.png` -> `/previews/uzalo.png` | §4E | `blocked_until: live_url` -> stage `1dragon-website-uzalo-card` |
| **`T-0` (Wave B-2)** | Ubuntu / Linux Vietnam communities (Facebook Ubuntu VN / Linux VN, Reddit `r/vozforums` / `r/linux`) | Vietnamese daily Ubuntu users stuck on Windows VM / browser Zalo | `uzalo-v0.1.0-demo.mp4` (or `.gif`) + GitHub link | §4B | Owner manual post after `live_url` (or Outbox approval) |
| **`T+4h` (Wave B-3)** | X (`@1dragon_xyz`) | Indie hackers / Linux desktop users | `uzalo-v0.1.0-demo.mp4` + `x-card-1200x628.png` (link in reply) | §4C | Stage / approve after `live_url` |
| **`T+24h` (Wave B-4)** | LinkedIn (`/in/anhdhnguyen`) | Vietnamese engineering & PM peers | `linkedin-card-1200x627.png` (or `.mp4`) | §4D | Stage / approve after `live_url` |
| **`T+48h`** | GitHub Issues triage + first blocker patch (`v0.1.1` if needed) | Early adopters reporting Ubuntu 22.04/24.04/X11 quirks | `uzalo --self-test` output | [bot-directive.md](./bot-directive.md) | Automated `48h` wakeup via `ship_gate.py register-release` |

---

## 4. Ready-to-Stage Copy (Lived-Friction, Natural VN & EN)

### A. GitHub `v0.1.0` Release Notes (Wave A)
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

### B. Cộng đồng Ubuntu / Linux Việt Nam (Wave B-2 — Natural VN)
```text
Mình dùng Ubuntu Wayland làm việc hằng ngày nhưng vẫn phải dùng Zalo gọi điện và nhắn tin với khách/gia đình. Chạy máy ảo Windows thì tốn 4–8 GB RAM, mở trình duyệt thì không gọi được, còn chạy AppImage thô thì dính hộp đen thông báo trên Wayland, khóa màn hình xong mất tray icon và hay tự ngắt cuộc gọi đi sau 15 giây.

Mình gom toàn bộ mấy bản vá dùng hằng ngày thành UZalo v0.1.0 (mã nguồn mở MIT, cài không cần sudo):
- 1 lệnh `uzalo` có cả chế độ Desktop Gọi Điện (PipeWire/Opus, ZaDark, gõ tiếng Việt fcitx5) lẫn chế độ Web Siêu Nhẹ (`uzalo --web`)
- Đã vá hộp đen `znotification` trên Wayland, tự phục hồi tray icon sau khi mở khóa GNOME, và nâng timeout gọi đi `zcall` lên 45s
- Tích hợp Attention Profiles (`active` / `calm` / `deep_focus` + `--snooze`): gộp thông báo vào Ubuntu Notification Center, bấm vào nhảy thẳng hội thoại, vẫn cho phép VIP / từ khóa khẩn / gọi lại 2 lần vượt chặn
- Không dùng bot/API trái phép, không telemetry, kiểm tra SHA-256 AppImage khi cài đặt, gỡ sạch bằng `./uninstall.sh`

Bản này mình mới mở public để nhận góp ý thực tế trên các bản Ubuntu khác nhau. Anh em dùng Ubuntu test thử có lỗi gì cứ mở Issue giúp mình tại: https://github.com/1dragon-xyz/uzalo
```

### C. X Post (`243` chars — `<= 280` verified; link in reply — Wave B-3)
```text
Using Zalo on Ubuntu Wayland meant choosing between a 6GB Windows VM, broken Wine audio, or browser tabs with no calls.

Open-sourced UZalo v0.1.0 (MIT, zero sudo): PipeWire calling, lightweight Web mode, Wayland fixes, and Focus profiles.
```
*Reply (`1` link):* `Open-source MIT repo + install guide (Ubuntu Wayland/X11, feedback welcome in Issues): https://github.com/1dragon-xyz/uzalo`

### D. LinkedIn Release Note (`172` char hook fold — Wave B-4)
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

### E. Ready-to-Ship `1dragon.xyz` Hub Card Spec (`blocked_until: live_url` — Wave B-1)
Target file: `/home/anhdhnguyen/code/1dragon-website/src/lib/portfolio-data.ts` (plus copy `store-assets/og-image-1200x630.png` -> `public/previews/uzalo.png`, bump `ARTIFACT_TABS` `all` `04->05` & `systems` `01->02`):

```ts
  {
    id: "#05",
    slug: "uzalo",
    category: "systems",
    protocol: "ubuntu://desktop",
    title: "UZalo (Zalo for Ubuntu)",
    status: "OSS // UBUNTU",
    statusTone: "cyan",
    imageSrc: "/previews/uzalo.png",
    imageAlt: "UZalo dual-mode Ubuntu desktop client for Zalo with Attention Profiles and CLI self-test",
    description:
      "Unofficial Ubuntu-native dual-mode client for Zalo combining PipeWire voice/video calling, lightweight WebKit2GTK chat, Wayland/GNOME stability patches, and Attention Profiles without sudo.",
    specs: [
      { label: "STACK", value: "Python // GTK 3 // Bash" },
      { label: "SURFACE", value: "Ubuntu Wayland & X11" },
      { label: "PRIVACY", value: "SHA-256 // Zero Telemetry" },
    ],
    architecture: [
      "Dual-mode launcher pairs SHA-256-verified native PipeWire/Opus calling with an ephemeral WebKit2GTK 4.1 Web Lite mode.",
      "Idempotent desktop patches suppress phantom Wayland znotification windows, recover tray icons after GNOME unlock, and extend zcall outgoing setup to 45s.",
      "Attention Profiles (active, calm, deep_focus, snooze) route silenced messages into persistent click-to-thread Ubuntu Notifications with VIP and repeat-call breakthrough.",
    ],
    links: [
      {
        label: "GITHUB SOURCE ->",
        href: "https://github.com/1dragon-xyz/uzalo",
        primary: true,
      },
      {
        label: "REPORT ISSUE ->",
        href: "https://github.com/1dragon-xyz/uzalo/issues",
      },
    ],
  },
```

---

## 5. Public Feedback Growth Accounting (`48h / 7d / 14d`)

Track strictly **`Reach -> Attempts -> Confirmed Completions`** (`unknown` stays `unknown`; stars/clones != completions):

| Window | Version | Channel | Reach | Attempts | Confirmed Completions | Issues / Feedback | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 0 (Wave A)** | `v0.1.0` | GitHub `1dragon-xyz/uzalo` | `0` | `0` | `0` | `0` | Publish via Outbox `uzalo-v0.1.0-github` |
| **Day 0 (Wave B)** | `v0.1.0` | `1dragon.xyz` + Ubuntu VN + X + LinkedIn | `0` | `0` | `0` | `0` | Fire immediately after `live_url` confirms |
| **48h Check** | `v0.1.0` | GitHub + Ubuntu VN share | `unknown` | `unknown` | `unknown` | `[check]` | Fix broken install/README blocker immediately |
| **7d Check** | `v0.1.0` | GitHub Issues + replies | `unknown` | `unknown` | `unknown` | `[count]` | Triage #1 Ubuntu distro/Wayland issue into `v0.1.1` |
| **14d Retro** | `v0.1.0` | All channels | `unknown` | `unknown` | `unknown` | `[count]` | Log confirmed completions in `GROWTH_PLAN.md` + run `/learn` ratchet |
