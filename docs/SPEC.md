# Handoff Kit v0.1 - Specification

## Problem
When work passes between sessions or people, the handoff note mixes what was checked, what someone said and what is assumed. The next person cannot tell which claims are backed by evidence on hand.

## Goals
- One card per handoff with ID and revision, files, decisions, evidence and next step.
- Evidence classified by the tool, never by the author: observed / referenced / missing.
- Deterministic: same input and files give the same bytes (no clock, no environment data).
- Local and offline; no dependencies.

## Non-goals (v0.1)
- Running tests or commands to produce evidence (the reader re-runs them).
- Signing or timestamping cards.
- Reading anything outside the workspace folder.

## Requirements and acceptance
| Requirement | Acceptance (tested) |
|---|---|
| `file` evidence observed only if present (and SHA-256 equal when given) | hash match, presence, mismatch, absent, directory |
| `output` evidence observed only if every expected text is present | partial match is missing; no expected text is referenced |
| `reference` evidence always referenced; `claimed` never changes the class | demo E3, E4 |
| Paths outside the workspace not read | `..`, absolute, `~`, `C:\`, NUL, symlink out |
| Unknown keys and invalid values rejected (exit 2) | model tests |
| Output never overwrites the input; atomic writes | CLI tests |
| Text from the input cannot inject Markdown structure or control characters | CLI test |
| Demo is artificial (`TEST_FITTIZIO_...`) and reproduces `samples/` byte for byte | demo tests |
| Review fixes: `\|` in a path cannot forge table cells; overlong paths and FIFOs do not crash or block; files opened without following links after resolution | `ReviewRegressionTest`, `ReviewRegressionCliTest` |

## Test strategy
Unit tests for the model and each evidence outcome; CLI tests for exit codes, determinism and injection; end-to-end demo compared byte for byte with `samples/`; manifest check. Run on Python 3.11 and 3.13, offline.
