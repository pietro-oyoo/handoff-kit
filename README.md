# Handoff Kit

A Claude Code skill (in Italian) and a small local CLI that turn a handoff file into a **handoff card**: ID and revision, files, decisions, evidence and next step. The CLI checks the evidence itself and sorts it into three groups:

| Group | Meaning |
|---|---|
| **Observed** | checked now in the workspace folder: the file exists and matches the given SHA-256, or the captured output contains every expected text |
| **Referenced** | stated but not checkable here: an external reference, an output with no expected text, a path outside the workspace |
| **Missing** | a check was possible and failed: file not found, different SHA-256, expected text absent |

Evidence is **never promoted by assumption**: what the author writes in `claimed` is shown, never used. "Observed" confirms the file, not the truth of what the file says.

## Quick start

```bash
python -m handoff_kit demo --out handoff-demo
```

This builds an artificial workspace (`TEST_FITTIZIO_...` names and lines only) and writes `card-it.md`, `card-en.md` and `card.json`. The same output is committed in [`samples/`](samples/). Expected: 2 observed, 3 referenced, 3 missing, exit code 1.

Your own handoff:

```bash
python -m handoff_kit template --lang en > handoff.toml   # edit it
python -m handoff_kit card handoff.toml --out card.md --json card.json --lang en
```

Requires Python 3.11+, no other dependencies. Optional install: `pip install .` gives a `handoff-kit` command.

## Handoff file (TOML)

```toml
id = "TEST_FITTIZIO-HO-001"   # letters, digits, . _ -
revision = 2
title = "TEST_FITTIZIO_title"
date = "2026-01-15"            # optional, shown as written (no clock is read)
author = "TEST_FITTIZIO_author"
summary = "TEST_FITTIZIO_summary"

[[files]]                       # files touched: the card records size and SHA-256 found now
path = "TEST_FITTIZIO_file.txt"
note = "TEST_FITTIZIO_note"

[[decisions]]
text = "TEST_FITTIZIO_decision"
status = "decided"              # decided | open
why = "TEST_FITTIZIO_reason"

[[evidence]]
id = "E1"                       # optional, default E1, E2, ...
claim = "TEST_FITTIZIO_claim"
kind = "file"                   # file | output | reference
path = "TEST_FITTIZIO_file.txt"
sha256 = "..."                  # optional (file): without it only presence is confirmed
# expect = ["TEST_FITTIZIO_OK"] # output: every text must be in the captured output
# source = "..."                # reference: where the statement comes from
# claimed = "observed"          # recorded, never used to classify

[[next]]
step = "TEST_FITTIZIO_next_step"
owner = "TEST_FITTIZIO_owner"
```

Unknown keys are errors, so a typo (`sha265`) never passes silently. Paths are relative to `--root` (default: the handoff file's folder); absolute paths, `..`, and symbolic links that lead outside the workspace are not checked and the evidence stays *referenced*.

The card lists automatic next steps first and last: recover the missing evidence, and check referenced evidence at its source before relying on it.

Exit codes: `0` no missing evidence, `1` at least one missing, `2` input error. The card has no generation date: same input and same files give the same bytes.

## Claude Code skill

`.claude/skills/handoff-kit/SKILL.md` (Italian) tells Claude Code how to prepare a handoff: write only what was actually seen in the session, let the CLI classify the evidence, never mark anything observed by hand, and report missing and referenced evidence plainly.

## Limits

See [LIMITS.md](LIMITS.md). In short: "observed" is a check on files, not on the truth of their content; a captured output can be edited by hand; the card does not run commands.

## Development

```bash
python -m unittest discover -s tests -t .
```

The demo test regenerates `samples/` and compares it byte for byte. `MANIFEST.json` lists the SHA-256 of every file in the release; a test checks it when present.

---

## Guida rapida (italiano)

Handoff Kit produce una **scheda di passaggio di consegne** con ID e revisione, file, decisioni, prove e prossimo passo. Lo strumento controlla le prove da sé: **osservate** (verificate ora nella cartella di lavoro), **riferite** (dichiarate ma non verificabili qui), **mancanti** (la verifica è fallita). Non promuove mai una prova per supposizione: il campo `claimed` dell'autore viene mostrato, non usato.

```bash
python -m handoff_kit demo --out demo-consegne
python -m handoff_kit template > handoff.toml
python -m handoff_kit card handoff.toml --out scheda.md --json scheda.json
```

Codici di uscita: `0` nessuna prova mancante, `1` almeno una mancante, `2` errore nell'input. Python 3.11 o successivo, nessuna dipendenza. Limiti in [LIMITS.md](LIMITS.md).

## License

MIT, © 2026 Studio OYOO. See [LICENSE](LICENSE).
