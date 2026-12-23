# Ualo `v0.1.0` — Product-to-Launch & Evolution Checklist (Playbook `v3.1`)

> Instantiated from `/home/anhdhnguyen/code/onedragon/state/SHIP_PLAYBOOK_TEMPLATE.md` (`v3.1`, `2026-12-23`).
> **Rebrand Lock:** Renamed `UZalo` -> **`Ualo`** (drops `"Zalo"` trademark substring completely from product name, desktop files, CLI, logos, and `<h1>` headlines; keeps honest compatibility phrasing `"for Zalo on Ubuntu"`).
> **Operating Law:** Automate all Two-Way Doors and deferred checkpoints; gate the founder strictly on `G0`, `G1`, `G2` (2-Wave Launch), and the Outbox approval wall.

---

## 0. Project Instantiation Block

| Field | Instantiated Value |
| :--- | :--- |
| **Product & Repo** | `Ualo` *(local checkout `/home/anhdhnguyen/code/uzalo`; remote at Wave A: `https://github.com/1dragon-xyz/ualo`)* · Target `v0.1.0` |
| **Archetype / `surfaces`** | `linux-desktop` (`Ubuntu Wayland/X11`, GTK 3 + WebKit2GTK 4.1 + extracted Desktop AppDir + CLI `ualo`) |
| **Opt-In `capabilities`** | `public_distribution` *(no `store_package`, `mor_billing`, `multi_tenant_saas`, `ai_native`, or `ml_weights` in `v0.1.0`)* |
| **Brand Mode, Posture & Launch Tier** | `invisible-umbrella` · **`Active (Direct Public M1 -> M3 -> M4/M5)`** · **`Public Launch`** *(owner locked: daily dogfood complete; skip private `M2` canary wait and pre-load Wave-B public GTM packet for `T-0`)* |
| **Auto-Monitored Trigger** | `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture active` (`48h / 7d / 14d` checkpoints in `LEDGER.md`) |
| **Taste & DX Trunk** | [DESIGN.md](../DESIGN.md) (YAML frontmatter `designmd lint` `0/0` + 5-layer Brand-to-Growth trunk) + [GLOSSARY.md](../GLOSSARY.md) |
| **Build & Parity Contract** | `version_files`: `uzalo/__init__.py` (`0.1.0`) · `test_cmd`: `python3 -m unittest discover -s tests -v` · `build_cmd`: `bash -n install.sh uninstall.sh` · `artifact_glob`: `N/A` (source repo + SHA-256 verified upstream AppImage fetched at `./install.sh`) |
| **Custom Backwards RATS** | See §0.1 below (5 executable invariants guarding Ualo's Ubuntu wedge) |
| **Support & Outbox Wall** | Single channel: GitHub Issues (`https://github.com/1dragon-xyz/ualo/issues` once Wave A is live) · Wave-A (code/release) and Wave-B (marketing/hub/social) stage separately via `guardrails.py stage` |

### 0.1 Custom Backwards RATS (Executable Unfair-Wedge Invariants)

| `factor_id` | Invariant | Threshold | Fault Case | Verification Command |
| :--- | :--- | :--- | :--- | :--- |
| `RATS-WAYLAND-PHANTOM` | Auxiliary `znotification` window suppressed; main-window routing hardened on Wayland | `100%` pass, `0` phantom boxes | Blank black Wayland popup steals focus on incoming message | `python3 -m unittest tests.test_core.CoreHelpersTest.test_phantom_znotification_and_auxiliary_windows_ignored_and_suppressed_node` |
| `RATS-ZCALL-SETUP` | `zcall` outgoing setup timeout patched `15s -> 45s`, P2P ports normalized to int, ringing banner suppressed | `100%` pass, idempotent patch | Call drops early with false `"Bạn đã hủy"` or `"Kết nối không ổn định"` | `python3 -m unittest tests.test_core.CoreHelpersTest.test_patch_zcall_binary_setup_timeout_is_idempotent_and_strict tests.test_core.CoreHelpersTest.test_outgoing_call_p2p_port_normalization_and_failure_ui_via_node` |
| `RATS-PRIVACY-SHA256` | Upstream AppImage pinned by exact SHA-256 in `install.sh` & `uzalo/config.py`; private dirs enforced `0700`/`0600`; zero `sudo` | Exact SHA match + mode `0700`/`0600` | Tampered AppImage or world-readable session/settings | `python3 -m unittest tests.test_core.CoreHelpersTest.test_settings_store_permissions_and_recovery && grep -q '2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e' install.sh uzalo/config.py` |
| `RATS-ATTENTION-CALM` | Coalescing, VIP/urgent/repeat-call breakthrough, check-in digest, and persistent click-to-thread routing work across modes | `100%` pass | Focus-stealing popups during `calm`/`deep_focus` or dropped VIP call | `python3 -m unittest tests.test_core.CoreHelpersTest.test_attention_engine_profiles_coalescing_breakthrough_and_digest tests.test_core.CoreHelpersTest.test_runtime_persistent_notifications_and_thread_routing_node` |
| `RATS-BRAND-LEGAL` | Ualo Option `C` 4-variant optical icon (`#475569->#0F172A`, `#2DD4BF`/`#0D9488`, `currentColor` symbolic) renders cleanly across 9 AppDir targets with zero Zalo blue `#0068FF` imitation | `>= 9` valid PNGs, all 4 SVG variants intact, `#0068FF` absent | Brand regression or broken tray badge | `python3 -m unittest tests.test_core.CoreHelpersTest.test_ensure_icons_outputs_valid_png_and_ubuntu_brand tests.test_core.CoreHelpersTest.test_apply_desktop_brand_icons_produces_badge_compatible_pngs` |

---

## `G0` — Structural Kill, Policy & Scope Gate (`<= 6` Human Items)

- [x] **1. Lived Friction & Competitor Wedge:** Documented in [README.md](../README.md) (Windows VM 4–8 GB RAM, Wine audio breakage, browser no-call limit, `zca-js` ban risk, raw AppImage Wayland/tray bugs) and proven via daily dogfood commits (`60df518`, `23f3c26`).
- [x] **2. Platform, Trademark, ToS & License Clearance:** MIT ([LICENSE](../LICENSE)) for Ualo wrapper/scripts/patches/icons; upstream `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) fetched at install time with SHA-256 pin (never redistributed in repo); renamed `UZalo` -> **`Ualo`** (zero `"Zalo"` in brand name or `<h1>` headlines; honest descriptive `"for Zalo on Ubuntu"` subtitle); Quiet Slate + 2-bar acoustic wave `U` mark (`#475569 -> #0F172A`, `#2DD4BF`/`#0D9488`) distinct from Zalo `#0068FF` and Ubuntu `#E95420`; zero telemetry ([PRIVACY.md](../PRIVACY.md)).
- [x] **3. MoR & Spend Ceilings:** `N/A` for `v0.1.0` (`$0` cloud/API spend, no billing or paid tier).
- [x] **4. 4-Bucket Assumption Audit & `DO NOT BUILD` Kill List *(owner locked)*:**
  - **Known:** Owner dogfooded daily on Ubuntu Wayland (`~380–560 MB` RAM), `30/30` automated tests pass, zero-`sudo` install + legacy `~/.config/uzalo` -> `~/.config/ualo` migration + uninstall verified in isolated profile.
  - **Assumed:** External Ubuntu 22.04/24.04 users can run `./install.sh` and reach working chat/calls unaided; public GitHub release + Ubuntu Vietnam outreach will surface real edge-case bugs faster than a closed canary.
  - **Missing:** Final `Ualo` Option `C` re-rendered `16:9` + `9:16` videos pending completion from Video Studio spin-off (tracked in `G1` Item 5 / Wave B).
  - **Conflicting:** Legacy `"UZalo"` & `"Chính chủ 100%"` wording risked trademark confusion — eliminated globally by `UZalo -> Ualo` rebrand and Brand-Safe `<h1>` firewall (`gate0.py q_det=100`).
  - **Falsifiable `14d/30d` Hypotheses:**
    1. *H1 (Public setup friction):* External Ubuntu users installing from GitHub `v0.1.0` reach working chat/calls via `./install.sh` with zero unrecoverable setup failures reported in the first `48h / 7d`.
    2. *H2 (Real feedback signal):* Public release + Wave-B community distribution generates actionable Ubuntu/Zalo feedback (confirmed completions, bug reports, or feature pulls) within 14 days to guide `v0.1.1+`.
  - **`DO NOT BUILD` Kill List (protects `WIP=2`):**
    - No Windows/macOS builds or cross-distro packaging (Flatpak/Snap/AUR/PPA) before real public Ubuntu demand appears.
    - No custom Zalo protocol reverse-engineering, message automation, or bot features.
    - No multi-account workspace / Pro license / payment plumbing before `M4` retention + WTP signal.
    - No local LLM / AI chat summarizer bundled into Ualo.
- [x] **5. Maintenance Posture & Launch Tier Locked *(owner locked)*:** **`Active (Direct Public M1 -> M3 -> M4/M5)`** + **`Public Launch`** — publish `v0.1.0` directly to GitHub (`github.com/1dragon-xyz/ualo`) to collect public user feedback, with pre-loaded **Wave-B** rendered launch media, Brand-Safe social cards, channel runbook, and `1dragon.xyz` card ready to fire at `T-0`, plus automated `48h / 7d / 14d` post-ship checkpoints.

---

## `G1` — Taste Adaptation, Brand, CRO & Launch Kit Gate (`<= 6` Human Items)

- [x] **1. Project-Adapted 5-Layer `DESIGN.md` + L1+ YAML Frontmatter:** Upgraded [DESIGN.md](../DESIGN.md) (`Ualo Quiet Slate`, `designmd lint` `0/0`, `design-gate check --layers spec,static` `0` crit/major, Brand-Safe `<h1>` messaging contract, [GLOSSARY.md](../GLOSSARY.md)).
- [x] **2. Functional Centerpiece & Real `2×` Capture:** Native GTK 3 Attention Profiles + persistent Ubuntu Notification Center thread-routing flow verified; fresh `2×` Retina headless GTK capture showing `"Ualo — Cài đặt Tập trung"` saved cleanly at [ualo-settings-dark-2x.png](../assets/screenshots/ualo-settings-dark-2x.png).
- [x] **3. Master Optical SVG (4 Variants) & Brand-Safe Social Cards:** Locked **`Ualo` Option `C`** 4-variant SVGs ([mark-display.svg](../assets/brand/mark-display.svg), [mark-micro.svg](../assets/brand/mark-micro.svg), [mark-symbolic.svg](../assets/brand/mark-symbolic.svg), [mark-unread.svg](../assets/brand/mark-unread.svg), `q_det=100`, `pass^3`) + Brand-Safe basalt social cards (`Hook A`, real `2×` cropped GTK UI, `q_det=100`, `design-gate assets` -> `4/4 PASS, 0 FAIL, 0 SKIP`).
- [x] **4. Deterministic Visual & Taste Sweep + 4-Signal Eval:** Passed `designmd lint`, `gate0.py logo --strict-variants`, `gate0.py marketing`, `design-gate check`, `design-gate assets`, and Ubuntu Dock multi-persona panel (`74.5/100` #1 Option `C`).
- [x] **5. 9-Surface Launch Kit, Rendered Launch Media & Bot Guardrails (`Public Launch`):**
  - [PRIVACY.md](../PRIVACY.md) (1:1 with code), [docs/bot-directive.md](./bot-directive.md) (5 CaMeL/honesty/Outbox guardrails + 3 regression tests), and [docs/launch-kit-v0.1.md](./launch-kit-v0.1.md) (Wave-B channel matrix, ready-to-ship `1dragon.xyz` card spec, verified GitHub Issues feedback CTA, baseline counts).
  - **Rendered Launch Media (`G5` Audio-First `16:9` + `9:16`):** Synced from `/home/anhdhnguyen/code/onedragon/tools/video-studio/out/ualo/` into `assets/demo/` (`HyperFrames` + `VieNeu-TTS` `-14.3 LUFS` + `Nano Banana 3` + `Ualo` Option `C` logo + WCAG 1.2 `.vtt`).

---

## 3. Automated Build, Quality, Security & Release Pipeline (Zero Human Gating)

- [x] `.github/workflows/ci.yml` installed verbatim from `onedragon/templates/release-kit/linux-desktop/ci.yml` (40-char SHA-pinned Actions, `permissions: contents: read`, `bash -n install.sh uninstall.sh`, `unittest`, `scripts/release-gate.py`).
- [x] `scripts/release-gate.py` installed verbatim from `onedragon/templates/release-kit/release-gate.py`.
- [x] `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py check --repo /home/anhdhnguyen/code/uzalo --tag v0.1.0` verified green (`0` failures, `template_drift: []`).

---

## `G2` — Release Candidate, 2-Wave Launch & Outbox Approval Gate (`<= 6` Human Items)

- [ ] **1. Green Tier-2 Receipt on Exact Clean `HEAD` (`dirty=0`):** Verified right after the final `Ualo` RC commit via `ship_gate.py check --repo /home/anhdhnguyen/code/uzalo --tag v0.1.0` (`0` failures, `0` drift).
- [x] **2. Clean-Profile & Legacy Migration Smoke Check Signed Off:** Isolated `./install.sh` (migrating legacy `~/.config/uzalo` -> `~/.config/ualo`, SHA-256 verify, 9 Option `C` icons, symbolic icon, 13 `Ualo` runtime patches, `0700` dirs, `ualo --version` -> `Ualo 0.1.0`) and `./uninstall.sh --purge` (`ZaloData` preserved) verified; owner signed off daily Ubuntu Wayland dogfooding.
- [x] **3. 2-Minute Rollback Path Confirmed:**
  - User side: `./uninstall.sh` removes launcher/CLI/icons cleanly while keeping `~/.config/ZaloData` safe (`./uninstall.sh --purge` removes Ualo state).
  - Upstream AppImage pin rollback: revert `APPIMAGE_URL` + `EXPECTED_SHA256` in `install.sh` and `uzalo/config.py`, commit `v0.1.1`, re-run `ship_gate.py check`.
  - GitHub release rollback: delete/unpublish GitHub Release `v0.1.0` or push revert commit if broken.
- [ ] **4. Wave A — Code & Public GitHub Release (Outbox-Gated):** Staged in Outbox pinned to exact clean `Ualo` `HEAD` SHA. On owner approval: create public repo `1dragon-xyz/ualo`, configure `origin`, push `master` + tag `v0.1.0`, set social preview, and publish GitHub Release `v0.1.0` with `Ualo` `G5` promo media & release notes.
- [ ] **5. Wave B — `T-0` Go-Live Marketing, Growth & Sales Packet (`Public Launch`):** Fully pre-loaded in [docs/launch-kit-v0.1.md](./launch-kit-v0.1.md) before `T-0`:
  - (a) `G5` `16:9` + `9:16` `Ualo` promo `.mp4` / `.gif` / `.vtt` + `4` Brand-Safe social PNG cards (`github-social`, `og-image`, `x-card`, `linkedin-card`).
  - (b) Ready-to-ship `1dragon.xyz` portfolio card (`#05` in `1dragon-website/src/lib/portfolio-data.ts`, `blocked_until: live_url`) + verified GitHub Issues feedback CTA (`github.com/1dragon-xyz/ualo/issues`).
  - (c) Named `T-0` / `T+48h` channel distribution runbook + baseline counts (`observed: 1` owner dogfood, external `0`).
  - (d) Channel-separated Wave-B Outbox cards fired immediately after Wave A flips `https://github.com/1dragon-xyz/ualo` live.
- [ ] **6. Register Automated Post-Ship Watchers (Zero Memory):** Run `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture active` immediately after Wave A goes live (`48h / 7d / 14d` checkpoints in `LEDGER.md`).
