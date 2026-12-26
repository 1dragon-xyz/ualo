# Ualo `v0.1.0` — Public Launch & Wave-B Growth Packet (Playbook `v3.4`)

> **Posture & Launch Tier:** **Active (`M1 -> Direct Public M3 -> M4/M5`)** · **`Public Launch`** — dogfooded daily on Ubuntu Wayland; flipping existing private repo `github.com/1dragon-xyz/ualo` to public and releasing `v0.1.0` with locked **`Ualo` Option `C`** optical logo, Brand-Safe `<h1>` social cards (`Hook A`), and `G5` audio-first promo media ready to fire at `T-0`.
> **Two-Wall Safety Rule:** Wave A (flip `1dragon-xyz/ualo` private->public, push tag & publish release) and Wave B (`1dragon.xyz` card sync, Ubuntu VN community share, X/LinkedIn posts) execute ONLY after explicit interactive owner chat `APPROVE`; unattended timers stay strictly read-only/draft-only.

---

## 1. Canonical Release Brief & Baseline Counts

- **Product & Version:** `Ualo` (*for Zalo on Ubuntu*) · `v0.1.0` · MIT License.
- **Target Users:** Vietnamese developers, PMs, and knowledge workers using Ubuntu (Wayland/X11) daily who need reliable Zalo voice/video calling and calm chat without booting a 4–8 GB Windows VM.
- **Lived Friction Solved:** Running Zalo on Ubuntu usually forces an ugly trade-off — a heavy Windows VM (`4–8 GB` RAM), fragile Wine audio/mic setups, browser tabs that block voice/video calls, risky unofficial API libraries (`zca-js`), or raw AppImages that spawn blank black `znotification` boxes on Wayland, lose tray icons after GNOME screen lock, and drop outgoing `zcall` setups at 15 seconds.
- **First Observable Value:** Run `./install.sh` (zero `sudo`, SHA-256 verified) -> launch `ualo` for native PipeWire/Opus calling + Wayland `zcap` + `fcitx5` Vietnamese typing, or `ualo --web` for lightweight chat, and switch Attention Profiles (`active` / `calm` / `deep_focus`) from the tray or `ualo --settings`.
- **Honest Limits:** Built for Ubuntu (Wayland/X11); independent unofficial MIT wrapper around original Zalo Web (`chat.zalo.me`) and the SHA-256-verified `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) Desktop AppImage; video calls require a V4L2/PipeWire webcam (`/dev/video*`).
- **Verified Feedback & Capture CTA:** `https://github.com/1dragon-xyz/ualo/issues` (single feedback/bug/feature intake channel for `v0.1.0`; zero paywall/login friction).
- **Pre-Launch Baseline (`2026-12-23`):** `observed`: `1` owner daily dogfood · external Reach `0` · external Attempts `0` · external Confirmed Completions `0` · GitHub Stars/Issues `0`.

---

## 2. Rendered Launch Media Manifest (`G1` Item 5 / Wave B)

All launch media rendered locally (`$0` cloud SaaS, zero `ffmpeg zoompan` static-PNG slideshows; logo & cards pass `gate0.py q_det=100` and `design-gate assets` -> `4/4 PASS, 0 FAIL, 0 SKIP`):

| Asset | Path | Spec & Role |
| :--- | :--- | :--- |
| **Optical Brand Marks (`Option C`)** | [assets/brand/mark-display.svg](../assets/brand/mark-display.svg), [mark-micro.svg](../assets/brand/mark-micro.svg), [mark-symbolic.svg](../assets/brand/mark-symbolic.svg), [mark-unread.svg](../assets/brand/mark-unread.svg) | 4 synchronized G2 superellipse acoustic-wave `U` SVGs (`Luminous Teal` `#14B8A6 -> #0F766E -> #115E59` + `#2DD4BF` keyline, `q_det=100`, `pass^3`) |
| **Real `2×` GTK Settings Capture** | [assets/screenshots/ualo-settings-dark-2x.png](../assets/screenshots/ualo-settings-dark-2x.png) | Clean `2×` headless GTK 3 capture displaying `"Ualo — Cài đặt Tập trung & Thông báo"` titlebar (`0` personal data) |
| **Launch Promo (`16:9`)** | [assets/demo/ualo-v0.1.0-demo.mp4](../assets/demo/ualo-v0.1.0-demo.mp4) | `1920×1080`, `30 fps`, H.264 `yuv420p` (`+faststart`), `G5` `HyperFrames` + `VieNeu-TTS` (`-14 LUFS`), `Ualo` Option `C` branding, `Q_det=100` |
| **Vertical Promo (`9:16`)** | [assets/demo/ualo-v0.1.0-demo-9x16.mp4](../assets/demo/ualo-v0.1.0-demo-9x16.mp4) | `1080×1920`, `30 fps`, `-14 LUFS`, `0` danger pixels inside `250/640/65/176px` Reels/Shorts/TikTok safe zones |
| **Lightweight Demo GIF** | [assets/demo/ualo-v0.1.0-demo.gif](../assets/demo/ualo-v0.1.0-demo.gif) | Palette-optimized GIF derived from `G5` `16:9` master for GitHub Release / README / forums |
| **WCAG 1.2 Captions** | [assets/demo/ualo-v0.1.0-demo.vtt](../assets/demo/ualo-v0.1.0-demo.vtt) | Audio-First time-synced Vietnamese WebVTT caption sidecar matching all 6 beats |
| **GitHub Social Card** | [store-assets/github-social-1280x640.png](../store-assets/github-social-1280x640.png) | `1280×640` flat RGB (`Hook A` Brand-Safe `<h1>`, basalt surface, real `2×` cropped GTK UI, `q_det=100`) |
| **Open Graph Card** | [store-assets/og-image-1200x630.png](../store-assets/og-image-1200x630.png) | `1200×630` flat RGB (`og-image` profile — also source for `1dragon.xyz` preview) |
| **X / Twitter Card** | [store-assets/x-card-1200x628.png](../store-assets/x-card-1200x628.png) | `1200×628` flat RGB (`x-card` profile) |
| **LinkedIn Card** | [store-assets/linkedin-card-1200x627.png](../store-assets/linkedin-card-1200x627.png) | `1200×627` flat RGB (`linkedin-card` profile) |

*Disclosure note (C2PA / Provenance):* Beat 1 uses a synthetic architectural `"6 GB VM"` visual metaphor (`Nano Banana 3` keyframe + watermark-free `Veo 3.1-Lite` I2V upscaled locally via `RelayVSR x2`); Beat 3 uses real `2×` Retina headless GTK 3 captures of `ualo --settings` against an isolated temporary config directory (`0` personal chats); Beats 2/4/5/6 are deterministic `HyperFrames` UI demonstrations with `VieNeu-TTS` Vietnamese voiceover (`-14 LUFS`) and CC0 SFX/BGM.

---

## 3. Named Channel Distribution Runbook (`T-0` / `T+48h` — Wave B)

| Window | Channel | Target Audience | Media Attached | Copy Ref | Gate / Owner Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`T-0` (Wave A)** | GitHub `1dragon-xyz/ualo` + Release `v0.1.0` | Ubuntu/Linux devs searching GitHub (`ubuntu`, `zalo`, `wayland`, `linux`, `pipewire`, `gtk3`) | `github-social-1280x640.png` + `ualo-v0.1.0-demo.gif` | §4A | Interactive owner chat `APPROVE` (flip `1dragon-xyz/ualo` private->public + push/release `v0.1.0`) |
| **`T-0` (Wave B-1)** | `1dragon.xyz` Hub (`#05` portfolio card) | Studio visitors & GitHub profile traffic | `og-image-1200x630.png` -> `/previews/ualo.png` | §4E | `blocked_until: live_url` -> interactive owner chat `APPROVE` (`1dragon.xyz` card sync) |
| **`T-0` (Wave B-2)** | Ubuntu / Linux Vietnam communities (Facebook Ubuntu VN / Linux VN, Reddit `r/vozforums` / `r/linux`) | Vietnamese daily Ubuntu users stuck on Windows VM / browser Zalo | `ualo-v0.1.0-demo.mp4` (or `.gif`) + GitHub link | §4B | Owner manual post after `live_url` (interactive chat `APPROVE`) |
| **`T+4h` (Wave B-3)** | X (`@1dragon_xyz`) | Indie hackers / Linux desktop users | `ualo-v0.1.0-demo.mp4` + `x-card-1200x628.png` (link in reply) | §4C | Interactive owner chat `APPROVE` after `live_url` |
| **`T+24h` (Wave B-4)** | LinkedIn (`/in/anhdhnguyen`) | Vietnamese engineering & PM peers | `linkedin-card-1200x627.png` (or `.mp4`) | §4D | Interactive owner chat `APPROVE` after `live_url` |
| **`T+24h` (Wave B-5)** | YouTube (`16:9` Search + `9:16` Shorts, maker channel) | Ubuntu/Linux VN searchers + evergreen README embed (`"cài zalo trên ubuntu"`, `"zalo ubuntu wayland"`) | `ualo-v0.1.0-demo.mp4` + `.vtt` (`16:9`), `ualo-v0.1.0-demo-9x16.mp4` + `.vtt` (`9:16`), `github-social-1280x640.png` (thumb) | §4F | Upload `16:9` first (with `.vtt`), link Shorts via Related Video, then embed YouTube URL in `README.md` |
| **`T+48h`** | GitHub Issues triage + first blocker patch (`v0.1.1` if needed) | Early adopters reporting Ubuntu 22.04/24.04/X11 quirks | `ualo --self-test` output | [bot-directive.md](./bot-directive.md) | Automated `48h` wakeup via `ship_gate.py register-release` |

---

## 4. Ready-to-Approve Copy (Lived-Friction, Natural VN & EN)

### A. GitHub `v0.1.0` Release Notes (Wave A)
```markdown
## Ualo v0.1.0 — Gọi mượt, tập trung sâu trên Ubuntu (for Zalo on Ubuntu)

Bản phát hành công khai đầu tiên sau quá trình dùng hằng ngày (dogfooding) trên Ubuntu Wayland — giải quyết trực tiếp các lỗi thực tế khi dùng Zalo trên Linux mà không cần máy ảo Windows hay quyền `sudo`.

### Có gì trong `v0.1.0`
- **Dual-Mode trong 1 lệnh `ualo`:**
  - `ualo` / `ualo --desktop`: Chế độ Desktop Gọi Điện native (PipeWire/PulseAudio + Opus, ZaDark, E2EE, `zcap` Wayland, gõ tiếng Việt `fcitx5`, ~380–560 MB RAM).
  - `ualo --web`: Chế độ Web Siêu Nhẹ (GTK 3 + WebKit2GTK 4.1, chặn banner tải PC, `Ctrl+V` dán ảnh, Focus Mode `Ctrl+Shift+M`, nút chuyển nhanh sang gọi điện).
  - `ualo --chrome`: Chế độ dự phòng Google Chrome `--app` profile riêng.
- **Bản vá ổn định thực tế cho Ubuntu Wayland/GNOME:**
  - Chặn cửa sổ thông báo rỗng `znotification.html` gây hộp đen trên Wayland và chuẩn hóa điều hướng cửa sổ chính.
  - Nâng timeout thiết lập cuộc gọi đi `zcall` từ `15s -> 45s`, chuẩn hóa cổng P2P, bỏ cảnh báo giả `"Kết nối không ổn định"` khi đang đổ chuông.
  - Tự phục hồi icon khay hệ thống sau khi GNOME mở khóa màn hình và dọn sạch `app-ualo-*.scope` khi chạy `ualo --quit`.
- **Attention Profiles (Điều phối tập trung):** 3 chế độ `active` (Tương tác nhanh), `calm` (Cân bằng — mặc định, không cướp phím), `deep_focus` (Tập trung sâu) + `--snooze`, gộp tin vào Ubuntu Notification Center (bấm thẻ mở thẳng hội thoại), Breakthrough cho VIP / từ khóa khẩn / gọi lặp lại 2 lần trong 3 phút, và Tóm tắt giờ nghỉ.
- **An toàn & cài đặt gọn sạch:** Xác thực SHA-256 AppImage trước khi giải nén, thư mục cấu hình quyền `0700`/`0600`, zero remote telemetry (xem `PRIVACY.md`), không cần `sudo`, gỡ gọn bằng `./uninstall.sh`.

### Cài đặt nhanh (5 bước)
1. Clone repo: `git clone https://github.com/1dragon-xyz/ualo.git && cd ualo`
2. Cài đặt (không cần `sudo`): `./install.sh`
3. Kiểm tra hệ thống: `ualo --self-test` (kỳ vọng `SELF_TEST_OK`)
4. Chạy mặc định (có gọi điện): `ualo` (hoặc `ualo --web` chỉ chat)
5. Tuỳ chỉnh tập trung: `ualo --settings`

### Giấy phép & Góp ý
- Mã nguồn Ualo theo giấy phép MIT; engine Desktop (`VN-Linux-Family/zalo-for-linux`, BSD 3-Clause) tải trực tiếp khi cài đặt và kiểm tra SHA-256.
- Ualo là dự án độc lập không chính thức, không liên kết với Zalo/VNG hay Canonical/Ubuntu.
- Mọi lỗi trên máy Ubuntu của bạn hoặc đề xuất cải tiến xin gửi tại [GitHub Issues](https://github.com/1dragon-xyz/ualo/issues).
```

### B. Cộng đồng Ubuntu / Linux Việt Nam (Wave B-2 — Natural VN)
```text
Mình dùng Ubuntu Wayland làm việc hằng ngày nhưng vẫn phải dùng Zalo gọi điện và nhắn tin với khách/gia đình. Chạy máy ảo Windows thì tốn 4–8 GB RAM, mở trình duyệt thì không gọi được, còn chạy AppImage thô thì dính hộp đen thông báo trên Wayland, khóa màn hình xong mất tray icon và hay tự ngắt cuộc gọi đi sau 15 giây.

Mình gom toàn bộ mấy bản vá dùng hằng ngày thành Ualo v0.1.2 (mã nguồn mở MIT, cài không cần sudo):
- 1 lệnh `ualo` có cả chế độ Desktop Gọi Điện (PipeWire/Opus, ZaDark, gõ tiếng Việt fcitx5) lẫn chế độ Web Siêu Nhẹ (`ualo --web`)
- Đã vá hộp đen `znotification` trên Wayland, tự phục hồi tray icon sau khi mở khóa GNOME, và nâng timeout gọi đi `zcall` lên 45s
- Tích hợp Attention Profiles (`active` / `calm` / `deep_focus` + `--snooze`): gộp thông báo vào Ubuntu Notification Center, bấm vào nhảy thẳng hội thoại, vẫn cho phép VIP / từ khóa khẩn / gọi lại 2 lần vượt chặn
- Không dùng bot/API trái phép, không gửi telemetry ra ngoài, kiểm tra SHA-256 AppImage khi cài đặt, gỡ sạch bằng `./uninstall.sh`

Bản này mình mới mở public để nhận góp ý thực tế trên các bản Ubuntu khác nhau. Anh em dùng Ubuntu test thử, xem hướng dẫn cài & link GitHub/Issues góp ý giúp mình tại: https://github.com/1dragon-xyz/ualo
```

### C. X Post (`241` chars — `<= 280` verified; link in reply — Wave B-3)
```text
Using Zalo on Ubuntu Wayland meant choosing between a 6GB Windows VM, broken Wine audio, or browser tabs with no calls.

Open-sourced Ualo v0.1.2 (MIT, zero sudo): PipeWire calling, lightweight Web mode, Wayland fixes, and Focus profiles.
```
*Reply (`1` link):* `Open-source MIT repo + install guide (for Zalo on Ubuntu Wayland/X11, feedback welcome in Issues): https://github.com/1dragon-xyz/ualo`

### D. LinkedIn Release Note (`172` char hook fold — Wave B-4)
```text
Daily-driving Ubuntu Wayland while working in Vietnam means solving Zalo without burning 6 GB of RAM on a Windows VM or losing voice calls in a browser tab.

After dogfooding my own patches for weeks, I'm open-sourcing Ualo v0.1.2 (MIT, zero sudo):
• Dual-mode CLI: native PipeWire/Opus Desktop calling (`ualo`) + lightweight WebKit2GTK chat (`ualo --web`)
• Real Wayland/GNOME fixes: suppressed blank `znotification` popups, GNOME lock-screen tray recovery, and 45s `zcall` outgoing setup timeout
• Attention Profiles (`active` / `calm` / `deep_focus` + snooze): quiet Ubuntu Notification Center thread cards with VIP/repeat-call breakthrough
• SHA-256 verified upstream AppImage install, 0700/0600 private dirs, zero remote telemetry, original Zalo client sessions only

Releasing publicly now to gather real-world feedback across Ubuntu setups.

Repo & quickstart: https://github.com/1dragon-xyz/ualo
```

### E. Ready-to-Ship `1dragon.xyz` Hub Card Spec (`blocked_until: live_url` — Wave B-1)
Target file: `portfolio-hub/src/lib/portfolio-data.ts` (plus copy `store-assets/og-image-1200x630.png` -> `public/previews/ualo.png`, bump `ARTIFACT_TABS` `all` `04->05` & `systems` `01->02`):

```ts
  {
    id: "#05",
    slug: "ualo",
    category: "systems",
    protocol: "ubuntu://desktop",
    title: "Ualo (for Zalo on Ubuntu)",
    status: "OSS // UBUNTU",
    statusTone: "cyan",
    imageSrc: "/previews/ualo.png",
    imageAlt: "Ualo dual-mode Ubuntu desktop client for Zalo with Attention Profiles",
    description:
      "Unofficial Ubuntu-native dual-mode client for Zalo combining PipeWire voice/video calling, lightweight WebKit2GTK chat, Wayland/GNOME stability patches, and Attention Profiles without sudo.",
    specs: [
      { label: "STACK", value: "Python // GTK 3 // Bash" },
      { label: "SURFACE", value: "Ubuntu Wayland & X11" },
      { label: "PRIVACY", value: "SHA-256 // Zero Remote Telemetry" },
    ],
    architecture: [
      "Dual-mode launcher pairs SHA-256-verified native PipeWire/Opus calling with an ephemeral WebKit2GTK 4.1 Web Lite mode.",
      "Idempotent desktop patches suppress phantom Wayland znotification windows, recover tray icons after GNOME unlock, and extend zcall outgoing setup to 45s.",
      "Attention Profiles (active, calm, deep_focus, snooze) route silenced messages into persistent click-to-thread Ubuntu Notifications with VIP and repeat-call breakthrough.",
    ],
    links: [
      {
        label: "GITHUB SOURCE ->",
        href: "https://github.com/1dragon-xyz/ualo",
        primary: true,
      },
      {
        label: "REPORT ISSUE ->",
        href: "https://github.com/1dragon-xyz/ualo/issues",
      },
    ],
  },
```

### F. YouTube Release Demo (`16:9` Search + `9:16` Shorts — Wave B-5, Live `2026-12-25`)
- **Live `16:9`:** `https://youtu.be/M48mpJ2Eph4`
- **Live `9:16` Shorts:** `https://youtube.com/shorts/DSnSPT4waAE`

#### 1) YouTube Video Ngang `16:9` (Punchy USP + 30s Install + Links — Zero `<`/`>`)
- **Video:** `assets/demo/ualo-v0.1.0-demo.mp4` · **CC:** `assets/demo/ualo-v0.1.0-demo.vtt` · **Thumbnail:** `store-assets/github-social-1280x640.png`

**Title (`<= 100` chars):**
```text
Ualo v0.1.0 — Cài Zalo trên Ubuntu Wayland gọi điện mượt, ~400 MB RAM, không VM (MIT)
```

**Description (ngắn gọn, tập trung USP + cài đặt):**
```text
Cài Ualo (mã nguồn mở MIT): https://github.com/1dragon-xyz/ualo

Chạy Zalo trên Ubuntu Wayland/X11 không cần máy ảo Windows 6GB, không Wine, không sudo:
• Gọi thoại/video mượt (PipeWire/Opus) + gõ tiếng Việt fcitx5 chỉ ~400 MB RAM
• Chế độ Tập trung (Attention Profiles): gom thông báo, không cướp phím, vẫn cho VIP & gọi gấp vượt chặn
• 1 lệnh 2 chế độ: gọi điện (`ualo`) hoặc Web siêu nhẹ chỉ chat (`ualo --web`)
• Luồng Zalo gốc (không bot/API trái phép), kiểm tra SHA-256, zero remote telemetry

Cài đặt trong 30 giây:
git clone https://github.com/1dragon-xyz/ualo.git && cd ualo
./install.sh
ualo

Xem thêm khi cần:
• Hướng dẫn CLI & phím tắt: https://github.com/1dragon-xyz/ualo/blob/master/docs/guide.md
• So sánh VM/Wine/Web & chi tiết kỹ thuật: https://github.com/1dragon-xyz/ualo/blob/master/docs/why-and-under-the-hood.md
• Quyền riêng tư & bảo mật: https://github.com/1dragon-xyz/ualo/blob/master/PRIVACY.md
• Báo lỗi / góp ý: https://github.com/1dragon-xyz/ualo/issues

Dự án mã nguồn mở độc lập (MIT), không liên kết với Zalo/VNG hay Canonical/Ubuntu.
#ubuntu #zalo #linux #wayland #opensource #ualo
```

**Tags:**
```text
cài zalo trên ubuntu, zalo ubuntu, zalo linux, zalo ubuntu wayland, zalo gọi điện ubuntu, ualo, ubuntu vietnam, linux desktop vietnam, pipewire zalo, fcitx5 zalo, open source ubuntu
```

**Pinned Comment:**
```text
Mã nguồn mở MIT & hướng dẫn cài 30 giây (không cần sudo): https://github.com/1dragon-xyz/ualo
Anh em dùng Ubuntu 22.04 / 24.04 gặp lỗi gì cứ mở Issue hoặc comment bên dưới nhé!
```

#### 2) YouTube Shorts `9:16` (`https://youtube.com/shorts/DSnSPT4waAE` — gắn Related Video về `https://youtu.be/M48mpJ2Eph4`)
**Shorts Title:**
```text
Ubuntu vẫn gánh 6GB VM chỉ để gọi Zalo? Thử Ualo (MIT, ~400 MB RAM) #ubuntu #linux #zalo
```

**Shorts Description (siêu gọn):**
```text
Chạy Zalo trên Ubuntu Wayland/X11 chỉ ~400 MB RAM — gọi thoại/video mượt, có chế độ Tập trung, không máy ảo Windows, không sudo (MIT).

Cài trong 30 giây từ GitHub: 1dragon-xyz/ualo (hoặc bấm Related Video để xem bản đầy đủ & link bấm trực tiếp).
#ubuntu #zalo #linux #wayland #opensource #shorts
```

**Shorts Pinned Comment:**
```text
Tìm GitHub: 1dragon-xyz/ualo — cài 30 giây không cần sudo (hoặc bấm Related Video phía trên để mở link trực tiếp).
```

---

## 5. Public Feedback Growth Accounting (`48h / 7d / 14d`)

Track strictly **`Reach -> Attempts -> Confirmed Completions`** (`unknown` stays `unknown`; stars/clones != completions):

| Window | Version | Channel | Reach | Attempts | Confirmed Completions | Issues / Feedback | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 0 (Wave A)** | `v0.1.0` | GitHub `1dragon-xyz/ualo` | `0` | `0` | `0` | `0` | Flip public & publish via interactive owner chat `APPROVE` |
| **Day 0 (Wave B)** | `v0.1.0` | `1dragon.xyz` + Ubuntu VN + X + LinkedIn | `0` | `0` | `0` | `0` | Fire immediately after `live_url` confirms |
| **48h Check** | `v0.1.0` | GitHub + Ubuntu VN share | `unknown` | `unknown` | `unknown` | `[check]` | Fix broken install/README blocker immediately |
| **7d Check** | `v0.1.0` | GitHub Issues + replies | `unknown` | `unknown` | `unknown` | `[count]` | Triage #1 Ubuntu distro/Wayland issue into `v0.1.1` |
| **14d Retro** | `v0.1.0` | All channels | `unknown` | `unknown` | `unknown` | `[count]` | Log confirmed completions in `GROWTH_PLAN.md` + run `/learn` ratchet |

---

## 6. AlternativeTo Listing Packet

- **Name:** `Ualo`
- **Tagline:** `Unofficial open-source Ubuntu desktop client for Zalo with PipeWire calling and Focus profiles`
- **Official Website:** `https://1dragon.xyz/#act-ualo`
- **Source / GitHub:** `https://github.com/1dragon-xyz/ualo`
- **Alternative to:** `Zalo`, `Zalo Web`
- **Platforms:** `Linux` (Ubuntu 22.04 / 24.04 Wayland & X11)
- **License:** `Open Source (MIT)` · **Price:** `Free`
- **Tags:** `ubuntu`, `linux`, `wayland`, `pipewire`, `messaging`, `voice-call`, `focus-mode`, `open-source`
- **Icon / Assets:**
  - Icon: [assets/brand/mark-display.svg](../assets/brand/mark-display.svg)
  - Screenshot: [assets/screenshots/ualo-settings-dark-2x.png](../assets/screenshots/ualo-settings-dark-2x.png)
  - Banner: [store-assets/github-social-1280x640.png](../store-assets/github-social-1280x640.png)

### Description
```text
Ualo is an unofficial, MIT-licensed desktop client for Zalo on Ubuntu (Wayland and X11) designed to replace heavy Windows VMs, brittle Wine audio setups, and call-less browser tabs.

Key capabilities:
- Dual-mode CLI (`ualo`): native PipeWire/Opus voice and video calling, ZaDark, Wayland capture (`zcap`), and `fcitx5` Vietnamese typing (~380-560 MB RAM), plus a lightweight GTK 3 + WebKit2GTK chat mode (`ualo --web`).
- Practical Ubuntu Wayland/GNOME stability fixes: suppresses blank `znotification` popup boxes, restores the GNOME tray icon after screen unlock, extends outgoing `zcall` setup timeout from 15s to 45s, and keeps silent incoming calls answerable.
- Attention Profiles (`active`, `calm`, `deep_focus`, plus `--snooze`): coalesces chat notifications into persistent click-to-thread Ubuntu Notification Center cards without stealing keyboard focus, with breakthrough rules for VIP contacts, urgent keywords, and repeat calls (2 within 3 minutes).
- Privacy and install hygiene: zero `sudo` user-local install, `0700`/`0600` private directories, SHA-256 verification of the upstream `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) AppImage downloaded at install time, zero remote telemetry (local-only bounded counters, disable via `APP_NO_TELEMETRY=1`), and original Zalo sessions only (no bots or unofficial protocol emulation).

Independent open-source project under the MIT License; not affiliated with Zalo/VNG or Canonical/Ubuntu.
```
