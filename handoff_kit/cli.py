"""Command line: card, template, demo. Exit 0 = no missing evidence, 1 = some missing, 2 = input error."""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .check import MISSING, check_evidence, file_state
from .model import InputError, load
from .render import as_json, markdown

TEMPLATE = {
    "it": '''# Scheda di passaggio di consegne per handoff-kit. Le prove vengono classificate dallo strumento:
# non scrivere "osservata" a mano, indica invece cosa controllare.
id = "TEST_FITTIZIO-HO-001"
revision = 1
title = "TEST_FITTIZIO_titolo"
date = "2026-01-15"
author = "TEST_FITTIZIO_autore"
summary = "TEST_FITTIZIO_sintesi"

[[files]]
path = "TEST_FITTIZIO_documento.txt"
note = "TEST_FITTIZIO_nota"

[[decisions]]
text = "TEST_FITTIZIO_decisione"
status = "decided"   # decided | open
why = "TEST_FITTIZIO_motivo"

[[evidence]]
claim = "TEST_FITTIZIO_il file esiste con questo contenuto"
kind = "file"        # file | output | reference
path = "TEST_FITTIZIO_documento.txt"
# sha256 = "..."     # facoltativo: senza impronta si conferma solo la presenza

[[evidence]]
claim = "TEST_FITTIZIO_i test sono passati"
kind = "output"
path = "TEST_FITTIZIO_output.txt"
expect = ["TEST_FITTIZIO_ESITO: 0 falliti"]

[[evidence]]
claim = "TEST_FITTIZIO_verifica fatta altrove"
kind = "reference"
source = "TEST_FITTIZIO_fonte"

[[next]]
step = "TEST_FITTIZIO_prossimo passo"
owner = "TEST_FITTIZIO_chi"
''',
}
TEMPLATE["en"] = TEMPLATE["it"].replace(
    "# Scheda di passaggio di consegne per handoff-kit. Le prove vengono classificate dallo strumento:\n"
    "# non scrivere \"osservata\" a mano, indica invece cosa controllare.",
    "# Handoff file for handoff-kit. Evidence is classified by the tool: do not write \"observed\" by hand,\n"
    "# say what to check instead.").replace(
    "# facoltativo: senza impronta si conferma solo la presenza", "# optional: without a hash only presence is confirmed")


class UsageError(Exception):
    pass


def _write(path: Path, text: str) -> None:
    """Atomic write: a temporary file in the same folder, then rename."""
    fd, tmp = tempfile.mkstemp(prefix=".handoff-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def build(handoff_path: Path, root: Path | None, lang: str) -> tuple[str, str, int]:
    h, raw = load(handoff_path)
    root = root if root is not None else handoff_path.parent
    if not root.is_dir():
        raise InputError(f"{root}: workspace folder not found")
    files = [file_state(root, f) for f in h.files]
    results = [check_evidence(root, e) for e in h.evidence]
    sha = hashlib.sha256(raw).hexdigest()
    workspace = root.resolve().name or str(root)
    md = markdown(h, files, results, handoff_path.name, sha, workspace, lang)
    js = as_json(h, files, results, handoff_path.name, sha, workspace)
    missing = sum(1 for r in results if r.status == MISSING)
    return md, js, missing


def cmd_card(args) -> int:
    src = Path(args.handoff)
    outs = [Path(p) for p in (args.out, args.json) if p]
    for out in outs:
        if out.resolve() == src.resolve():
            raise UsageError(f"{out}: output must not overwrite the handoff file")
        if not out.parent.is_dir():
            raise UsageError(f"{out.parent}: folder does not exist")
    if args.out and args.json and Path(args.out).resolve() == Path(args.json).resolve():
        raise UsageError("--out and --json must be different files")
    md, js, missing = build(src, Path(args.root) if args.root else None, args.lang)
    if args.out:
        _write(Path(args.out), md)
    else:
        sys.stdout.write(md)
    if args.json:
        _write(Path(args.json), js)
    print(f"handoff-kit: {'missing evidence: ' + str(missing) if missing else 'no missing evidence'}", file=sys.stderr)
    return 1 if missing else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="handoff-kit", description="Deterministic handoff card with observed, referenced and missing evidence.")
    p.add_argument("--version", action="version", version=f"handoff-kit {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("card", help="build the card from a handoff TOML file")
    c.add_argument("handoff")
    c.add_argument("--root", help="workspace folder the paths refer to (default: the handoff file's folder)")
    c.add_argument("--out", help="write the Markdown card here (default: standard output)")
    c.add_argument("--json", help="also write a JSON version")
    c.add_argument("--lang", choices=("it", "en"), default="it")
    t = sub.add_parser("template", help="print a starter handoff file")
    t.add_argument("--lang", choices=("it", "en"), default="it")
    d = sub.add_parser("demo", help="build the TEST_FITTIZIO demo in an empty folder")
    d.add_argument("--out", required=True)
    args = p.parse_args(argv)
    try:
        if args.cmd == "card":
            return cmd_card(args)
        if args.cmd == "template":
            sys.stdout.write(TEMPLATE[args.lang])
            return 0
        from .demo import run_demo
        return run_demo(Path(args.out))
    except (InputError, UsageError) as exc:
        print(f"handoff-kit: error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"handoff-kit: error: {exc}", file=sys.stderr)
        return 2
