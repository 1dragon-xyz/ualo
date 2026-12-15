"""Idempotent runtime patches for the extracted UZalo Desktop app.asar bundle."""

from __future__ import annotations

import hashlib
import json
import os
import struct
import tempfile
from collections.abc import Callable
from pathlib import Path

from uzalo.config import DESKTOP_APPDIR_PATH

_NETWORK_NOTICE_OLD = """function showNetworkNotice(state) {
\tconst el = $("networkNotice");
\tclearTimeout(networkNoticeTimer);
\tnetworkNoticeTimer = null;
\tif (state === "stable") {
\t\tel.classList.add("hide");
\t\treturn;
\t}
\tif (state === "unstable") {
\t\tel.textContent = tr("unstableConnection");
\t\tel.classList.remove("hide");
\t\treturn;
\t}
\tif (state === "switching") {"""

_NETWORK_NOTICE_NEW = """function showNetworkNotice(netState) {
\tconst el = $("networkNotice");
\tclearTimeout(networkNoticeTimer);
\tnetworkNoticeTimer = null;
\tif (netState === "stable" || state.phase !== "connected") {
\t\tel.classList.add("hide");
\t\treturn;
\t}
\tif (netState === "unstable") {
\t\tel.textContent = tr("unstableConnection");
\t\tel.classList.remove("hide");
\t\treturn;
\t}
\tif (netState === "switching") {"""

_ENDED_RESET_OLD = """\tif (state.phase === "ended") {
\t\tpushToTalkHeld = false;"""

_ENDED_RESET_NEW = """\tif (state.phase === "ended") {
\t\tshowNetworkNotice("stable");
\t\tpushToTalkHeld = false;"""


def patch_zcall_call_js(source: str) -> tuple[str, bool]:
    """Suppress false unstable-connection banners before an outgoing call connects."""
    if _NETWORK_NOTICE_NEW in source and _ENDED_RESET_NEW in source:
        return source, False

    updated = source
    if _NETWORK_NOTICE_OLD in updated:
        updated = updated.replace(_NETWORK_NOTICE_OLD, _NETWORK_NOTICE_NEW, 1)
    elif _NETWORK_NOTICE_NEW not in updated:
        raise ValueError("Unable to locate showNetworkNotice() anchor in call.js")

    if _ENDED_RESET_OLD in updated:
        updated = updated.replace(_ENDED_RESET_OLD, _ENDED_RESET_NEW, 1)
    elif _ENDED_RESET_NEW not in updated:
        raise ValueError("Unable to locate ended-phase reset anchor in call.js")

    return updated, updated != source


def _collect_leaf_entries(
    node: dict[str, object], prefix: str = ""
) -> list[tuple[str, dict[str, object]]]:
    entries: list[tuple[str, dict[str, object]]] = []
    files = node.get("files")
    if not isinstance(files, dict):
        return entries
    for name, child in files.items():
        if not isinstance(child, dict):
            continue
        rel_path = f"{prefix}/{name}" if prefix else name
        if "files" in child:
            entries.extend(_collect_leaf_entries(child, rel_path))
        else:
            entries.append((rel_path, child))
    return entries


def _update_sha256_integrity(entry: dict[str, object], payload: bytes) -> None:
    integrity = entry.get("integrity")
    if not isinstance(integrity, dict):
        return
    block_size_raw = integrity.get("blockSize")
    block_size = (
        int(block_size_raw)
        if isinstance(block_size_raw, int) and block_size_raw > 0
        else 4 * 1024 * 1024
    )
    integrity["algorithm"] = "SHA256"
    integrity["hash"] = hashlib.sha256(payload).hexdigest()
    if payload:
        integrity["blocks"] = [
            hashlib.sha256(payload[i : i + block_size]).hexdigest()
            for i in range(0, len(payload), block_size)
        ]
    else:
        integrity["blocks"] = [hashlib.sha256(b"").hexdigest()]


def patch_asar_files(
    asar_path: Path,
    transforms: dict[str, Callable[[bytes], tuple[bytes, bool]]],
) -> list[str]:
    """Patch matching files inside an ASAR archive, preserving Pickle framing and SHA-256."""
    raw = asar_path.read_bytes()
    if len(raw) < 16:
        raise ValueError(f"Invalid ASAR header in {asar_path}")

    header_flag, container_size, header_pickle_size, json_len = struct.unpack(
        "<IIII", raw[:16]
    )
    if header_flag != 4 or container_size != header_pickle_size + 4:
        raise ValueError(f"Unexpected ASAR Pickle layout in {asar_path}")

    data_offset = 8 + container_size
    if 16 + json_len > data_offset or data_offset > len(raw):
        raise ValueError(f"Corrupt ASAR header bounds in {asar_path}")

    header = json.loads(raw[16 : 16 + json_len].decode("utf-8"))
    leaf_entries = _collect_leaf_entries(header)

    changed_paths: list[str] = []
    rebuilt_chunks: list[tuple[dict[str, object], bytes, bool]] = []
    for rel_path, entry in leaf_entries:
        if entry.get("unpacked") or "link" in entry or "offset" not in entry:
            continue
        orig_offset = int(str(entry["offset"]))
        orig_size = int(str(entry["size"]))
        start = data_offset + orig_offset
        end = start + orig_size
        if start < data_offset or end > len(raw):
            raise ValueError(f"Out-of-bounds ASAR entry {rel_path} in {asar_path}")
        chunk = raw[start:end]
        file_changed = False
        if rel_path in transforms:
            chunk, file_changed = transforms[rel_path](chunk)
            if file_changed:
                changed_paths.append(rel_path)
        rebuilt_chunks.append((entry, chunk, file_changed))

    if not changed_paths:
        return []

    cursor = 0
    for entry, chunk, file_changed in rebuilt_chunks:
        entry["offset"] = str(cursor)
        entry["size"] = len(chunk)
        if file_changed:
            _update_sha256_integrity(entry, chunk)
        cursor += len(chunk)

    header_json = json.dumps(
        header, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    pad_len = (-len(header_json)) % 4
    padded_json = header_json + (b"\x00" * pad_len)
    new_pickle_size = 4 + len(padded_json)
    new_container_size = new_pickle_size + 4
    prefix = struct.pack("<IIII", 4, new_container_size, new_pickle_size, len(header_json))

    fd, tmp_name = tempfile.mkstemp(
        prefix=".app-", suffix=".asar.tmp", dir=str(asar_path.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(prefix)
            handle.write(padded_json)
            for _entry, chunk, _file_changed in rebuilt_chunks:
                handle.write(chunk)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, asar_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    return changed_paths


def apply_desktop_runtime_patches(appdir: Path = DESKTOP_APPDIR_PATH) -> list[str]:
    """Apply runtime fixes to the extracted UZalo Desktop app.asar if present."""
    asar_path = appdir / "resources" / "app.asar"
    if not asar_path.is_file():
        return []

    def _transform_call_js(raw_bytes: bytes) -> tuple[bytes, bool]:
        updated, changed = patch_zcall_call_js(raw_bytes.decode("utf-8"))
        return (updated.encode("utf-8") if changed else raw_bytes), changed

    return patch_asar_files(
        asar_path,
        {"build/plugins/zcall/ui/call.js": _transform_call_js},
    )
