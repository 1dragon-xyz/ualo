# Privacy Policy for Ualo

*Last updated: December 26, 2026*

**Ualo** is an independent, open-source Ubuntu desktop wrapper for Zalo (`chat.zalo.me` and the open-source Linux Desktop AppImage). Every network call, file path, and permission is inspectable directly in this repository.

---

## 1. Zero Remote Telemetry & Zero Data Collection

- **No Personal Data or Remote Telemetry Collected by Ualo:** Ualo does **not** collect, store on external servers, transmit, or sell personally identifiable information (PII), messages, contact lists, call logs, remote analytics, or crash telemetry. Only bounded local-only weekly feature counters (`telemetry.json`, mode `0600`, 26-week cap, never transmitted; disable via `APP_NO_TELEMETRY=1`) are kept locally as detailed in Section 2.
- **No Unofficial API / Account Scraping:** Ualo never intercepts your Zalo credentials or emulates private Zalo APIs. Login, messaging, and voice/video calling run strictly through original Zalo client sessions.

---

## 2. Local Storage on Your Machine

Ualo stores its own configuration and runtime data strictly inside your Ubuntu home directory with owner-only permissions (`0700` directories, `0600` settings file — no `sudo` required):

| Path | Contents & Purpose | Removed by `./uninstall.sh`? |
| :--- | :--- | :--- |
| `~/.config/ualo/` | Local JSON settings (Attention Profile, VIP contact names, urgent keywords, check-in schedule, focus/dark toggles) | Only with `--purge` |
| `~/.local/share/ualo/` | Verified `Zalo.AppImage`, extracted `desktop/appdir`, generated `tray-icons/`, and local `attention-inbox.json` | Only with `--purge` |
| `~/.local/state/ualo/` | 100% local-only weekly feature usage counters (`telemetry.json`, mode `0600`, 26-week cap, zero PII, never transmitted; disable via `APP_NO_TELEMETRY=1`) | Only with `--purge` |
| `~/.cache/ualo/` | WebKit2GTK browser cache for Web Lite Mode (`ualo --web`) | Only with `--purge` |
| `~/.config/ZaloData/` | Zalo Desktop login/session data created by the Desktop engine | **No** (preserved intentionally so uninstalling Ualo does not wipe your login; delete manually to sign out completely) |

---

## 3. Network Connections

Ualo makes only two categories of network connections:

1. **One-time Desktop Engine Download (`./install.sh`):** Downloads `Zalo-26.12.10+ZaDark-26.3-e4dba2b-x86_64.AppImage` from [`VN-Linux-Family/zalo-for-linux`](https://github.com/VN-Linux-Family/zalo-for-linux) (`BSD 3-Clause`) when not already cached locally, and verifies the exact pinned `SHA-256` checksum (`2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e`) before extracting.
2. **Original Zalo Domains at Runtime:** Web Lite Mode enforces an allowlist (`ALLOWED_ZALO_DOMAINS` in `uzalo/config.py`) restricted to `zalo.me`, `zaloapp.com`, `zdn.vn`, and `zadn.vn`. Any other external link opens in your system default browser. All messaging/calling traffic is governed by Zalo / VNG's own Privacy Policy and Terms of Service.

---

## 4. Local Diagnostics

Running `ualo --self-test` checks your local icon, tray, notification, and WebKit2GTK setup and prints a local status line (`SELF_TEST_OK ...`) to your terminal. Nothing is uploaded anywhere.

---

## 5. Disclaimer & Contact

**Ualo** is an independent, unofficial open-source project under the [MIT License](./LICENSE) and is not affiliated with, endorsed by, or sponsored by Zalo, VNG Corporation, or Canonical / Ubuntu.

Privacy questions can be opened via [GitHub Issues](https://github.com/1dragon-xyz/ualo/issues). For security vulnerability reports, please follow the private disclosure process in [SECURITY.md](./SECURITY.md).
