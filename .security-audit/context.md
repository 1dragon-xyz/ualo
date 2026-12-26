# Ualo Security Context (`org-context.cjs` Native)
Tier: S1

## Installer, Supply Chain & Release Gates
Signals: installer, appimage, sha256, release_gate, workflow, supply_chain, permissions
Crown-Jewels: install.sh, uninstall.sh, scripts/release-gate.py, .github/workflows/**, SECURITY.md, PRIVACY.md
`install.sh` and `uninstall.sh` operate strictly user-local without `sudo`, enforce `0700`/`0600` private directories and files, and verify the pinned `SHA-256` digest of the upstream Zalo Desktop AppImage before extracting. GitHub Actions workflows pin third-party actions to full 40-character commit SHAs and run `scripts/release-gate.py` before drafting releases.

## Desktop Runtime Patcher & Attention Engine
Signals: asar, desktop_patch, electron, tray, dbus, notification, preload
Crown-Jewels: uzalo/desktop_patches.py, uzalo/runtime/uzalo_attention.js
`uzalo/desktop_patches.py` applies idempotent, exact-anchor patches to the extracted ASAR and `main-dist` bundles via atomic writes while recalculating ASAR `SHA-256` integrity blocks and preserving Electron `contextIsolation`. `uzalo/runtime/uzalo_attention.js` invokes `gdbus` via argument-array `execFile` without shell interpolation and persists local JSON state atomically with `0600` permissions.

## Web Lite Allowlist, Bridge & App Host
Signals: allowlist, webkit, bridge, download, settings, uri, privacy
Crown-Jewels: uzalo/config.py, uzalo/injected.py, uzalo/app.py, uzalo/telemetry.py
`uzalo/config.py` enforces `ALLOWED_ZALO_DOMAINS`, `is_safe_external_url`, download filename sanitization, and `0700`/`0600` atomic settings storage. `uzalo/app.py` and `uzalo/injected.py` deny non-allowlisted top-level WebKit2GTK navigations regardless of gesture, hand off user-clicked external `http`/`https` links to the system browser, and maintain zero remote telemetry (local-only counters in `~/.local/state/ualo/telemetry.json`, mode `0600`, 26-week cap, never transmitted; disable via `APP_NO_TELEMETRY=1`) per `PRIVACY.md`. Desktop Call Mode explicitly documents its `--no-sandbox` trade-off in `SECURITY.md` (no `sudo` / SUID `chrome-sandbox` under Ubuntu AppArmor userns restrictions).
