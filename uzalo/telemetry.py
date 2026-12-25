"""Zero-dep local weekly feature counter (dragon.telemetry.v1, ~/.local/state/ualo/telemetry.json)."""
from __future__ import annotations
import datetime as dt, json, os, re, tempfile
from pathlib import Path
from uzalo import __version__
from uzalo.config import PRG_NAME

_ID_RE, _KINDS = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$"), frozenset({"uses", "errors", "timeouts", "aborts", "exposures"})

def record_feature_event(feature_id: str, *, kind: str = "uses", version: str = f"v{__version__}", app: str = PRG_NAME, state_dir: Path | None = None) -> bool:
    """Atomically increment a local weekly counter (0600, 26-week cap, fail-open, zero network)."""
    if os.environ.get("APP_NO_TELEMETRY") == "1" or kind not in _KINDS or not _ID_RE.match(app) or not _ID_RE.match(feature_id):
        return False
    base, now = state_dir or (Path.home() / ".local" / "state" / app), dt.datetime.now(dt.timezone.utc)
    iso, ts = now.isocalendar(), now.isoformat().replace("+00:00", "Z")
    path, wk_key = base / "telemetry.json", f"{iso.year}-W{iso.week:02d}"
    try:
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            raw = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raw = {}
        weeks = raw.get("weeks") if isinstance(raw, dict) and isinstance(raw.get("weeks"), dict) else {}
        wk = weeks.get(wk_key) if isinstance(weeks.get(wk_key), dict) else {}
        feats = wk.get("features") if isinstance(wk.get("features"), dict) else {}
        rec = feats.get(feature_id) if isinstance(feats.get(feature_id), dict) else {"uses": 0, "errors": 0, "timeouts": 0, "aborts": 0}
        prev = rec.get(kind) if isinstance(rec.get(kind), int) and not isinstance(rec.get(kind), bool) else 0
        rec.update({kind: prev + 1, "distinct_users": 1, "last_used_at": ts})
        feats[feature_id], weeks[wk_key] = rec, {"version": version, "active_users": 1, "features": feats}
        for old in sorted(weeks)[:-26]: weeks.pop(old, None)
        fd, tmp = tempfile.mkstemp(prefix=".telemetry.", dir=str(base))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"schema": "dragon.telemetry.v1", "repo": app, "source": "local_counters", "updated_at": ts, "weeks": weeks}, fh, indent=2, sort_keys=True)
            os.chmod(tmp, 0o600); os.replace(tmp, path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        return True
    except Exception: return False
