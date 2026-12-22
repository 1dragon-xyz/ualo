# UZalo `v0.1.0` — Product-to-Launch & Evolution Checklist (Playbook `v3.1`)

> Instantiated from `/home/anhdhnguyen/code/onedragon/state/SHIP_PLAYBOOK_TEMPLATE.md` (`v3.1`, `2026-12-21`).
> **Operating Law:** Automate all Two-Way Doors and deferred checkpoints; gate the founder strictly on `G0`, `G1`, `G2` (2-Wave Launch), and the Outbox approval wall.

---

## 0. Project Instantiation Block

| Field | Instantiated Value |
| :--- | :--- |
| **Product & Repo** | `UZalo` · `/home/anhdhnguyen/code/uzalo` (remote at Wave A: `https://github.com/1dragon-xyz/uzalo`) · Target `v0.1.0` |
| **Archetype / `surfaces`** | `linux-desktop` (`Ubuntu Wayland/X11`, GTK 3 + WebKit2GTK 4.1 + extracted Desktop AppDir + CLI) |
| **Opt-In `capabilities`** | `public_distribution` *(no `store_package`, `mor_billing`, `multi_tenant_saas`, `ai_native`, or `ml_weights` in `v0.1.0`)* |
| **Brand Mode, Posture & Launch Tier** | `invisible-umbrella` · **`Active (Direct Public M1 -> M3 -> M4/M5)`** · **`Public Launch`** *(owner locked `2026-12-21`: daily dogfood complete; skip private `M2` canary wait and pre-load Wave-B public GTM packet for `T-0`)* |
| **Auto-Monitored Trigger** | `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture active` (`48h / 7d / 14d` checkpoints in `LEDGER.md`) |
| **Taste & DX Trunk** | [DESIGN.md](../DESIGN.md) (5-layer Brand-to-Growth trunk) + [GLOSSARY.md](../GLOSSARY.md) |
| **Build & Parity Contract** | `version_files`: `uzalo/__init__.py` (`0.1.0`) · `test_cmd`: `python3 -m unittest discover -s tests -v` · `build_cmd`: `bash -n install.sh uninstall.sh` · `artifact_glob`: `N/A` (source repo + SHA-256 verified upstream AppImage fetched at `./install.sh`) |
| **Custom Backwards RATS** | See §0.1 below (5 executable invariants guarding UZalo's Ubuntu wedge) |
| **Support & Outbox Wall** | Single channel: GitHub Issues (`https://github.com/1dragon-xyz/uzalo/issues` once Wave A is live) · Wave-A (code/release) and Wave-B (marketing/hub/social) stage separately via `guardrails.py stage` |

### 0.1 Custom Backwards RATS (Executable Unfair-Wedge Invariants)

| `factor_id` | Invariant | Threshold | Fault Case | Verification Command |
| :--- | :--- | :--- | :--- | :--- |
| `RATS-WAYLAND-PHANTOM` | Auxiliary `znotification` window suppressed; main-window routing hardened on Wayland | `100%` pass, `0` phantom boxes | Blank black Wayland popup steals focus on incoming message | `python3 -m unittest tests.test_core.CoreHelpersTest.test_phantom_znotification_and_auxiliary_windows_ignored_and_suppressed_node` |
| `RATS-ZCALL-SETUP` | `zcall` outgoing setup timeout patched `15s -> 45s`, P2P ports normalized to int, ringing banner suppressed | `100%` pass, idempotent patch | Call drops early with false `"Bạn đã hủy"` or `"Kết nối không ổn định"` | `python3 -m unittest tests.test_core.CoreHelpersTest.test_patch_zcall_binary_setup_timeout_is_idempotent_and_strict tests.test_core.CoreHelpersTest.test_outgoing_call_p2p_port_normalization_and_failure_ui_via_node` |
| `RATS-PRIVACY-SHA256` | Upstream AppImage pinned by exact SHA-256 in `install.sh` & `uzalo/config.py`; private dirs enforced `0700`/`0600`; zero `sudo` | Exact SHA match + mode `0700`/`0600` | Tampered AppImage or world-readable session/settings | `python3 -m unittest tests.test_core.CoreHelpersTest.test_settings_store_permissions_and_recovery && grep -q '2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e' install.sh uzalo/config.py` |
| `RATS-ATTENTION-CALM` | Coalescing, VIP/urgent/repeat-call breakthrough, check-in digest, and persistent click-to-thread routing work across modes | `100%` pass | Focus-stealing popups during `calm`/`deep_focus` or dropped VIP call | `python3 -m unittest tests.test_core.CoreHelpersTest.test_attention_engine_profiles_coalescing_breakthrough_and_digest tests.test_core.CoreHelpersTest.test_runtime_persistent_notifications_and_thread_routing_node` |
| `RATS-BRAND-LEGAL` | UZalo Quiet Slate icon (`#1E293B`/`#0D9488`) renders cleanly across 9 AppDir targets with zero Zalo blue `#0068FF` imitation | `>= 9` valid PNGs, `#1E293B`/`#0D9488` intact, `#0068FF` absent | Brand regression or broken tray badge | `python3 -m unittest tests.test_core.CoreHelpersTest.test_ensure_icons_outputs_valid_png_and_ubuntu_brand tests.test_core.CoreHelpersTest.test_apply_desktop_brand_icons_produces_badge_compatible_pngs` |

---

## `G0` — Structural Kill, Policy & Scope Gate (`<= 6` Human Items)

- [x] **1. Lived Friction & Competitor Wedge:** Documented in [README.md](../README.md) (Windows VM 4–8 GB RAM, Wine audio breakage, browser no-call limit, `zca-js` ban risk, raw AppImage Wayland/tray bugs) and proven via daily dogfood commits (`60df518`, `23f3c26`).
- [x] **2. Platform, Trademark, ToS & License Clearance:** MIT ([LICENSE](../LICENSE)) for UZalo wrapper/scripts/patches/icons; upstream `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) fetched at install time with SHA-256 pin (never redistributed in repo); strictly unofficial "for Zalo" phrasing + Quiet Slate (`#475569 -> #0F172A`, `#0D9488` accent) mark distinct from Zalo blue; zero telemetry/account scraping ([PRIVACY.md](../PRIVACY.md)).
- [x] **3. MoR & Spend Ceilings:** `N/A` for `v0.1.0` (`$0` cloud/API spend, no billing or paid tier).
- [x] **4. 4-Bucket Assumption Audit & `DO NOT BUILD` Kill List *(owner locked `2026-12-21`)*:**
  - **Known:** Owner dogfooded daily on Ubuntu Wayland (`~380–560 MB` RAM), `30/30` automated tests pass, zero-`sudo` install/uninstall verified in clean isolated profile.
  - **Assumed:** External Ubuntu 22.04/24.04 users can run `./install.sh` and reach working chat/calls unaided; public GitHub release + Ubuntu Vietnam outreach will surface real edge-case bugs faster than a closed canary.
  - **Missing:** Live GUI-session raw desktop screenshot (optional; headless turn rendered kinetic UI demo + social cards instead).
  - **Conflicting:** Original `DESIGN.md` banned all UI emojis while `ui_attention.py` uses 3 functional mode glyphs (`⚡`/`🌿`/`🔕`) — resolved in upgraded 5-layer [DESIGN.md](../DESIGN.md) to allow restrained functional status glyphs while keeping marketing/docs prose emoji-free.
  - **Falsifiable `14d/30d` Hypotheses:**
    1. *H1 (Public setup friction):* External Ubuntu users installing from GitHub `v0.1.0` reach working chat/calls via `./install.sh` with zero unrecoverable setup failures reported in the first `48h / 7d`.
    2. *H2 (Real feedback signal):* Public release + Wave-B community distribution generates actionable Ubuntu/Zalo feedback (confirmed completions, bug reports, or feature pulls) within 14 days to guide `v0.1.1+`.
  - **`DO NOT BUILD` Kill List (protects `WIP=2`):**
    - No Windows/macOS builds or cross-distro packaging (Flatpak/Snap/AUR/PPA) before real public Ubuntu demand appears.
    - No custom Zalo protocol reverse-engineering, message automation, or bot features.
    - No multi-account workspace / Pro license / payment plumbing before `M4` retention + WTP signal.
    - No local LLM / AI chat summarizer bundled into UZalo.
- [x] **5. Maintenance Posture & Launch Tier Locked *(owner locked `2026-12-21`)*:** **`Active (Direct Public M1 -> M3 -> M4/M5)`** + **`Public Launch`** — publish `v0.1.0` directly to GitHub to collect public user feedback (skipping private `M2` canary wait), with pre-loaded **Wave-B** rendered launch media, channel runbook, and `1dragon.xyz` card ready to fire at `T-0`, plus automated `48h / 7d / 14d` post-ship checkpoints.

---

## `G1` — Taste Adaptation, Brand, CRO & Launch Kit Gate (`<= 6` Human Items)

- [x] **1. Project-Adapted 5-Layer `DESIGN.md`:** Upgraded [DESIGN.md](../DESIGN.md) (`invisible-umbrella`, `Operate` vs `Persuade` firewall, locked palette tokens from `assets.py`/`ui_attention.py`, VN-first voice + Banned Phrases, [GLOSSARY.md](../GLOSSARY.md)); passes `design-gate check --layers spec,static` (`0` crit/major).
- [x] **2. Functional Centerpiece & Restraint:** Native GTK 3 Attention Profiles + persistent Ubuntu Notification Center thread-routing flow verified; zero generic SaaS card nesting or Zalo blue trade dress.
- [x] **3. Master SVG & Verified Packaging (`assets/brand/` + `store-assets/`):** Exported canonical [mark.svg](../assets/brand/mark.svg) from `uzalo/assets.py:ICON_SVG` + generated verified RGB [github-social-1280x640.png](../store-assets/github-social-1280x640.png), [og-image-1200x630.png](../store-assets/og-image-1200x630.png), [x-card-1200x628.png](../store-assets/x-card-1200x628.png), and [linkedin-card-1200x627.png](../store-assets/linkedin-card-1200x627.png) (`design-gate assets` -> `4/4 PASS, 0 FAIL, 0 SKIP`, visually inspected).
- [x] **4. Deterministic Visual & Taste Sweep + 1-Pass Critic:** `design-gate check --layers spec,static` + `design-gate assets` -> `0` crit/major/fail; 1-pass visual critic tightened OG/social subtitle wrap to eliminate 1-word orphan and inspected rendered demo keyframes.
- [x] **5. 9-Surface Launch Kit, Rendered Launch Media & Bot Guardrails (`Public Launch`):**
  - [PRIVACY.md](../PRIVACY.md) (1:1 with code), [docs/bot-directive.md](./bot-directive.md) (5 CaMeL/honesty/Outbox guardrails + 3 regression tests), and [docs/launch-kit-v0.1.md](./launch-kit-v0.1.md) (Wave-B channel matrix, ready-to-ship `1dragon.xyz` card spec, verified GitHub Issues feedback CTA, baseline counts).
  - **Rendered Launch Media (Graduated `G5` Pipeline — Audio-First, Zero `zoompan`):** `HyperFrames 0.10.58` + `VieNeu-TTS` (`-14.3 LUFS / -1.7 dBTP`, `Q_det = 100.0`, `6/6` Stage-2 Vision PASS) [uzalo-v0.1.0-demo.mp4](../assets/demo/uzalo-v0.1.0-demo.mp4) (`26.7s`, `1920×1080`, `30 fps`, H.264 `yuv420p` `+faststart`), vertical [uzalo-v0.1.0-demo-9x16.mp4](../assets/demo/uzalo-v0.1.0-demo-9x16.mp4) (`1080×1920`, `0` safe-zone violations), lightweight [uzalo-v0.1.0-demo.gif](../assets/demo/uzalo-v0.1.0-demo.gif), and WCAG 1.2 captions [uzalo-v0.1.0-demo.vtt](../assets/demo/uzalo-v0.1.0-demo.vtt).

---

## 3. Automated Build, Quality, Security & Release Pipeline (Zero Human Gating)

- [x] `.github/workflows/ci.yml` installed verbatim from `onedragon/templates/release-kit/linux-desktop/ci.yml` (40-char SHA-pinned Actions, `permissions: contents: read`, `bash -n install.sh uninstall.sh`, `unittest`, `scripts/release-gate.py`).
- [x] `scripts/release-gate.py` installed verbatim from `onedragon/templates/release-kit/release-gate.py`.
- [x] `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py check --repo /home/anhdhnguyen/code/uzalo --tag v0.1.0` verified green (`0` failures, `template_drift: []`).

---

## `G2` — Release Candidate, 2-Wave Launch & Outbox Approval Gate (`<= 6` Human Items)

- [ ] **1. Green Tier-2 Receipt on Exact Clean `HEAD` (`dirty=0`):** Verified right after this `v3.1` RC commit via `ship_gate.py check --repo /home/anhdhnguyen/code/uzalo --tag v0.1.0` (`0` failures, `0` drift).
- [x] **2. Clean-Profile Smoke Check Signed Off:** Isolated clean-profile `./install.sh` (SHA-256 + 9 icons + 13 runtime patches + `0700` dirs + CLI) and `./uninstall.sh --purge` (`ZaloData` preserved) passed (`ISOLATED_CLEAN_PROFILE_SMOKE_OK`); owner signed off daily Ubuntu Wayland dogfooding (`2026-12-21`).
- [x] **3. 2-Minute Rollback Path Confirmed:**
  - User side: `./uninstall.sh` removes launcher/CLI/icons cleanly while keeping `~/.config/ZaloData` safe (`./uninstall.sh --purge` removes UZalo state).
  - Upstream AppImage pin rollback: revert `APPIMAGE_URL` + `EXPECTED_SHA256` in `install.sh` and `uzalo/config.py`, commit `v0.1.1`, re-run `ship_gate.py check`.
  - GitHub release rollback: delete/unpublish GitHub Release `v0.1.0` or push revert commit if broken.
- [ ] **4. Wave A — Code & Public GitHub Release (Outbox-Gated):** Staged as `uzalo-v0.1.0-github` (pinned to clean `v3.1` `HEAD` SHA). On `approve uzalo-v0.1.0-github`: create public repo `1dragon-xyz/uzalo`, configure `origin`, push `master` + tag `v0.1.0`, upload social preview / publish GitHub Release `v0.1.0` with rendered demo media & release notes.
- [ ] **5. Wave B — `T-0` Go-Live Marketing, Growth & Sales Packet (`Public Launch`):** Fully pre-loaded in [docs/launch-kit-v0.1.md](./launch-kit-v0.1.md) before `T-0`:
  - (a) Rendered `24s` demo `.mp4`/`.gif`/`.vtt` + `4` verified social PNG cards (`github-social`, `og-image`, `x-card`, `linkedin-card`).
  - (b) Ready-to-ship `1dragon.xyz` portfolio card (`#05` in `1dragon-website/src/lib/portfolio-data.ts`, `blocked_until: live_url`) + verified GitHub Issues feedback CTA.
  - (c) Named `T-0` / `T+48h` channel distribution runbook + baseline counts (`observed: 1` owner dogfood, external `0`).
  - (d) Channel-separated Wave-B Outbox cards fired immediately after Wave A flips `https://github.com/1dragon-xyz/uzalo` live (`1dragon-website-uzalo-card` + `uzalo-v0.1.0-social`).
- [ ] **6. Register Automated Post-Ship Watchers (Zero Memory):** Run `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture active` immediately after Wave A goes live (`48h / 7d / 14d` checkpoints in `LEDGER.md`).
