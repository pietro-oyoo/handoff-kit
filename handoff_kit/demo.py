"""TEST_FITTIZIO demo: an artificial workspace and a handoff file that exercises every evidence outcome."""

from __future__ import annotations

import hashlib
import io
from contextlib import redirect_stderr
from pathlib import Path

DOC_01 = "TEST_FITTIZIO_RIGA_001\nTEST_FITTIZIO_RIGA_002\nTEST_FITTIZIO_RIGA_003\n"
DOC_02 = "TEST_FITTIZIO_RIGA_101\nTEST_FITTIZIO_RIGA_102\n"
OUTPUT = "TEST_FITTIZIO_AVVIO\nTEST_FITTIZIO_ESITO: 12 passati, 0 falliti\nTEST_FITTIZIO_FINE\n"
LOG = "TEST_FITTIZIO_LOG_001\nTEST_FITTIZIO_LOG_002\n"
WRONG_HASH = "0" * 64


def handoff_toml() -> str:
    h1 = hashlib.sha256(DOC_01.encode()).hexdigest()
    return f'''# TEST_FITTIZIO demo handoff: every value is an artificial marker.
id = "TEST_FITTIZIO-HO-001"
revision = 2
title = "TEST_FITTIZIO_titolo_passaggio_001"
date = "2026-01-15"
author = "TEST_FITTIZIO_autore_A"
summary = "TEST_FITTIZIO_sintesi_001"

[[files]]
path = "TEST_FITTIZIO_documento_01.txt"
note = "TEST_FITTIZIO_nota_file_01"

[[files]]
path = "TEST_FITTIZIO_documento_02.txt"
note = "TEST_FITTIZIO_nota_file_02"

[[files]]
path = "TEST_FITTIZIO_documento_03.txt"
note = "TEST_FITTIZIO_nota_file_03"

[[decisions]]
text = "TEST_FITTIZIO_decisione_001"
status = "decided"
why = "TEST_FITTIZIO_motivo_001"

[[decisions]]
text = "TEST_FITTIZIO_decisione_002"
status = "open"

[[evidence]]
id = "E1"
claim = "TEST_FITTIZIO_affermazione_001 (file con impronta)"
kind = "file"
path = "TEST_FITTIZIO_documento_01.txt"
sha256 = "{h1}"

[[evidence]]
id = "E2"
claim = "TEST_FITTIZIO_affermazione_002 (output con testo atteso)"
kind = "output"
path = "TEST_FITTIZIO_output_test.txt"
expect = ["TEST_FITTIZIO_ESITO: 12 passati, 0 falliti"]

[[evidence]]
id = "E3"
claim = "TEST_FITTIZIO_affermazione_003 (riferimento esterno dichiarato osservato)"
kind = "reference"
source = "TEST_FITTIZIO_fonte_esterna_001"
claimed = "observed"

[[evidence]]
id = "E4"
claim = "TEST_FITTIZIO_affermazione_004 (output senza testo atteso)"
kind = "output"
path = "TEST_FITTIZIO_log.txt"
claimed = "observed"

[[evidence]]
id = "E5"
claim = "TEST_FITTIZIO_affermazione_005 (percorso fuori dalla cartella)"
kind = "file"
path = "../TEST_FITTIZIO_fuori_cartella.txt"

[[evidence]]
id = "E6"
claim = "TEST_FITTIZIO_affermazione_006 (file assente)"
kind = "file"
path = "TEST_FITTIZIO_documento_03.txt"

[[evidence]]
id = "E7"
claim = "TEST_FITTIZIO_affermazione_007 (impronta diversa)"
kind = "file"
path = "TEST_FITTIZIO_documento_02.txt"
sha256 = "{WRONG_HASH}"

[[evidence]]
id = "E8"
claim = "TEST_FITTIZIO_affermazione_008 (testo atteso assente)"
kind = "output"
path = "TEST_FITTIZIO_output_test.txt"
expect = ["TEST_FITTIZIO_ESITO: 13 passati"]

[[next]]
step = "TEST_FITTIZIO_passo_001"
owner = "TEST_FITTIZIO_autore_B"
'''


def run_demo(out: Path) -> int:
    from .cli import UsageError, build, _write

    if out.exists() and any(out.iterdir()):
        raise UsageError(f"{out}: folder is not empty; choose a new or empty folder")
    ws = out / "TEST_FITTIZIO_lavoro"
    ws.mkdir(parents=True)
    for name, text in (("TEST_FITTIZIO_documento_01.txt", DOC_01), ("TEST_FITTIZIO_documento_02.txt", DOC_02),
                       ("TEST_FITTIZIO_output_test.txt", OUTPUT), ("TEST_FITTIZIO_log.txt", LOG),
                       ("handoff.toml", handoff_toml())):
        (ws / name).write_text(text, encoding="utf-8", newline="\n")
    # a file just outside the workspace: it exists, but the tool must not look at it
    (out / "TEST_FITTIZIO_fuori_cartella.txt").write_text("TEST_FITTIZIO_FUORI\n", encoding="utf-8", newline="\n")
    code = 0
    for lang in ("it", "en"):
        md, js, missing = build(ws / "handoff.toml", ws, lang)
        _write(out / f"card-{lang}.md", md)
        code = 1 if missing else 0
    _write(out / "card.json", js)
    print(f"Demo written to {out}: card-it.md, card-en.md, card.json (workspace TEST_FITTIZIO_lavoro/)")
    print(f"Expected: 2 observed (E1, E2), 3 referenced (E3, E4, E5), 3 missing (E6, E7, E8); exit code {code}")
    return code
