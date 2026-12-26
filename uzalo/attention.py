"""Attention policy, priority inbox store, and break-time digest helpers for Ualo."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from uzalo.config import (
    ATTENTION_INBOX_PATH,
    ATTENTION_MODES,
    SettingsStore,
    _sanitize_checkin_times,
    _sanitize_terms,
    ensure_private_dir,
)

PRIORITY_RANK: dict[str, int] = {
    "critical": 0,
    "missed_call": 1,
    "vip": 2,
    "normal": 3,
}

_DISMISSED_TTL_SEC = 24 * 3600
_MAX_INBOX_ITEMS = 50
_GENERIC_SENDERS: frozenset[str] = frozenset({"", "ualo", "zalo", "ai do", "someone"})


def normalize_match_text(text: str) -> str:
    """Fold Vietnamese diacritics, đ/Đ, case, and whitespace for substring matching."""
    if not text or not isinstance(text, str):
        return ""
    replaced = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return " ".join(stripped.casefold().split())


def parse_csv_terms(raw: str) -> list[str]:
    """Parse comma- or newline-separated VIP contacts or urgent keywords."""
    if not raw or not isinstance(raw, str):
        return []
    parts = [part.strip() for part in raw.replace("\n", ",").split(",")]
    return _sanitize_terms(parts, [])


def list_recent_vip_candidates(
    inbox_store: InboxStore,
    current_vips: list[str],
    *,
    limit: int = 8,
    now_ts: int | None = None,
) -> list[dict[str, str]]:
    """Return deduplicated recent notification/call senders not yet covered by current_vips."""
    norm_vips = [
        norm for raw in current_vips if (norm := normalize_match_text(raw))
    ]
    items = inbox_store.list_items(include_dismissed=True, now_ts=now_ts)
    items.sort(key=lambda it: -int(it.get("last_ts") or 0))
    seen: set[str] = set()
    candidates: list[dict[str, str]] = []
    for entry in items:
        sender = " ".join(str(entry.get("sender") or "").replace(",", " ").strip().split())
        norm_sender = normalize_match_text(sender)
        if (
            not norm_sender
            or len(sender) > 80
            or norm_sender in _GENERIC_SENDERS
            or norm_sender in seen
        ):
            continue
        if any(vip in norm_sender for vip in norm_vips):
            continue
        seen.add(norm_sender)
        kind = "missed_call" if entry.get("kind") == "missed_call" else "message"
        candidates.append({"sender": sender, "kind": kind})
        if len(candidates) >= max(1, int(limit)):
            break
    return candidates


def parse_checkin_times(
    raw: str, fallback: tuple[str, ...] = ("11:30", "15:00", "17:30")
) -> list[str]:
    """Parse comma-separated HH:MM break-time check-in slots."""
    if not raw or not isinstance(raw, str):
        return list(fallback)
    parts = [part.strip() for part in raw.replace("\n", ",").split(",")]
    return _sanitize_checkin_times(parts, list(fallback))


def next_checkin_epoch(
    checkin_times: list[str], now: datetime | None = None
) -> int:
    """Return Unix epoch seconds for the next upcoming HH:MM break check-in."""
    current = now or datetime.now()
    slots = _sanitize_checkin_times(checkin_times, ["11:30", "15:00", "17:30"])
    candidates: list[datetime] = []
    for hhmm in slots:
        hour, minute = (int(x) for x in hhmm.split(":"))
        today_dt = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if today_dt > current:
            candidates.append(today_dt)
        else:
            candidates.append(today_dt + timedelta(days=1))
    return int(min(candidates).timestamp())


def format_relative_time(ts: int, now_ts: int | None = None) -> str:
    """Format Unix timestamp relative to now in concise Vietnamese."""
    now = int(time.time()) if now_ts is None else int(now_ts)
    diff = max(0, now - int(ts))
    if diff < 60:
        return "vừa xong"
    if diff < 3600:
        return f"{diff // 60} phút trước"
    if diff < 86400:
        return f"{diff // 3600} giờ trước"
    return f"{diff // 86400} ngày trước"


@dataclass
class MessageDecision:
    """Evaluation output for an incoming message notification."""

    allow_visual: bool
    allow_sound: bool
    allow_flash: bool
    urgent: bool
    priority: str
    reason: str
    coalesced_count: int
    display_title: str
    display_body: str
    queued_for_digest: bool
    urgency: str = "normal"
    item_id: str = ""


@dataclass
class CallDecision:
    """Evaluation output for an incoming call."""

    action: str  # "active" | "calm" | "silent"
    priority: str
    reason: str
    is_repeat_breakthrough: bool


@dataclass
class MissedCallDecision:
    """Evaluation output for a missed call."""

    allow_visual: bool
    allow_sound: bool
    allow_flash: bool
    priority: str
    reason: str
    urgency: str = "normal"
    item_id: str = ""


@dataclass
class DigestSummary:
    """Summary notification payload produced at a break check-in slot."""

    slot: str
    title: str
    body: str
    pending_count: int
    vip_count: int
    missed_count: int


def _better_priority(first: str, second: str) -> str:
    return (
        first
        if PRIORITY_RANK.get(first, 99) <= PRIORITY_RANK.get(second, 99)
        else second
    )


class InboxStore:
    """Atomic 0o600 JSON triage inbox shared between Desktop, Web, and break-time digests."""

    def __init__(self, path: Path = ATTENTION_INBOX_PATH) -> None:
        self.path = path
        ensure_private_dir(self.path.parent)

    def _read_raw(self, now_ts: int | None = None) -> dict[str, object]:
        now = int(time.time()) if now_ts is None else int(now_ts)
        if not self.path.is_file():
            return {"version": 1, "items": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"version": 1, "items": []}
        raw_items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(raw_items, list):
            return {"version": 1, "items": []}

        cleaned: list[dict[str, object]] = []
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            item_id = entry.get("id")
            if not isinstance(item_id, str) or not item_id:
                continue
            dismissed_at = int(entry.get("dismissed_at") or 0)
            if dismissed_at > 0 and (now - dismissed_at) > _DISMISSED_TTL_SEC:
                continue
            cleaned.append(
                {
                    "id": item_id,
                    "kind": str(entry.get("kind") or "message"),
                    "priority": str(entry.get("priority") or "normal"),
                    "sender": str(entry.get("sender") or "Ualo"),
                    "preview": str(entry.get("preview") or ""),
                    "count": max(1, int(entry.get("count") or 1)),
                    "first_ts": int(entry.get("first_ts") or now),
                    "last_ts": int(entry.get("last_ts") or now),
                    "tag": str(entry.get("tag") or ""),
                    "reason": str(entry.get("reason") or ""),
                    "dismissed_at": dismissed_at,
                }
            )
        return {"version": 1, "items": cleaned[-_MAX_INBOX_ITEMS:]}

    def _write_raw(self, payload: dict[str, object]) -> None:
        ensure_private_dir(self.path.parent)
        raw_json = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        fd, tmp_name = tempfile.mkstemp(
            prefix=".attention-inbox-", suffix=".tmp", dir=str(self.path.parent)
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(raw_json)
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, self.path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    def list_items(
        self,
        *,
        include_dismissed: bool = False,
        now_ts: int | None = None,
    ) -> list[dict[str, object]]:
        """Return inbox items ordered by priority (critical -> missed -> vip -> normal) then newest."""
        data = self._read_raw(now_ts=now_ts)
        items = list(data["items"])  # type: ignore[arg-type]
        if not include_dismissed:
            items = [it for it in items if int(it.get("dismissed_at") or 0) == 0]
        items.sort(
            key=lambda it: (
                PRIORITY_RANK.get(str(it.get("priority") or "normal"), 99),
                -int(it.get("last_ts") or 0),
            )
        )
        return items

    def pending_count(self, now_ts: int | None = None) -> int:
        """Return total count of undismissed triage cards."""
        return len(self.list_items(include_dismissed=False, now_ts=now_ts))

    def record_event(
        self,
        *,
        item_id: str,
        kind: str,
        priority: str,
        sender: str,
        preview: str,
        tag: str = "",
        reason: str = "",
        now_ts: int | None = None,
    ) -> dict[str, object]:
        """Insert or coalesce an event into the inbox and return the updated entry."""
        now = int(time.time()) if now_ts is None else int(now_ts)
        data = self._read_raw(now_ts=now)
        items: list[dict[str, object]] = list(data["items"])  # type: ignore[arg-type]

        existing = next(
            (
                it
                for it in items
                if it.get("id") == item_id and int(it.get("dismissed_at") or 0) == 0
            ),
            None,
        )
        if existing is not None:
            existing["count"] = int(existing.get("count") or 1) + 1
            if preview:
                existing["preview"] = preview[:240]
            existing["sender"] = sender or existing["sender"]
            existing["last_ts"] = now
            old_prio = str(existing.get("priority") or "normal")
            best_prio = _better_priority(old_prio, priority)
            existing["priority"] = best_prio
            if reason and best_prio == priority:
                existing["reason"] = reason
            entry = existing
        else:
            entry = {
                "id": item_id,
                "kind": kind,
                "priority": priority,
                "sender": sender or "Ualo",
                "preview": preview[:240],
                "count": 1,
                "first_ts": now,
                "last_ts": now,
                "tag": tag,
                "reason": reason,
                "dismissed_at": 0,
            }
            items.append(entry)

        if len(items) > _MAX_INBOX_ITEMS:
            items.sort(
                key=lambda it: (
                    0 if int(it.get("dismissed_at") or 0) == 0 else 1,
                    -int(it.get("last_ts") or 0),
                )
            )
            items = items[:_MAX_INBOX_ITEMS]

        self._write_raw({"version": 1, "items": items})
        return entry

    def dismiss_item(self, item_id: str, now_ts: int | None = None) -> bool:
        """Mark a single inbox entry dismissed without touching ZaloData."""
        now = int(time.time()) if now_ts is None else int(now_ts)
        data = self._read_raw(now_ts=now)
        items: list[dict[str, object]] = list(data["items"])  # type: ignore[arg-type]
        changed = False
        for it in items:
            if it.get("id") == item_id and int(it.get("dismissed_at") or 0) == 0:
                it["dismissed_at"] = now
                changed = True
        if changed:
            self._write_raw({"version": 1, "items": items})
        return changed

    def dismiss_all(self, now_ts: int | None = None) -> int:
        """Mark all active inbox entries dismissed and return how many changed."""
        now = int(time.time()) if now_ts is None else int(now_ts)
        data = self._read_raw(now_ts=now)
        items: list[dict[str, object]] = list(data["items"])  # type: ignore[arg-type]
        count = 0
        for it in items:
            if int(it.get("dismissed_at") or 0) == 0:
                it["dismissed_at"] = now
                count += 1
        if count > 0:
            self._write_raw({"version": 1, "items": items})
        return count


class AttentionEngine:
    """Shared policy evaluator for Focus modes, coalescing, breakthroughs, and digests."""

    def __init__(
        self,
        settings_store: SettingsStore,
        inbox_store: InboxStore | None = None,
    ) -> None:
        self.settings_store = settings_store
        self.inbox_store = inbox_store or InboxStore()
        self._last_sound_ts: float = 0.0
        self._burst_by_key: dict[str, dict[str, float | int]] = {}
        self._call_history: dict[str, list[float]] = {}

    @property
    def cfg(self):
        return self.settings_store.settings.attention

    def effective_mode(self, now_ts: float | None = None) -> tuple[str, bool]:
        """Return (mode, is_snoozed); active snooze overrides mode to deep_focus."""
        now = time.time() if now_ts is None else float(now_ts)
        snooze_until = int(self.cfg.snooze_until or 0)
        if snooze_until > now:
            return ("deep_focus", True)
        mode = self.cfg.mode if self.cfg.mode in ATTENTION_MODES else "calm"
        return (mode, False)

    def _matches_any(self, haystacks: tuple[str, ...], needles: list[str]) -> str | None:
        norm_haystacks = [normalize_match_text(h) for h in haystacks if h]
        for raw_needle in needles:
            norm_needle = normalize_match_text(raw_needle)
            if not norm_needle:
                continue
            if any(norm_needle in h for h in norm_haystacks):
                return raw_needle
        return None

    def _classify_text(self, sender: str, body: str) -> tuple[str, str]:
        kw_hit = self._matches_any((sender, body), self.cfg.urgent_keywords)
        if kw_hit is not None:
            return ("critical", f"Từ khóa khẩn: {kw_hit}")
        vip_hit = self._matches_any((sender,), self.cfg.vip_contacts)
        if vip_hit is not None:
            return ("vip", f"VIP: {vip_hit}")
        return ("normal", "")

    def evaluate_message(
        self,
        title: str,
        body: str = "",
        *,
        tag: str = "",
        silent: bool = False,
        now_ts: float | None = None,
    ) -> MessageDecision:
        """Decide whether a message triggers an OS notification/sound or sits quietly in Digest."""
        now = time.time() if now_ts is None else float(now_ts)
        now_int = int(now)
        sender = (title or "Ualo").strip()
        snippet = (body or "").strip()

        priority, reason = self._classify_text(sender, snippet)
        norm_sender = normalize_match_text(tag or sender) or "unknown"
        item_id = f"msg:{norm_sender}"

        inbox_entry = self.inbox_store.record_event(
            item_id=item_id,
            kind="message",
            priority=priority,
            sender=sender,
            preview=snippet,
            tag=tag,
            reason=reason,
            now_ts=now_int,
        )
        total_pending = int(inbox_entry.get("count") or 1)
        prefix = "[Khẩn] " if priority == "critical" else ("[VIP] " if priority == "vip" else "")
        count_suffix = f" ({total_pending} tin)" if total_pending > 1 else ""
        display_title = f"{prefix}{sender}{count_suffix}"
        display_body = snippet or "Tin nhắn mới"

        eff_mode, _ = self.effective_mode(now)
        is_breakthrough = priority in ("critical", "vip")

        if eff_mode == "deep_focus" and not is_breakthrough:
            return MessageDecision(
                allow_visual=False,
                allow_sound=False,
                allow_flash=False,
                urgent=False,
                priority=priority,
                reason=reason,
                coalesced_count=total_pending,
                display_title=display_title,
                display_body=display_body,
                queued_for_digest=True,
                urgency="low",
                item_id=item_id,
            )

        coalesce_sec = (
            self.cfg.active_coalesce_sec
            if eff_mode == "active"
            else self.cfg.calm_coalesce_sec
        )
        sound_cooldown_sec = (
            self.cfg.active_sound_cooldown_sec
            if eff_mode == "active"
            else self.cfg.calm_sound_cooldown_sec
        )

        burst = self._burst_by_key.get(item_id)
        if (
            burst is None
            or coalesce_sec <= 0
            or (now - float(burst["visual_ts"])) >= coalesce_sec
        ):
            allow_visual = True
            coalesced_count = 1
            self._burst_by_key[item_id] = {"visual_ts": now, "count": 1}
        else:
            coalesced_count = int(burst["count"]) + 1
            burst["count"] = coalesced_count
            allow_visual = priority == "critical"
            if allow_visual:
                burst["visual_ts"] = now

        if silent:
            allow_sound = False
        elif priority == "critical":
            allow_sound = True
            self._last_sound_ts = now
        elif not allow_visual and not is_breakthrough:
            allow_sound = False
        elif sound_cooldown_sec <= 0 or (now - self._last_sound_ts) >= sound_cooldown_sec:
            allow_sound = True
            self._last_sound_ts = now
        else:
            allow_sound = False

        if eff_mode == "active":
            allow_flash = allow_visual
        else:
            allow_flash = allow_visual and is_breakthrough

        urgency = "critical" if priority == "critical" else ("normal" if allow_visual else "low")

        return MessageDecision(
            allow_visual=allow_visual,
            allow_sound=allow_sound,
            allow_flash=allow_flash,
            urgent=(priority == "critical"),
            priority=priority,
            reason=reason,
            coalesced_count=total_pending,
            display_title=display_title,
            display_body=display_body,
            queued_for_digest=False,
            urgency=urgency,
            item_id=item_id,
        )

    def evaluate_incoming_call(
        self,
        caller: str,
        *,
        inviter: str = "",
        video: bool = False,
        group: bool = False,
        now_ts: float | None = None,
    ) -> CallDecision:
        """Decide how an incoming call alerts the user based on mode, VIP, and repeat calls."""
        now = time.time() if now_ts is None else float(now_ts)
        del video, group  # reserved for display formatting; policy applies uniformly
        caller_key = normalize_match_text(caller or inviter) or "unknown"
        window = max(30, int(self.cfg.repeat_call_window_sec))
        history = [
            ts for ts in self._call_history.get(caller_key, []) if (now - ts) <= window
        ]
        prior_count = len(history)
        history.append(now)
        self._call_history[caller_key] = history

        is_repeat = bool(self.cfg.repeat_call_breakthrough and prior_count >= 1)
        vip_hit = self._matches_any((caller, inviter), self.cfg.vip_contacts)
        eff_mode, _ = self.effective_mode(now)

        if is_repeat:
            priority = "critical"
            reason = "Gọi lặp lại khẩn"
        elif vip_hit is not None:
            priority = "vip"
            reason = f"VIP: {vip_hit}"
        else:
            priority = "normal"
            reason = ""

        if eff_mode == "active":
            return CallDecision("active", priority, reason, is_repeat)
        if eff_mode == "calm":
            action = "calm" if self.cfg.calm_call_no_focus_steal else "active"
            return CallDecision(action, priority, reason, is_repeat)

        # deep_focus or snoozed
        if vip_hit is not None or is_repeat:
            action = "calm" if self.cfg.calm_call_no_focus_steal else "active"
            return CallDecision(action, priority, reason, is_repeat)
        return CallDecision("silent", priority, "Đã lưu vào Tóm tắt giờ nghỉ", False)

    def evaluate_missed_call(
        self,
        caller: str,
        *,
        inviter: str = "",
        video: bool = False,
        now_ts: float | None = None,
    ) -> MissedCallDecision:
        """Always record missed call in triage inbox; notify via Ubuntu Notifications (urgency=low in Deep Focus non-VIP)."""
        now = time.time() if now_ts is None else float(now_ts)
        now_int = int(now)
        display_caller = (caller or inviter or "Ai đó").strip()
        caller_key = normalize_match_text(display_caller) or "unknown"
        vip_hit = self._matches_any((caller, inviter), self.cfg.vip_contacts)
        eff_mode, _ = self.effective_mode(now)

        item_id = f"call:{caller_key}"
        priority = "missed_call"
        reason = f"Cuộc gọi {'video ' if video else ''}nhỡ" + (
            f" · VIP: {vip_hit}" if vip_hit else ""
        )
        self.inbox_store.record_event(
            item_id=item_id,
            kind="missed_call",
            priority=priority,
            sender=display_caller,
            preview=reason,
            reason=reason,
            now_ts=now_int,
        )

        if eff_mode == "deep_focus" and vip_hit is None:
            return MissedCallDecision(
                False, False, False, priority, reason, urgency="low", item_id=item_id
            )
        if eff_mode == "active":
            return MissedCallDecision(
                True, True, True, priority, reason, urgency="normal", item_id=item_id
            )
        return MissedCallDecision(
            True,
            vip_hit is not None,
            vip_hit is not None,
            priority,
            reason,
            urgency="normal",
            item_id=item_id,
        )

    def check_due_digest(self, now_dt: datetime | None = None) -> DigestSummary | None:
        """Return a Break-time Digest summary once per scheduled HH:MM slot when pending > 0."""
        self.settings_store.load()
        if not self.cfg.digest_enabled:
            return None

        current = now_dt or datetime.now()
        hhmm = current.strftime("%H:%M")
        if hhmm not in self.cfg.checkin_times:
            return None

        slot = current.strftime("%Y-%m-%d %H:%M")
        if self.cfg.last_digest_slot == slot:
            return None

        now_epoch = int(current.timestamp())
        items = self.inbox_store.list_items(include_dismissed=False, now_ts=now_epoch)
        if not items:
            return None

        self.cfg.last_digest_slot = slot
        self.settings_store.save()

        vip_count = sum(1 for it in items if it.get("priority") in ("vip", "critical"))
        missed_count = sum(1 for it in items if it.get("kind") == "missed_call")
        top_names = ", ".join(str(it.get("sender") or "") for it in items[:3] if it.get("sender"))

        parts: list[str] = [f"{len(items)} tương tác đang chờ"]
        if missed_count:
            parts.append(f"{missed_count} cuộc gọi nhỡ")
        if vip_count:
            parts.append(f"{vip_count} VIP/Khẩn")
        summary_line = " · ".join(parts)
        if top_names:
            summary_line = f"{summary_line} ({top_names}). Nhấn để mở Ualo."

        return DigestSummary(
            slot=slot,
            title=f"Ualo — Tóm tắt giờ nghỉ ({hhmm})",
            body=summary_line,
            pending_count=len(items),
            vip_count=vip_count,
            missed_count=missed_count,
        )
