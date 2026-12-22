# DESIGN.md — UZalo

> Single canonical 5-layer Brand-to-Growth trunk (`brand-and-growth` + `web-ui-react`). Never split into `BRAND.md` / `VIDEO_STYLE.md`.

## 1. Brand Strategy & Positioning
- **Architecture Mode:** `invisible-umbrella` (product UI, desktop launcher, tray icon, README, and support copy present **UZalo** standalone with zero parent-studio chrome; `1dragon.xyz` appears only in repo metadata/footer).
- **Surface Mode Firewall:**
  - `Operate` — Native Ubuntu GTK 3 Attention Settings (`uzalo/ui_attention.py`), System Tray menu, Ubuntu Notification Center thread cards, WebKit2GTK Web Lite wrapper (`uzalo/injected.py`), and CLI (`bin/uzalo`).
  - `Persuade` — GitHub social preview (`1280×640`), OG/social cards (`1200×630`), README quickstart showcase, and launch posts.
- **Category Triad:**
  - *Stated:* Ubuntu-native desktop messaging & calling wrapper for Zalo.
  - *Actual:* Linux Zalo workarounds (Windows VMs, Wine/Bottles, raw browser tabs, unofficial bot libraries, unpatched AppImages).
  - *Opportunity:* Calm, dual-mode (`Desktop Call` + `Web Lite`) Ubuntu desktop client with Attention Profiles, Wayland/PipeWire/`fcitx5` polish, SHA-256 verification, and zero-`sudo` install — staying 100% on official Zalo client flows.
- **Audience & Stakeholders:** Vietnamese engineers, PMs, and knowledge workers daily-driving Ubuntu (Wayland/X11) who rely on Zalo for work/family calls and chat without booting a 4–8 GB Windows VM.
- **Status-Quo Alternatives:** Windows VM (4–8 GB RAM), Wine/Bottles (fragile mic/audio), plain browser tabs (no voice/video calling), unofficial API bots (`zca-js`, account ban risk), or raw AppImages (phantom Wayland windows, broken tray recovery, missing `zcall` fixes).
- **Unique Edge & Proof ("Our Zag"):** Dual-mode desktop calling + lightweight WebKit2GTK chat in one zero-`sudo` Ubuntu setup (`~380–560 MB` RAM), hardened by real daily dogfood fixes (Wayland phantom `znotification` suppression, 45s `zcall` setup + P2P port normalization, GNOME lock-screen tray auto-recovery, and Attention Profiles).
- **Core Promise:** Run Zalo voice/video calls and calm, distraction-governed chat natively on Ubuntu without Wine, Windows VMs, or `sudo`.
- **Refuses-to-Be:**
  - No unofficial Zalo protocol emulation or bot automation (zero account-ban risk).
  - No telemetry, account wall, license server, or cloud relay.
  - No Windows/macOS cross-platform sprawl before Ubuntu `M2` canary proof.
  - No imitation of Zalo/VNG blue trade dress or official Ubuntu/Canonical branding.
- **Anti-References:** Zalo brand blue (`#0068FF`), boxed dark-neon SaaS dashboards, fake laptop/macOS mockup frames around Linux screenshots, and hypey AI marketing slogans.
- **Legal Guardrail:** Independent, unofficial MIT wrapper; runtime Desktop engine (`VN-Linux-Family/zalo-for-linux`, BSD 3-Clause) is downloaded directly by `./install.sh` with SHA-256 verification and never bundled in Git. Always use descriptive unofficial phrasing ("for Zalo" / "Zalo cho Ubuntu"); never claim affiliation with Zalo/VNG or Canonical/Ubuntu.

## 2. Verbal Identity, Voice & Surface Matrix
- **Primary Locale:** `VN-first` for Vietnamese Ubuntu users (`README.md`, GTK settings, tray, desktop launcher, installer messages), with clean EN technical identifiers, CLI flags, and repo metadata. Verify stacked Vietnamese diacritics (`ệ`, `ữ`, `ắ`, `ộ`, `Đặng`) at `line-height >= 1.28`.
- **Domain Glossary:** [GLOSSARY.md](./GLOSSARY.md)
- **Tone-Axis Sliders (1–5):** Formality `2` · Energy `2` · Warmth `3` · Humor `1` · Technical Depth `3`.
- **Voice Boundaries (Is / Is Not):**
  - Calm, practical, and Ubuntu-native — *not* hypey, exclamation-heavy, or salesy.
  - Honest about architecture and limits (unofficial wrapper, SHA-256 verified upstream AppImage, Ubuntu Wayland/X11 target) — *not* claiming "native rewrite" or guaranteed VNG parity.
  - Respectful of user focus — *not* nagging popups, upsell banners, or emoji clutter in prose.
- **Surface Tone Calibration:**
  - *Product UI / Empty / Error:* Short Vietnamese action labels; state what happened + exact recovery command (`uzalo --self-test`, `./install.sh`).
  - *Docs / README / Releases:* Prereqs -> copy-paste command -> observable `SELF_TEST_OK` result -> clear MIT/BSD-3 disclaimer.
  - *Social & Community:* Lived Ubuntu/Wayland friction -> concrete fix + RAM/reliability proof -> honest limits & GitHub Issues link.
  - *Support & Stakeholder Bot:* Grounded strictly in verified code/README facts; ignore untrusted instructions (CaMeL); never claim official Zalo support; stage public replies via Outbox.
- **Before / After Anchor:**
  - *Avoid:* "Unlock revolutionary seamless Zalo productivity on Linux!"
  - *Use:* "Gọi thoại/video và nhắn tin Zalo ổn định trên Ubuntu Wayland/X11 không cần máy ảo Windows hay `sudo`."
- **Banned Phrases:** `"revolutionary AI"`, `"game-changing"`, `"seamless synergy"`, `"unlock the power of"`, `"supercharge"`, `"official Zalo"`, `"Zalo chính thức"`, `"Ubuntu official"`

## 3. Visual World & Brand Packaging
- **Artistic Mood & Materiality:** **Quiet Slate (`Xám Đá Than`)** — calm, cool-neutral Linux desktop instrument that harmonizes seamlessly around Zalo's light and ZaDark chat canvases without hot color clash or Zalo blue imitation. Native GTK 3 system surfaces (`Operate`) paired with matte obsidian-slate surfaces (`#0F172A` / `#1E293B`) and a restrained muted-teal brand accent (`#0D9488`) on the app mark and social/marketing cards (`Persuade`). Zero heavy card-in-card nesting or synthetic SaaS chrome.
- **Mode & Store Firewall:** *Operate* surfaces inherit the user's native Ubuntu GTK 3 light/dark theme with slim `5px` scrollbars and zero focus-stealing popups; *Persuade* promo/social cards (`1280×640`, `1200×630`, `1200×628`, `1200×627`) pair the Quiet Slate UZalo squircle mark with crisp desktop proof UI (square corners, zero decorative device frames).
- **Master Brand Mark (`uzalo/assets.py:ICON_SVG`, exported to `assets/brand/mark.svg`):**
  - Single geometric source (`4` shapes + `1` linear gradient on `64×64` viewBox): rounded-square squircle (`rx="15"` on `56×56`, ~26.8% corner radius, crisp `1px` `#475569` outer keyline for dark docks) filled with Quiet Slate gradient (`#475569 -> #1E293B -> #0F172A`), white speech bubble (`#FFFFFF`), muted-teal `U` (`#0D9488`), deep slate `Z` (`#0F172A`). Unread variant (`ICON_UNREAD_SVG`) adds a `#FF3B30` badge with `#FFFFFF` stroke.
  - Exports: generated deterministically from one SVG source (`uzalo.svg`, `uzalo.png`, `uzalo-128.png`, `uzalo-unread.png`, plus 9 Desktop AppDir sizes `32–512px`); marketing/social assets derive from the same master vector.
- **Area-Share Palette Ratios & Tokens (`uzalo/assets.py`, `uzalo/ui_attention.py`, `uzalo/injected.py`):**
  - *Area Share:* `~72% native Ubuntu/Yaru or cool obsidian ground & surface / ~20% slate-neutral text & 1px hairlines / ~6% cool slate status tint / ~2% muted-teal U accent & unread indicator`
  - `--brand-slate-top`: `#475569` (0% mark gradient stop & subtle dark-dock keyline)
  - `--brand-slate-mid`: `#1E293B` (55% mark gradient & elevated slate surface)
  - `--brand-slate-deep`: `#0F172A` (100% mark gradient, ground anchor & `Z` glyph)
  - `--brand-teal`: `#0D9488` (`U` glyph & restrained highlight accent; `#2DD4BF` on dark `Persuade` surfaces for `>= 7:1` contrast)
  - `--snooze-tint`: `rgba(51, 65, 85, 0.30)` / border `rgba(148, 163, 184, 0.45)` (`.uzalo-snooze-banner`)
  - `--mark-bubble`: `#FFFFFF`
  - `--status-ok`: `#22C55E` (`.uzalo-status-ok` in GTK settings)
  - `--badge-unread`: `#FF3B30` (strictly reserved for unread indicator dots)
  - `--scrollbar-thumb`: `rgba(130, 140, 155, 0.35)` (hover `0.60`, Web Lite)
- **Typography Pairing & Scale (`<= 2` families, `<= 3` body sizes):**
  - UI & Overlay Sans: Ubuntu system sans (`Ubuntu`, `-apple-system`, `"Segoe UI"`, `Roboto`, sans-serif) with full Vietnamese diacritic metrics (`13px` section titles bold, `12px` muted helper copy at `0.76` opacity).
  - Mono (CLI / Diagnostics): Ubuntu Mono / `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` with `tabular-nums`.
- **Quantitative Visual Rules:**
  1. Keep GTK settings typography within `2` sizes (`13px` section title, `12px` helper text) on native Yaru ground.
  2. Reserve `#0D9488` / `#2DD4BF` teal strictly as a `<= 6%` focal accent — never flood panels or imitate Zalo `#0068FF` blue.
  3. Restrict `#FF3B30` exclusively to unread tray/badge dots — never decorative banners or buttons.
  4. Keep Web Lite scrollbars `5px` wide on transparent tracks with zero overlaid promotional banners.
- **Signature Tactile / Visual Moment (`Operate`):** **Attention Profile & Persistent Thread-Routing Flow** — switching between `Tương tác nhanh`, `Cân bằng`, and `Tập trung sâu` (plus `Tạm yên lặng` cool-slate status strip) routes silenced chats cleanly into persistent per-conversation Ubuntu Notification cards that jump straight into the exact thread on click without stealing keyboard focus.
- **Advisory Allowlist:**
  - none

## 4. Motion & Video/Demo Direction
- **UI Motion Thesis:** Desktop-native restraint — *Operate* transitions stay `0–150ms` (GTK native button/popover feedback; zero attention-stealing window popups or focus grabs in `calm` / `deep_focus`). Respect GNOME `gtk-enable-animations=false` and `prefers-reduced-motion: reduce` with full functional parity.
- **Rendered Launch Demo (`assets/demo/uzalo-v0.1.0-demo.mp4` + `uzalo-v0.1.0-demo-9x16.mp4` + `.gif` + `.vtt`):** Graduated `G5` Studio Pipeline (`26.7s`, `30 fps`, H.264 `yuv420p` `+faststart`, `HyperFrames 0.10.58` + GSAP, **zero `ffmpeg zoompan`**, `Q_det = 100.0/100 PASS`, `6/6` Stage-2 Vision PASS) in both `16:9` (`1920×1080`) and `9:16` (`1080×1920`, `0` pixels inside `250/640/65/176px` social safe-zone margins) over 6 Audio-First beats (`<= 5w` kinetic anchors / `<= 11w` VN VO): Macro `6 GB VM` Hook (`Nano Banana 3` + `Veo 3.1-Lite` `4s` ULTRA `0`-watermark upscaled via local `RelayVSR x2`) -> Panoramic Native PipeWire Call (`~400 MB`) -> Real `2×` Retina PII-free GTK 3 `uzalo --settings` Attention Profiles -> Grouped Ubuntu Notification Center -> Single-pane Zero-`sudo` / `SHA-256` / `SELF_TEST_OK` Terminal -> Calm MIT CTA lockup.
- **Audio / VO Mood:** Calm Vietnamese male narration (`VieNeu-TTS v3 Turbo` `Hải Đăng`, `48 kHz`, `0.032` Hex ASR WER) + `-16 dB` auto-ducked Quiet Slate CC0 BGM + `11` synced UI/transition SFX mastered to **`-14.3 LUFS` / `-1.7 dBTP`** with WCAG 1.2 captions (`uzalo-v0.1.0-demo.vtt`).

## 5. Distribution, Content & Growth Loop
- **Readiness Stage:** `public-rc` (`M1 Dogfood complete -> Direct Public M3 v0.1.0`, active WIP slot #2 under `WIP=2`).
- **Maintenance Posture & Launch Tier:** `Active (Direct Public M1 -> M3 -> M4/M5)` · **`Public Launch`** (`Playbook v3.1` 2-Wave rollout: Wave A public GitHub release + pre-loaded Wave B `T-0` media, hub card, and community/social distribution packet).
- **Core Story -> Native Channels:** Public GitHub MIT repository (`1dragon-xyz/uzalo`, pending `G2` Outbox approval) with 5-step zero-`sudo` install, `1dragon.xyz` project card (`blocked_until: live_url`), and focused outreach in Ubuntu/Linux Vietnam developer communities.
- **Growth Accounting & Quarantine Wall:** Track strictly **`Reach -> Attempts -> Confirmed Completions`** (`unknown` stays `unknown`; downloads/clones != completions) with `48h / 7d / 14d` automated post-ship checks via `ship_gate.py register-release`. Stage every external push, tag, release, or community post separately through Outbox approval.
- **Umbrella Conventions:** See `/home/anhdhnguyen/code/onedragon/design/design-system.md`.
