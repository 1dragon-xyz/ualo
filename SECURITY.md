# Security Policy & Vulnerability Disclosure

## Reporting a Vulnerability
Please report security issues privately via **GitHub Private Vulnerability Reporting** (`https://github.com/1dragon-xyz/ualo/security/advisories/new`) or **`security@1dragon.xyz`** before public disclosure. Include reproduction steps, affected version/commit, and impact.

**Never attach Zalo session files, cookies, tokens, `~/.config/ZaloData/`, or private chat exports** to vulnerability reports or public issues.

## Non-Commercial Open-Source Boundary
This repository is maintained as a free, open-source project supplied outside a commercial activity under the [MIT License](./LICENSE) (`AS IS`, no SLA, no paid-only security patches). Commercial downstream integrators are responsible for their own regulatory compliance and vulnerability management.

## Security Boundaries (`Tier: S1`)
Ualo is an unofficial Ubuntu desktop wrapper for Zalo (`chat.zalo.me` and the open-source Linux Desktop AppImage). Its security model enforces the following concrete boundaries:

- **Zero `sudo` / User-Local Execution:** `./install.sh`, `./uninstall.sh`, and the `ualo` runtime operate strictly within the current user's `$HOME` (`~/.local/bin`, `~/.local/share/ualo`, `~/.local/state/ualo`, `~/.config/ualo`, `~/.cache/ualo`) and never require root privileges.
- **SHA-256-Pinned Upstream AppImage:** `install.sh` and `uzalo/config.py` pin the upstream `VN-Linux-Family/zalo-for-linux` Desktop AppImage (`Zalo-26.12.10+ZaDark-26.3-f8717dd-x86_64.AppImage`) to its exact `SHA-256` digest (`fe0197dc6686411abf6ff6d92c661e1a866048f10c11f56f4190d860056a276d`) and verify it with `sha256sum -c` before extraction.
- **Private Local Permissions (`0700` / `0600`):** Ualo creates `~/.config/ualo`, `~/.local/share/ualo`, `~/.local/state/ualo`, `~/.cache/ualo`, and `~/.local/share/ualo/desktop` with `0700` permissions and writes `settings.json`, `attention-inbox.json`, and `telemetry.json` atomically with `0600` permissions.
- **Original Zalo Sessions Only & Domain Allowlist:** Ualo never scrapes credentials or emulates private Zalo APIs; login, messaging, and calls run strictly inside original Zalo sessions. Web Lite Mode enforces `ALLOWED_ZALO_DOMAINS` (`zalo.me`, `zaloapp.com`, `zdn.vn`, `zadn.vn`) in `uzalo/config.py`, blocks non-allowlisted top-level navigations unconditionally, opens user-clicked external links (`http`/`https` only) in the system default browser, and restricts mic/camera prompts to allowed Zalo origins.
- **Desktop Call Mode Chromium Sandbox Trade-Off:** Because `./install.sh` avoids `sudo` and cannot set a SUID `chrome-sandbox` helper on Ubuntu 24.04 systems with `kernel.apparmor_restrict_unprivileged_userns=1`, Desktop Call Mode (`ualo` / `ualo --desktop`) passes `--no-sandbox` to the extracted Electron/Chromium engine. Users who want chat-only usage without `--no-sandbox` can run WebKit2GTK Web Lite Mode (`ualo --web`).
- **Zero Remote Telemetry:** Per [PRIVACY.md](./PRIVACY.md), Ualo stores only bounded local-only weekly feature counters (`~/.local/state/ualo/telemetry.json`, mode `0600`, 26-week cap, never transmitted; disable via `APP_NO_TELEMETRY=1`) and collects or transmits zero remote analytics, crash reports, message contents, or PII.
