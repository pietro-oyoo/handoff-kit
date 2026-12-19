"""Classify evidence by what the tool can check now, inside the workspace folder only.

observed    the tool checked the artefact itself: the file exists (and matches the given SHA-256),
            or the captured output exists and contains every expected text.
referenced  stated by someone but not checkable here: an external reference, an output with no
            expected text, a path outside the workspace. Never promoted, whatever the author claims.
missing     a check was possible and failed: file not found, different SHA-256, expected text absent.
"""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from .model import Evidence, FileItem

OBSERVED, REFERENCED, MISSING = "observed", "referenced", "missing"
STATUSES = (OBSERVED, REFERENCED, MISSING)
MAX_OUTPUT_BYTES = 20 * 1024 * 1024  # captured outputs larger than this are not searched


@dataclass
class FileState:
    item: FileItem
    state: str  # present / absent / outside / not_regular / unreadable
    size: int | None = None
    sha256: str = ""


@dataclass
class EvidenceResult:
    evidence: Evidence
    status: str
    reason: str  # a code, translated by the renderer
    detail: str = ""  # e.g. the missing expected text or the actual hash


def resolve(root: Path, rel: str) -> Path | None:
    """The path inside the workspace, or None if it is absolute, malformed or leads outside it."""
    if not rel or "\x00" in rel or os.path.isabs(rel) or rel.startswith(("~", "\\")) or (len(rel) > 1 and rel[1] == ":"):
        return None
    try:
        target = (root / rel).resolve()
        base = root.resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    return target if target == base or target.is_relative_to(base) else None


_RO = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_BINARY", 0)
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_NONBLOCK = getattr(os, "O_NONBLOCK", 0)  # a FIFO swapped in must not block the run
_DIR = getattr(os, "O_DIRECTORY", 0)


def _open_inside(root: Path, rel: str) -> tuple[str, int | None]:
    """Open a workspace file for reading: ("ok", fd) or (state, None), state in outside/absent/not_regular/unreadable.

    The path is resolved once (symbolic links that stay inside are allowed), then opened component by component
    from the workspace folder without following links, so a folder swapped for a link meanwhile cannot lead
    outside. Where the platform has no dir_fd support, the resolved path is opened directly.
    """
    target = resolve(root, rel)
    if target is None:
        return "outside", None
    try:
        base = root.resolve()
        parts = target.relative_to(base).parts
        if os.open in os.supports_dir_fd and _NOFOLLOW and _DIR:
            fd = os.open(base, _RO | _DIR)
            try:
                for part in parts[:-1]:
                    nxt = os.open(part, _RO | _DIR | _NOFOLLOW, dir_fd=fd)
                    os.close(fd)
                    fd = nxt
                if parts:
                    nxt = os.open(parts[-1], _RO | _NOFOLLOW | _NONBLOCK, dir_fd=fd)
                    os.close(fd)
                    fd = nxt
            except BaseException:
                os.close(fd)
                raise
        else:
            fd = os.open(target, _RO | _NOFOLLOW | _NONBLOCK)
    except FileNotFoundError:
        return "absent", None
    except (OSError, ValueError):
        return "unreadable", None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            return "not_regular", None
    except OSError:
        os.close(fd)
        return "unreadable", None
    return "ok", fd


def _hash(fd: int) -> tuple[int, str]:
    h = hashlib.sha256()
    size = 0
    with os.fdopen(fd, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest()


def file_state(root: Path, item: FileItem) -> FileState:
    state, fd = _open_inside(root, item.path)
    if fd is None:
        return FileState(item, state)
    try:
        size, digest = _hash(fd)
    except OSError:
        return FileState(item, "unreadable")
    return FileState(item, "present", size, digest)


_EV_STATE = {"outside": (REFERENCED, "outside_workspace"), "absent": (MISSING, "not_found"),
             "not_regular": (MISSING, "not_a_file"), "unreadable": (MISSING, "unreadable")}


def check_evidence(root: Path, ev: Evidence) -> EvidenceResult:
    if ev.kind == "reference":
        return EvidenceResult(ev, REFERENCED, "external_reference", ev.source)
    state, fd = _open_inside(root, ev.path)
    if fd is None:
        status, reason = _EV_STATE[state]
        return EvidenceResult(ev, status, reason, ev.path)
    try:
        if ev.kind == "file":
            _, digest = _hash(fd)
            if ev.sha256 and digest != ev.sha256:
                return EvidenceResult(ev, MISSING, "hash_differs", digest)
            return EvidenceResult(ev, OBSERVED, "hash_matches" if ev.sha256 else "file_present", digest)
        # output: size and content come from the same open file
        with os.fdopen(fd, "rb") as fh:
            if not ev.expect:
                return EvidenceResult(ev, REFERENCED, "no_expected_text", ev.path)
            if os.fstat(fh.fileno()).st_size > MAX_OUTPUT_BYTES:
                return EvidenceResult(ev, REFERENCED, "output_too_large", ev.path)
            data = fh.read(MAX_OUTPUT_BYTES + 1)
        if len(data) > MAX_OUTPUT_BYTES:
            return EvidenceResult(ev, REFERENCED, "output_too_large", ev.path)
        text = data.decode("utf-8", errors="replace")
    except OSError:
        return EvidenceResult(ev, MISSING, "unreadable", ev.path)
    absent = [e for e in ev.expect if e not in text]
    if absent:
        return EvidenceResult(ev, MISSING, "expected_text_absent", absent[0])
    return EvidenceResult(ev, OBSERVED, "expected_text_found", "; ".join(ev.expect))
