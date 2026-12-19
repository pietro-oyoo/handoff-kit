"""Load and validate a handoff file (TOML). Unknown keys are errors, so a typo never passes silently."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")
KINDS = ("file", "output", "reference")
DECISION_STATUS = ("decided", "open")


class InputError(Exception):
    """The handoff file cannot be used."""


@dataclass
class FileItem:
    path: str
    note: str = ""


@dataclass
class Decision:
    text: str
    status: str = "decided"
    why: str = ""


@dataclass
class Evidence:
    id: str
    claim: str
    kind: str
    path: str = ""
    sha256: str = ""
    expect: list[str] = field(default_factory=list)
    source: str = ""
    claimed: str = ""  # what the author says; recorded, never used to classify


@dataclass
class Step:
    step: str
    owner: str = ""


@dataclass
class Handoff:
    id: str
    revision: int
    title: str
    date: str = ""
    author: str = ""
    summary: str = ""
    files: list[FileItem] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    next: list[Step] = field(default_factory=list)


def _text(value, where: str, required: bool = False, limit: int = 4000) -> str:
    if value is None:
        if required:
            raise InputError(f"{where}: missing")
        return ""
    if not isinstance(value, str):
        raise InputError(f"{where}: must be text")
    value = value.strip()
    if required and not value:
        raise InputError(f"{where}: empty")
    if len(value) > limit:
        raise InputError(f"{where}: longer than {limit} characters")
    return value


def _keys(table: dict, allowed: set[str], where: str) -> None:
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise InputError(f"{where}: unknown key(s) {', '.join(unknown)} (allowed: {', '.join(sorted(allowed))})")


def _list(data: dict, key: str) -> list[dict]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise InputError(f"[[{key}]] must be a list of tables")
    return value


def parse(data: dict) -> Handoff:
    _keys(data, {"id", "revision", "title", "date", "author", "summary", "files", "decisions", "evidence", "next"}, "top level")
    hid = _text(data.get("id"), "id", required=True)
    if not ID_RE.match(hid):
        raise InputError("id: use letters, digits, '.', '_' or '-' (max 80)")
    rev = data.get("revision")
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
        raise InputError("revision: must be a whole number >= 1")
    date = data.get("date", "")
    if not isinstance(date, str):  # a bare TOML date is not accepted: keep exactly what the author wrote
        raise InputError('date: write it as text, e.g. date = "2026-01-15"')
    h = Handoff(id=hid, revision=rev, title=_text(data.get("title"), "title", required=True, limit=200),
                date=_text(date, "date", limit=40), author=_text(data.get("author"), "author", limit=200),
                summary=_text(data.get("summary"), "summary"))

    for i, t in enumerate(_list(data, "files"), 1):
        _keys(t, {"path", "note"}, f"files[{i}]")
        h.files.append(FileItem(_text(t.get("path"), f"files[{i}].path", required=True, limit=500),
                                _text(t.get("note"), f"files[{i}].note", limit=500)))

    for i, t in enumerate(_list(data, "decisions"), 1):
        _keys(t, {"text", "status", "why"}, f"decisions[{i}]")
        status = _text(t.get("status"), f"decisions[{i}].status") or "decided"
        if status not in DECISION_STATUS:
            raise InputError(f"decisions[{i}].status: use one of {', '.join(DECISION_STATUS)}")
        h.decisions.append(Decision(_text(t.get("text"), f"decisions[{i}].text", required=True), status,
                                    _text(t.get("why"), f"decisions[{i}].why")))

    seen: set[str] = set()
    for i, t in enumerate(_list(data, "evidence"), 1):
        where = f"evidence[{i}]"
        _keys(t, {"id", "claim", "kind", "path", "sha256", "expect", "source", "claimed"}, where)
        eid = _text(t.get("id"), f"{where}.id") or f"E{i}"
        if not ID_RE.match(eid) or eid in seen:
            raise InputError(f"{where}.id: '{eid}' is not a valid unique id")
        seen.add(eid)
        kind = _text(t.get("kind"), f"{where}.kind", required=True)
        if kind not in KINDS:
            raise InputError(f"{where}.kind: use one of {', '.join(KINDS)}")
        expect = t.get("expect", [])
        if isinstance(expect, str):
            expect = [expect]
        if not isinstance(expect, list) or not all(isinstance(x, str) and x for x in expect):
            raise InputError(f"{where}.expect: must be a non-empty text or a list of non-empty texts")
        ev = Evidence(id=eid, claim=_text(t.get("claim"), f"{where}.claim", required=True), kind=kind,
                      path=_text(t.get("path"), f"{where}.path", limit=500),
                      sha256=_text(t.get("sha256"), f"{where}.sha256", limit=64).lower(),
                      expect=expect, source=_text(t.get("source"), f"{where}.source", limit=500),
                      claimed=_text(t.get("claimed"), f"{where}.claimed", limit=100))
        if kind in ("file", "output") and not ev.path:
            raise InputError(f"{where}.path: required for kind '{kind}'")
        if kind == "reference" and (ev.path or ev.sha256 or ev.expect):
            raise InputError(f"{where}: a 'reference' has only claim and source; use kind 'file' or 'output' to check a file")
        if ev.sha256 and (kind != "file" or not SHA_RE.match(ev.sha256)):
            raise InputError(f"{where}.sha256: only for kind 'file', 64 hexadecimal characters")
        if ev.expect and kind != "output":
            raise InputError(f"{where}.expect: only for kind 'output'")
        h.evidence.append(ev)

    for i, t in enumerate(_list(data, "next"), 1):
        _keys(t, {"step", "owner"}, f"next[{i}]")
        h.next.append(Step(_text(t.get("step"), f"next[{i}].step", required=True), _text(t.get("owner"), f"next[{i}].owner", limit=200)))
    return h


def load(path: Path) -> tuple[Handoff, bytes]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc.strerror or exc})") from None
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise InputError(f"{path}: not UTF-8 text") from None
    except tomllib.TOMLDecodeError as exc:
        raise InputError(f"{path}: invalid TOML ({exc})") from None
    return parse(data), raw
