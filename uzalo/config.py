"""Configuration, storage paths, URL security checks, and helper utilities."""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

APP_ID = "com.uzalo.App"
APP_NAME = "UZalo"
PRG_NAME = "uzalo"
ZALO_URL = "https://chat.zalo.me/"

ALLOWED_ZALO_DOMAINS: tuple[str, ...] = (
    "zalo.me",
    "zaloapp.com",
    "zdn.vn",
    "zadn.vn",
)

CONFIG_DIR = Path.home() / ".config" / "uzalo"
DATA_DIR = Path.home() / ".local" / "share" / "uzalo"
CACHE_DIR = Path.home() / ".cache" / "uzalo"

DESKTOP_DIR = DATA_DIR / "desktop"
DESKTOP_APPIMAGE_PATH = DESKTOP_DIR / "Zalo.AppImage"
DESKTOP_APPDIR_PATH = DESKTOP_DIR / "appdir"
DESKTOP_APPRUN_PATH = DESKTOP_APPDIR_PATH / "AppRun"
ZALO_DESKTOP_RELEASE_URL = (
    "https://github.com/VN-Linux-Family/zalo-for-linux/releases/download/26.12.10/"
    "Zalo-26.12.10%2BZaDark-26.3-e4dba2b-x86_64.AppImage"
)
ZALO_DESKTOP_SHA256 = (
    "2ddbd6f1496c24ce7fef37fde6c1b2bfde5c21bcf426fdec4cb4c63f29d0c79e"
)

_UNREAD_TITLE_RE = re.compile(r"\((\d+)\+?\)")


def ensure_private_dir(path: Path) -> Path:
    """Create directory if needed and enforce 0o700 permissions."""
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def ensure_app_dirs(
    config_dir: Path = CONFIG_DIR,
    data_dir: Path = DATA_DIR,
    cache_dir: Path = CACHE_DIR,
) -> tuple[Path, Path, Path]:
    """Ensure config, data, and cache directories exist with 0o700 permissions."""
    return (
        ensure_private_dir(config_dir),
        ensure_private_dir(data_dir),
        ensure_private_dir(cache_dir),
    )


def get_downloads_dir() -> Path:
    """Return user's Downloads directory respecting XDG configuration."""
    xdg_download = os.environ.get("XDG_DOWNLOAD_DIR")
    if xdg_download:
        return Path(os.path.expandvars(xdg_download)).expanduser()
    user_dirs = Path.home() / ".config" / "user-dirs.dirs"
    if user_dirs.is_file():
        try:
            for line in user_dirs.read_text(encoding="utf-8").splitlines():
                if line.startswith("XDG_DOWNLOAD_DIR="):
                    raw = line.split("=", 1)[1].strip().strip('"')
                    resolved = Path(raw.replace("$HOME", str(Path.home()))).expanduser()
                    if resolved:
                        return resolved
        except OSError:
            pass
    return Path.home() / "Downloads"


@dataclass
class AppSettings:
    """Persistent user preferences for UZalo."""

    lite_mode: bool = True
    focus_mode: bool = False
    dark_mode: bool = True
    close_to_tray: bool = True
    zoom_level: float = 1.0
    window_width: int = 1080
    window_height: int = 760

    @classmethod
    def from_dict(cls, raw: object) -> AppSettings:
        """Create validated AppSettings from a parsed JSON object."""
        defaults = cls()
        if not isinstance(raw, dict):
            return defaults

        def _bool(key: str, fallback: bool) -> bool:
            val = raw.get(key, fallback)
            return val if isinstance(val, bool) else fallback

        def _int(key: str, fallback: int, minimum: int, maximum: int) -> int:
            val = raw.get(key, fallback)
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                return fallback
            return max(minimum, min(maximum, int(val)))

        zoom_raw = raw.get("zoom_level", defaults.zoom_level)
        if isinstance(zoom_raw, bool) or not isinstance(zoom_raw, (int, float)):
            zoom = defaults.zoom_level
        else:
            zoom = max(0.5, min(2.5, round(float(zoom_raw), 2)))

        return cls(
            lite_mode=_bool("lite_mode", defaults.lite_mode),
            focus_mode=_bool("focus_mode", defaults.focus_mode),
            dark_mode=_bool("dark_mode", defaults.dark_mode),
            close_to_tray=_bool("close_to_tray", defaults.close_to_tray),
            zoom_level=zoom,
            window_width=_int("window_width", defaults.window_width, 400, 4096),
            window_height=_int("window_height", defaults.window_height, 300, 2160),
        )


class SettingsStore:
    """Atomic JSON-backed settings store under a private config directory."""

    def __init__(self, config_dir: Path = CONFIG_DIR) -> None:
        self.config_dir = ensure_private_dir(config_dir)
        self.path = self.config_dir / "settings.json"
        self.settings = self.load()

    def load(self) -> AppSettings:
        """Load settings from disk, falling back to defaults on missing/corrupt data."""
        if not self.path.exists():
            self.settings = AppSettings()
            return self.settings
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.settings = AppSettings()
            return self.settings
        self.settings = AppSettings.from_dict(data)
        return self.settings

    def save(self) -> None:
        """Persist current settings atomically with restrictive file permissions."""
        ensure_private_dir(self.config_dir)
        payload = json.dumps(asdict(self.settings), indent=2, sort_keys=True) + "\n"
        fd, tmp_name = tempfile.mkstemp(
            prefix=".settings-", suffix=".tmp", dir=str(self.config_dir)
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, self.path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise


def is_allowed_zalo_host(uri: str) -> bool:
    """Return True if uri is an official Zalo origin, about:blank, or safe Zalo blob."""
    if not uri or not isinstance(uri, str):
        return False
    cleaned = uri.strip()
    if cleaned == "about:blank":
        return True

    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()

    if scheme == "blob":
        inner = parsed.path.strip()
        if inner.startswith(("http://", "https://")):
            return is_allowed_zalo_host(inner)
        return False

    if scheme not in ("https", "http"):
        return False

    hostname = (parsed.hostname or "").lower().rstrip(".")
    if not hostname:
        return False

    norm_path = (parsed.path or "").rstrip("/").lower()
    if hostname in ("zalo.me", "www.zalo.me") and (
        norm_path in ("/pc", "/download") or norm_path.startswith("/download/")
    ):
        return False

    return any(
        hostname == domain or hostname.endswith(f".{domain}")
        for domain in ALLOWED_ZALO_DOMAINS
    )


def is_safe_external_url(uri: str) -> bool:
    """Allow launching only http/https URLs in the user's default browser."""
    if not uri or not isinstance(uri, str):
        return False
    parsed = urlparse(uri.strip())
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.hostname)


def resolve_unique_download_path(downloads_dir: Path, suggested_filename: str) -> Path:
    """Sanitize a download filename and pick a collision-free path inside downloads_dir."""
    downloads_dir.mkdir(parents=True, exist_ok=True)
    raw_name = (suggested_filename or "").replace("\\", "/").strip()
    basename = Path(raw_name).name.strip().lstrip(".")
    if not basename or basename in (".", ".."):
        basename = "uzalo-download"

    candidate = downloads_dir / basename
    if not candidate.exists():
        return candidate

    stem = candidate.stem or "uzalo-download"
    suffix = candidate.suffix
    index = 1
    while True:
        numbered = downloads_dir / f"{stem} ({index}){suffix}"
        if not numbered.exists():
            return numbered
        index += 1


def parse_unread_count(title: str) -> int:
    """Extract unread message count from document title like '(3) Zalo' or '(99+) Zalo'."""
    if not title or not isinstance(title, str):
        return 0
    match = _UNREAD_TITLE_RE.search(title)
    if not match:
        return 0
    return int(match.group(1))
