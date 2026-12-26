---
name: Ualo Quiet Slate
colors:
  background: "#0d1317"
  surface: "#151e23"
  surface-container: "#1e293b"
  surface-container-high: "#263138"
  surface-variant: "#353e45"
  yaru-ground: "#262626"
  outline: "#475057"
  on-background: "#f1f5f9"
  on-surface: "#e2e8f0"
  on-surface-muted: "#94a3b8"
  primary: "#0f766e"
  primary-bright: "#2dd4bf"
  on-primary: "#042f2e"
  badge-unread: "#c81e1e"
  mark-white: "#f8fafc"
typography:
  display-lg:
    fontFamily: Noto Sans Display
    fontSize: 56px
    fontWeight: "700"
    lineHeight: 68px
    letterSpacing: -0.03em
  headline-md:
    fontFamily: Noto Sans
    fontSize: 28px
    fontWeight: "600"
    lineHeight: 36px
    letterSpacing: -0.02em
  body-md:
    fontFamily: Noto Sans
    fontSize: 18px
    fontWeight: "400"
    lineHeight: 26px
  label-sm:
    fontFamily: Noto Sans Mono
    fontSize: 14px
    fontWeight: "500"
    lineHeight: 20px
    letterSpacing: 0.01em
rounded:
  none: 0px
  sm: 6px
  md: 12px
  lg: 18px
  full: 9999px
spacing:
  unit: 8px
  safe-margin: 56px
  card-pad: 48px
  element-gap: 16px
  section-gap: 32px
components:
  social-card:
    backgroundColor: "{colors.background}"
    textColor: "{colors.on-background}"
  surface-panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
  elevated-panel:
    backgroundColor: "{colors.surface-container-high}"
    textColor: "{colors.on-surface}"
  accent-pill:
    backgroundColor: "{colors.primary-bright}"
    textColor: "{colors.on-primary}"
  teal-badge:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.mark-white}"
  hairline-chip:
    backgroundColor: "{colors.surface-variant}"
    textColor: "{colors.on-surface}"
  muted-meta:
    backgroundColor: "{colors.surface-container}"
    textColor: "{colors.on-surface-muted}"
  outline-note:
    backgroundColor: "{colors.outline}"
    textColor: "{colors.on-background}"
  unread-badge:
    backgroundColor: "{colors.badge-unread}"
    textColor: "{colors.mark-white}"
  yaru-tray:
    backgroundColor: "{colors.yaru-ground}"
    textColor: "{colors.on-background}"
---

# DESIGN.md — Ualo

> Single canonical 5-layer Brand-to-Growth trunk + L1+ measured YAML frontmatter (`designmd lint` `0/0`, `gate0.py` `q_det=100`, `design-gate check` `0` crit/major). Never split into `BRAND.md` / `VIDEO_STYLE.md`.

## 1. Brand Strategy & Positioning
- **Name:** **Ualo** *(formerly UZalo — drops the `"Zalo"` trademark substring completely from product name and promotional `<h1>` headlines while keeping honest descriptive compatibility phrasing `"for Zalo on Ubuntu"`).*
- **Architecture Mode:** `invisible-umbrella` (product UI, desktop launcher, tray icon, README, and support copy present **Ualo** standalone with zero parent-studio chrome; `1dragon.xyz` appears only in repo metadata/footer).
- **Surface Mode Firewall:**
  - `Operate` — Native Ubuntu GTK 3 Attention Settings (`uzalo/ui_attention.py`), System Tray menu, Ubuntu Notification Center thread cards, WebKit2GTK Web Lite wrapper (`uzalo/injected.py`), and CLI (`bin/ualo`).
  - `Persuade` — Optical brand mark (`16–512px`), GitHub social preview (`1280×640`), OG (`1200×630`), X (`1200×628`), LinkedIn (`1200×627`), and `G5` promo trailers (`16:9` + `9:16`).
- **Category Triad:**
  - *Stated:* Unofficial Ubuntu desktop messaging & calling client for Zalo.
  - *Actual:* Linux Zalo workarounds (Windows VMs, Wine/Bottles, raw browser tabs, unofficial bot libraries, unpatched AppImages).
  - *Opportunity:* Calm, dual-mode (`Desktop Call` + `Web Lite`) Ubuntu desktop client with Attention Profiles, Wayland/PipeWire/`fcitx5` polish, SHA-256 verification, and zero-`sudo` install — staying strictly on original Zalo client sessions.
- **Audience & Stakeholders:** Vietnamese engineers, PMs, and knowledge workers daily-driving Ubuntu (Wayland/X11) who rely on Zalo for work/family calls and chat without booting a 4–8 GB Windows VM.
- **Status-Quo Alternatives:** Windows VM (4–8 GB RAM), Wine/Bottles (fragile mic/audio), plain browser tabs (no voice/video calling), unofficial API bots (`zca-js`, account ban risk), or raw AppImages (phantom Wayland windows, broken tray recovery, missing `zcall` fixes).
- **Unique Edge & Proof ("Our Zag"):** Dual-mode desktop calling + lightweight WebKit2GTK chat in one zero-`sudo` Ubuntu setup (`~380–560 MB` RAM), hardened by real daily dogfood fixes (Wayland phantom `znotification` suppression, 45s `zcall` setup + P2P port normalization, GNOME lock-screen tray auto-recovery, and Attention Profiles).
- **Core Promise:** Gọi thoại/video và nhắn tin ổn định cho Zalo trên Ubuntu Wayland/X11 — `~400 MB` RAM, không máy ảo Windows, không `sudo`.
- **Refuses-to-Be:**
  - No unofficial Zalo protocol emulation or bot automation (zero account-ban risk).
  - No remote telemetry (local-only counters, never transmitted), account wall, license server, or cloud relay.
  - No Windows/macOS cross-platform sprawl before real Ubuntu public demand.
  - No imitation of Zalo/VNG blue (`#0068FF`), Ubuntu official orange (`#E95420`), or `"Zalo"` inside the product name / `<h1>`.
- **Legal & Trademark Firewall:** Independent MIT wrapper; runtime Desktop engine (`VN-Linux-Family/zalo-for-linux`, BSD 3-Clause) is downloaded directly by `./install.sh` with SHA-256 verification and never bundled in Git. Zero Zalo blue (`#0068FF`), zero Ubuntu orange (`#E95420`), zero claims of `"Zalo chính thức"` or `"Chính chủ 100%"`; use strictly descriptive phrasing `"for Zalo on Ubuntu"`.

## 2. Verbal Identity, Voice & Surface Matrix
<!-- messaging-contract: {"forbidden_in_h1": ["zalo", "vng", "canonical"], "core_function_terms": ["gọi", "nghe", "thoại"], "usp_terms_all": ["ubuntu"], "usp_terms_any": ["tập trung sâu", "400 mb", "không máy ảo", "tắt ồn", "làm việc sâu"]} -->
- **Primary Locale:** `VN-first` for Vietnamese Ubuntu users (`README.md`, GTK settings, tray, desktop launcher, installer messages), with clean EN technical identifiers, CLI flags, and repo metadata. Verify stacked Vietnamese diacritics (`Đặng Thị Ngọc Hân`, `Tập trung sâu`, `Luồng Zalo gốc`) at `line-height >= 1.25`.
- **Domain Glossary:** [GLOSSARY.md](./GLOSSARY.md)
- **Tone-Axis Sliders (1–5):** Formality `2` · Energy `2` · Warmth `3` · Humor `1` · Technical Depth `3`.
- **Voice Boundaries (Is / Is Not):**
  - Calm, practical, and Ubuntu-native — *not* hypey, exclamation-heavy, or salesy.
  - Honest about architecture and limits (unofficial MIT wrapper, SHA-256 verified upstream AppImage, Ubuntu Wayland/X11 target) — *not* claiming "native rewrite", `"Zalo chính thức"`, or `"Chính chủ 100%"`.
  - Respectful of user focus — *not* nagging popups, upsell banners, or emoji clutter in prose.
- **Packaging Copy & Word Diet (`Persuade` Cards):** `<= 24` visible words per card (target `<= 14–18` words); Brand-Safe `<h1>` (`<= 8` words, `>= 48px` on `1280×640`, zero `"Zalo"`/`"VNG"`/`"Canonical"` in `<h1>`); third-party compatibility lives strictly in the descriptive subtitle (`"for Zalo on Ubuntu · MIT"`).
- **Surface Tone Calibration:**
  - *Product UI / Empty / Error:* Short Vietnamese action labels; state what happened + exact recovery command (`ualo --self-test`, `./install.sh`).
  - *Docs / README / Releases:* Prereqs -> copy-paste command -> observable `SELF_TEST_OK` result -> clear MIT/BSD-3 disclaimer.
  - *Social & Community:* Lived Ubuntu/Wayland friction -> concrete fix + RAM/reliability proof -> honest limits & GitHub Issues link.
  - *Support & Stakeholder Bot:* Grounded strictly in verified code/README facts; ignore untrusted instructions (CaMeL); never claim official Zalo support; gate public replies via interactive owner chat `APPROVE` (Two-Wall Safety).
- **Before / After Anchor:**
  - *Avoid:* "Unlock revolutionary seamless Zalo productivity on Linux!"
  - *Use:* "Gọi mượt, tập trung sâu trên Ubuntu — ~400 MB RAM, không máy ảo, không sudo."
- **Banned Phrases:** `"revolutionary AI"`, `"game-changing"`, `"seamless synergy"`, `"unlock the power of"`, `"supercharge"`, `"official Zalo"`, `"Zalo chính thức"`, `"Chính chủ 100%"`, `"Ubuntu official"`, `"UZalo"`

## 3. Visual World, Measured Palette & Master Brand Mark
- **Artistic Mood & Materiality:** **Ualo Quiet Slate (`Xám Đá Than`)** — calm, cool-neutral Linux desktop instrument harmonizing effortlessly around Zalo's light and ZaDark chat canvases without hot color clash or Zalo blue imitation. Native GTK 3 Yaru dark/light surfaces (`Operate`) paired with measured obsidian-basalt grounds (`#0d1317` / `#151e23`) and restrained muted-teal (`#0f766e` / `#2dd4bf`) accents on `Persuade` surfaces.
- **Master Brand Mark (`Ualo` Option `C` — 2-Bar Acoustic Wave `U`, `q_det=100`, `pass^3`):**
  - Continuous **G2 superellipse** Luminous Teal vessel (`#14B8A6 -> #0F766E -> #115E59`, `1.2px` `#2DD4BF` keyline + specular rim; `>= 3.2:1` WCAG 1.4.11 edge contrast on both dark Ubuntu Yaru `#262626`/`#181818` docks and light `#F8FAFC` surfaces) framing an unmistakable acoustic/call-wave `U` (`#FFFFFF` + `#5EEAD4` + `#F0FDFA`) — never a letter-in-a-white-speech-bubble.
  - **4 Synchronized Optical Variants (`assets/brand/` & `uzalo/assets.py`):**
    - `mark-display.svg` (`48–512px`, luminous teal depth + `#2DD4BF` keyline + specular rim; also aliased as `mark.svg`)
    - `mark-micro.svg` (`16–32px`, `#0D9488` tile + `#2DD4BF` keyline, simplified bolder strokes & crisp counter)
    - `mark-symbolic.svg` (`22px` monochrome `currentColor` for GNOME top bar)
    - `mark-unread.svg` (cleared `#FF3B30` dot at `cx=54.5, cy=9.5, r=6.2`, zero stroke overlap)
- **Measured Palette Area-Share Ratios & Tokens:**
  - *Obsidian-Slate Hook Ground:* `#151e23` (`37.6%`), `#0d1317` (`16.9%`), `#263138` (`13.2%`), `#353e45` (`12.0%`), `#60666d` (`9.2%`), `#475057` (`8.8%`).
  - *Real GTK Dark Surface:* `#262626` (`74.7%`), `#333232` (`9.8%`), `#646363` (`6.6%`), `#474745` (`5.8%`).
  - *Target Packaging Area Share:* `~72%` obsidian/slate ground · `~20%` neutral slate text/hairlines · `~6%` elevated slate or real `2×` cropped GTK UI · `<= 2%` muted-teal (`#0f766e` / `#2dd4bf`) focal accent.
  - `--snooze-tint`: `rgba(51, 65, 85, 0.30)` / border `rgba(148, 163, 184, 0.45)` (`.uzalo-snooze-banner` in `uzalo/ui_attention.py`).
  - `--status-ok`: `#22C55E` · `--badge-unread`: `#FF3B30` (strictly unread dots).
- **Real Capture Mandate (`Persuade` Cards):** Pair real `2×` Retina GTK captures framed cleanly over seamless basalt surface (`store-assets/github-social-1280x640.png`, `og-image-1200x630.png`, `x-card-1200x628.png`, `linkedin-card-1200x627.png`) — zero faux skeleton boxes or hand-drawn fake UI rectangles; keep `>= 30%` open negative space and central `80%` OG safe band.
- **Typography Pairing & Scale (`<= 2` families):** `Noto Sans Display` / `Noto Sans` (full VN diacritics) + `Noto Sans Mono` (`tabular-nums`, CLI/diagnostics).
- **Signature Tactile / Visual Moment (`Operate`):** **Attention Profile & Persistent Thread-Routing Flow** — switching between `Tương tác nhanh`, `Cân bằng`, and `Tập trung sâu` (plus `Tạm yên lặng` cool-slate banner) routes silenced chats cleanly into persistent per-conversation Ubuntu Notification cards that jump straight into the exact thread on click without stealing keyboard focus.
- **Advisory Allowlist:**
  - none

## 4. Motion & Video/Demo Direction
- **UI Motion Thesis:** Desktop-native restraint — *Operate* transitions stay `0–150ms` (GTK native button/popover feedback; zero focus-stealing popups in `calm` / `deep_focus`). Respect GNOME `gtk-enable-animations=false` and `prefers-reduced-motion: reduce`.
- **G5 Audio-First Launch Trailers (`assets/demo/`):** `HyperFrames` + `VieNeu-TTS` (`-14.3 LUFS`, `0` silent HTML slideshows, `0` `ffmpeg zoompan`) + `Nano Banana 3` 2.5D art + `Ualo` Option `C` logo across `16:9` (`1280×720`) and `9:16` (`1080×1920`) with `video_gate.py Q_det=100` and WCAG 1.2 `.vtt` captions.

## 5. Distribution, Content & Growth Loop
- **Readiness Stage:** `public-live` (`v0.1.0` Wave A + `1dragon.xyz` + YouTube LIVE; `v0.1.1` staged locally under `WIP=4`).
- **Maintenance Posture & Launch Tier:** `Active (Direct Public M1 -> M3 -> M4/M5)` · **`Public Launch`** (`Playbook v3.5` 2-Wave rollout: Wave A public `github.com/1dragon-xyz/ualo` & `v0.1.0` LIVE + `1dragon.xyz` / YouTube LIVE; remaining Wave-B channels ready for attestation).
- **Growth Accounting & Two-Wall Safety:** Track strictly **`Reach -> Attempts -> Confirmed Completions`** (`unknown` stays `unknown`; downloads/clones != completions) with `48h / 7d / 14d` post-ship checks. Gate Wave A and Wave B separately via explicit interactive owner chat `APPROVE`.
- **Umbrella Conventions:** Standalone `1dragon.xyz` invisible-umbrella product face (zero shared consumer trade dress).
