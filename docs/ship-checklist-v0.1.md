# UZalo `v0.1.0` — Product-to-Launch & Evolution Checklist

> Instantiated from `/home/anhdhnguyen/code/onedragon/state/SHIP_PLAYBOOK_TEMPLATE.md` (`v3.0`, `2026-12-21`).
> **Operating Law:** Automate all Two-Way Doors and deferred checkpoints; gate the founder strictly on `G0`, `G1`, `G2`, and the Outbox approval wall.

---

## 0. Project Instantiation Block

| Field | Instantiated Value |
| :--- | :--- |
| **Product & Repo** | `UZalo` · `/home/anhdhnguyen/code/uzalo` (remote TBD at `G2`: `github.com/1dragon-xyz/uzalo`) · Target `v0.1.0` |
| **Archetype / `surfaces`** | `linux-desktop` (`Ubuntu Wayland/X11`, GTK 3 + WebKit2GTK 4.1 + extracted Desktop AppDir + CLI) |
| **Opt-In `capabilities`** | `public_distribution` (no `store_package`, `mor_billing`, `multi_tenant_saas`, `ai_native`, or `ml_weights` in `v0.1.0`) |
| **Brand Mode & Posture** | `invisible-umbrella` · **`Active (Direct Public M1 -> M3 -> M4/M5)`** *(owner locked `2026-12-21`: daily dogfood complete; skip private M2 unaided-tester gate and collect public feedback directly)* |
| **Auto-Monitored Trigger** | `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture active` (`48h / 7d / 14d` checkpoints in `LEDGER.md`) |
| **Taste & DX Trunk** | [DESIGN.md](../DESIGN.md) (5-layer Brand-to-Growth trunk) + [GLOSSARY.md](../GLOSSARY.md) |
| **Build & Parity Contract** | `version_files`: `uzalo/__init__.py` (`0.1.0`) · `test_cmd`: `python3 -m unittest discover -s tests -v` · `build_cmd`: `bash -n install.sh uninstall.sh` · `artifact_glob`: `N/A` (source repo + SHA-256 verified upstream AppImage fetched at `./install.sh`) |
| **Custom Backwards RATS** | See §0.1 below (5 executable invariants guarding UZalo's Ubuntu wedge) |
| **Support & Outbox Wall** | Single channel: GitHub Issues (`github.com/1dragon-xyz/uzalo/issues` once remote is live) · All git pushes, tags, releases, `1dragon.xyz` updates, and community posts stage separately via `guardrails.py stage` |

### 0.1 Custom Backwards RATS (Executable Unfair-Wedge Invariants)

| `factor_id` | Invariant | Threshold | Fault Case | Verification Command |
| :--- | :--- | :--- | :--- | :--- |
| `RATS-WAYLAND-PHANTOM` | Auxiliary `znotification` window suppressed; main-window routing hardened on Wayland | `100%` pass, `0` phantom boxes | Blank black Wayland popup steals focus on incoming message | `python3 -m unittest tests.test_core.CoreHelpersTest.test_phantom_znotification_and_auxiliary_windows_ignored_and_suppressed_node` |
| `RATS-ZCALL-SETUP` | `zcall` outgoing setup timeout patched `15s -> 45s`, P2P ports normalized to int, ringing banner suppressed | `100%` pass, idempotent patch | Call drops early with false `"Bạn đã hủy"` or `"Kết nối không ổn định"` | `python3 -m unittest tests.test_core.CoreHelpersTest.test_patch_zcall_binary_setup_timeout_is_idempotent_and_strict tests.test_core.CoreHelpersTest.test_outgoing_call_p2p_port_normalization_and_failure_ui_via_node` |
| `RATS-PRIVACY-SHA256` | Upstream AppImage pinned by exact SHA-256 in `install.sh` & `uzalo/config.py`; private dirs enforced `0700`/`0600`; zero `sudo` | Exact SHA match + mode `0700`/`0600` | Tampered AppImage or world-readable session/settings | `python3 -m unittest tests.test_core.CoreHelpersTest.test_settings_store_permissions_and_recovery && grep -q '2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e' install.sh uzalo/config.py` |
| `RATS-ATTENTION-CALM` | Coalescing, VIP/urgent/repeat-call breakthrough, check-in digest, and persistent click-to-thread routing work across modes | `100%` pass | Focus-stealing popups during `calm`/`deep_focus` or dropped VIP call | `python3 -m unittest tests.test_core.CoreHelpersTest.test_attention_engine_profiles_coalescing_breakthrough_and_digest tests.test_core.CoreHelpersTest.test_runtime_persistent_notifications_and_thread_routing_node` |
| `RATS-BRAND-LEGAL` | UZalo orange-to-purple icon renders cleanly across 9 AppDir targets with zero Zalo blue `#0068FF` imitation | `>= 9` valid PNGs, `#E95420`/`#77216F` intact | Brand regression or broken tray badge | `python3 -m unittest tests.test_core.CoreHelpersTest.test_ensure_icons_outputs_valid_png_and_ubuntu_brand tests.test_core.CoreHelpersTest.test_apply_desktop_brand_icons_produces_badge_compatible_pngs` |

---

## `G0` — Structural Kill, Policy & Scope Gate (`<= 6` Human Items)

- [x] **1. Lived Friction & Competitor Wedge:** Documented in [README.md](../README.md) (Windows VM 4–8 GB RAM, Wine audio breakage, browser no-call limit, `zca-js` ban risk, raw AppImage Wayland/tray bugs) and proven via daily dogfood commits (`60df518`, `23f3c26`).
- [x] **2. Platform, Trademark, ToS & License Clearance:** MIT ([LICENSE](../LICENSE)) for UZalo wrapper/scripts/patches/icons; upstream `VN-Linux-Family/zalo-for-linux` (`BSD 3-Clause`) fetched at install time with SHA-256 pin (never redistributed in repo); strictly unofficial "for Zalo" phrasing + Ubuntu orange-to-purple mark distinct from Zalo blue; zero telemetry/account scraping.
- [x] **3. MoR & Spend Ceilings:** `N/A` for `v0.1.0` (`$0` cloud/API spend, no billing or paid tier).
- [x] **4. 4-Bucket Assumption Audit & `DO NOT BUILD` Kill List *(owner locked `2026-12-21`)*:**
  - **Known:** Owner dogfooded daily on Ubuntu Wayland (`~380–560 MB` RAM), `30/30` automated tests pass, zero-`sudo` install/uninstall works cleanly.
  - **Assumed:** External Ubuntu 22.04/24.04 users can run `./install.sh` and reach `uzalo --self-test` -> `SELF_TEST_OK` unaided; public GitHub release + Ubuntu Vietnam outreach will surface real edge-case bugs faster than a closed canary.
  - **Missing:** Verified isolated clean-profile `./install.sh` + `./uninstall.sh` transcript (Step 4 below) and optional GUI-session live desktop screenshot.
  - **Conflicting:** `DESIGN.md` originally banned all UI emojis while `ui_attention.py` uses 3 functional mode glyphs (`⚡`/`🌿`/`🔕`) — resolved in upgraded 5-layer [DESIGN.md](../DESIGN.md) to allow restrained functional status glyphs while keeping marketing/docs prose emoji-free.
  - **Falsifiable `14d/30d` Hypotheses:**
    1. *H1 (Public setup friction):* External Ubuntu users installing from GitHub `v0.1.0` reach working chat/calls via `./install.sh` with zero unrecoverable setup failures reported in the first `48h / 7d`.
    2. *H2 (Real feedback signal):* Public release + community share generates actionable Ubuntu/Zalo feedback (confirmed completions, bug reports, or feature pulls) within 14 days to guide `v0.1.1+`.
  - **`DO NOT BUILD` Kill List (protects `WIP=2`):**
    - No Windows/macOS builds or cross-distro packaging (Flatpak/Snap/AUR/PPA) before real public Ubuntu demand appears.
    - No custom Zalo protocol reverse-engineering, message automation, or bot features.
    - No multi-account workspace / Pro license / payment plumbing before `M4` retention + WTP signal.
    - No local LLM / AI chat summarizer bundled into UZalo.
- [x] **5. Maintenance Posture Locked *(owner locked `2026-12-21`)*:** **`Active (Direct Public M1 -> M3 -> M4/M5)`** — publish `v0.1.0` directly to GitHub to collect public user feedback (skipping private `M2` canary wait), with automated `48h / 7d / 14d` post-ship checkpoints registered via `ship_gate.py register-release`.

---

## `G1` — Taste Adaptation, Brand, Assets & Launch Kit Gate (`<= 6` Human Items)

- [x] **1. Project-Adapted 5-Layer `DESIGN.md`:** Upgraded [DESIGN.md](../DESIGN.md) (`invisible-umbrella`, `Operate` vs `Persuade` firewall, locked palette tokens from `assets.py`/`ui_attention.py`, VN-first voice + Banned Phrases, [GLOSSARY.md](../GLOSSARY.md)); passes `design-gate check --layers spec,static` (`0` crit/major).
- [x] **2. Functional Centerpiece & Restraint:** Native GTK 3 Attention Profiles + persistent Ubuntu Notification Center thread-routing flow verified; zero generic SaaS card nesting or Zalo blue trade dress.
- [x] **3. Master SVG & Verified Packaging (`assets/brand/` + `store-assets/`):** Exported canonical [mark.svg](../assets/brand/mark.svg) directly from `uzalo/assets.py:ICON_SVG` + generated verified RGB [github-social-1280x640.png](../store-assets/github-social-1280x640.png) & [og-image-1200x630.png](../store-assets/og-image-1200x630.png) (`design-gate assets` -> `2 file(s), 0 failure(s)`, visually inspected). *(Optional live GUI desktop capture can be added from an active Wayland session later.)*
- [x] **4. Launch Kit, Privacy & Bot Guardrails (`public_distribution`):** Added [PRIVACY.md](../PRIVACY.md) (1:1 with code), [docs/launch-kit-v0.1.md](./launch-kit-v0.1.md) (GitHub release notes, Ubuntu VN community post, X/LinkedIn copy, `1dragon.xyz` card `blocked_until: live_url`, 30s storyboard, `48h/7d/14d` table), and [docs/bot-directive.md](./bot-directive.md) (5 CaMeL/honesty/Outbox guardrails + 3 regression tests).
- [x] **5. `M1` Clean-Profile Quickstart Proof:** Verified isolated clean-profile `./install.sh` (SHA-256 check -> AppImage extract -> 9 UZalo icons -> 13 desktop patches -> `0700` dirs -> `uzalo --version` `0.1.0` -> `--mode` switch) and `./uninstall.sh --purge` (preserving `~/.config/ZaloData`) with `ISOLATED_CLEAN_PROFILE_SMOKE_OK`. *(Live host GUI `uzalo --self-test` skipped in headless turn; owner already dogfoods daily.)*

---

## 3. Automated Build, Quality, Security & Release Pipeline (Zero Human Gating)

- [x] `.github/workflows/ci.yml` installed verbatim from `onedragon/templates/release-kit/linux-desktop/ci.yml` (40-char SHA-pinned Actions, `permissions: contents: read`, `bash -n install.sh uninstall.sh`, `unittest`, `scripts/release-gate.py`).
- [x] `scripts/release-gate.py` installed verbatim from `onedragon/templates/release-kit/release-gate.py`.
- [x] `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py check --repo /home/anhdhnguyen/code/uzalo` verified green (`0` failures, `template_drift: []`).

---

## `G2` — Release Candidate, 2-Min Rollback & Outbox Approval Gate (`<= 5` Human Items)

- [ ] **1. Green Tier-2 Receipt on Exact Clean `HEAD` (`dirty=0`):** `ship_gate.py check --repo /home/anhdhnguyen/code/uzalo --tag v0.1.0` exits `0` with matching `HEAD` SHA and `0` template drift.
- [x] **2. Clean-Profile Smoke Check Signed Off:** Isolated clean-profile `./install.sh` (SHA-256 + 9 icons + 13 runtime patches + `0700` dirs + CLI) and `./uninstall.sh --purge` (`ZaloData` preserved) passed; owner signed off daily Ubuntu Wayland dogfooding (`2026-12-21`).
- [x] **3. 2-Minute Rollback Path Confirmed:**
  - User side: `./uninstall.sh` removes launcher/CLI/icons cleanly while keeping `~/.config/ZaloData` safe (`./uninstall.sh --purge` removes UZalo state).
  - Upstream AppImage pin rollback: revert `APPIMAGE_URL` + `EXPECTED_SHA256` in `install.sh` and `uzalo/config.py`, commit `v0.1.1`, re-run `ship_gate.py check`.
  - GitHub release rollback: keep GitHub Release as `draft: true` until verified, or edit/unpublish release tag if broken.
- [ ] **4. Channel-Separated Outbox Staging:** Stage separately via `guardrails.py stage` (zero auto-publish):
  1. `uzalo-v0.1.0-github` (create/push `1dragon-xyz/uzalo` + tag `v0.1.0` + Draft Release)
  2. `1dragon-website-uzalo-card` (`blocked_until: live_url`)
  3. `uzalo-v0.1.0-canary` (Ubuntu/Linux Vietnam canary invites)
- [ ] **5. Register Automated Post-Ship Watchers:** Run `python3 /home/anhdhnguyen/code/onedragon/os/ship_gate.py register-release --repo uzalo --version v0.1.0 --posture <active|one-shot>` right after `v0.1.0` goes live.
