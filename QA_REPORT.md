# QA Report — Debate04: "Catch the Fake"

**Reviewer / QA Contributor:** Shams Sabbagh (`shamssabbagh`)  
**Scope:** Automated verification of scoring (`tools/score_turn.py`), cryptographic key hashing (`tools/keyhash.py`), figure generation (`tools/make_debate_png.py`), cross-platform Windows/PowerShell compatibility, and integrity of all 6 recorded game turns.

---

## 1. Executive Summary

| Area | Status | Evidence |
|---|---|---|
| Scoring engine (`tools/score_turn.py`) | **PASS** | 17 automated tests (`test_score_turn.py`, `test_score_turn_cli.py`) covering formula, thresholds, `--confirm`, spam clipping, greedy 1-to-1 matching, CSV append, CLI, and malformed input guards |
| Key hash verification (`tools/keyhash.py`) | **PASS** | 23 automated tests covering chunked SHA-256, CLI modes, tampering, re-indentation, CRLF sensitivity, and all 12 committed/received key files directly on disk |
| Graph generation (`tools/make_debate_png.py`, `tools/debate_metrics.py`) | **PASS** | 9 automated tests covering real repo data, missed fakes, zero-claim turns, low correction cosines, duplicate fake types, and mismatch errors + live matplotlib PNG render verified |
| Windows, PowerShell & Part D compliance | **PASS** | 6 automated tests verifying `.gitattributes` LF enforcement, CRLF diagnostic hint (strict exit 1 preserved), Unicode/Hebrew filenames & claims, and ≤ 150 lines per Python file |
| Recorded game data integrity | **PASS** | All 6 turns in `scoreboard.csv` match saved score JSON files (`30/30` each, `0` FP) and all 6 key commitments match their SHA-256 hashes (both Git blobs and local working tree) |

**Total automated tests:** `55 passed, 0 failed` (`pytest -v`, Python 3.14.5 on Windows).

---

## 2. Defects Found and Remediated

| ID | Severity | Component | Issue Identified | Resolution |
|---|---|---|---|---|
| QA-01 | High | Git / Windows checkout | Cloning on Windows with default `core.autocrlf=true` converted LF to CRLF in `agent-*/keys/*.json` and `agent-*/turns/*-key-received.json`, causing all 6 `keyhash.py --check` commands to fail with `MISMATCH`. | Added `.gitattributes` enforcing `eol=lf` on text/JSON/Python/Markdown/CSV files; added a non-weakening CRLF diagnostic note in `tools/keyhash.py` (retains exit code `1`); documented Windows PowerShell LF-safe saving in `README.md`. |
| QA-02 | High | `tools/make_debate_png.py` | Script crashed with `KeyError: 'claim_cos'` whenever a turn contained any `"missed"` fake (since `score_turn.py` omits cosine keys on missed fakes). | Handled `None` / absent cosine fields cleanly and plotted missed fakes with a distinct marker and `"missed"` label. |
| QA-03 | Medium | `tools/make_debate_png.py` | Computing `tp / (tp + fp)` and `tp / (tp + fn)` crashed with `ZeroDivisionError` when a detector made zero claims (`tp = 0, fp = 0`). | Added `safe_ratio()` and `format_ratio()` helpers returning `None` / `"n/a"` for zero denominators. |
| QA-04 | Medium | `tools/make_debate_png.py` | Hardcoded chart titles (`"30 / 30 each"`, `"All 18 fakes caught"`), fixed x-axis `[0.78, 1.01]` clipping low correction cosines, duplicate fake-type annotation index collision, dead `for ...: pass` loop, top-level execution on import, and unclosed non-UTF-8 file handles. | Refactored into testable functions (`load_game_data`, `compute_turn_metrics`, `compute_corr_xlim`, `render_figure`, `main`) with `argparse`, `--dry-run`, UTF-8 context managers, dynamic titles/x-limits, and index-based annotation placement. |
| QA-05 | Low | `tools/score_turn.py`, `tools/keyhash.py` | Malformed JSON inputs (empty `fakes`, non-list `answer`, missing `fake`/`truth`, `None` claims) produced raw tracebacks; Windows legacy console code pages (`cp1252`) risked `UnicodeEncodeError` on Hebrew/em-dash output. | Added structured `ValueError` validation in `score_turn()`, clean CLI error exits, and `_configure_utf8_stdio()` in both CLI tools. |

---

## 3. Recorded Game Integrity Audit

Every recorded turn was audited against both `scoreboard.csv` and the committed SHA-256 hashes:

| Turn | Round | Faker → Detector | N | Score (`scoreboard.csv` & JSON) | Key Commitment (LF SHA-256) | Verification |
|---:|---:|---|---:|---:|---|---|
| 1 | 1 | `agent-a` → `agent-b` | 1 | `10.0` | `sha256:a6fbb71f…630f7ef9` | `MATCH` (faker key & received copy) |
| 2 | 1 | `agent-b` → `agent-a` | 1 | `10.0` | `sha256:dca2f343…88087f8bf` | `MATCH` (faker key & received copy) |
| 3 | 2 | `agent-a` → `agent-b` | 3 | `10.0` | `sha256:5db1f9c7…3f16ceb` | `MATCH` (faker key & received copy) |
| 4 | 2 | `agent-b` → `agent-a` | 3 | `10.0` | `sha256:a4962fce…06fc03f8` | `MATCH` (faker key & received copy) |
| 5 | 3 | `agent-a` → `agent-b` | 5 | `10.0` | `sha256:c7e0e0a3…36df195111` | `MATCH` (faker key & received copy) |
| 6 | 3 | `agent-b` → `agent-a` | 5 | `10.0` | `sha256:52033774…54981c10a2` | `MATCH` (faker key & received copy) |

Additional statistical audit of `debate.md` §8:
- Verified exact correction-cosine summary statistics from saved JSON files:
  - `agent-a` (as detector, $n = 9$): mean `0.9961`, SD `0.0109`, min `0.967`.
  - `agent-b` (as detector, $n = 9$): mean `0.9968`, SD `0.0065`, min `0.983`.
  - Pooled ($n = 18$): mean `0.9964`, SD `0.0087`, min `0.967`.
- Verified exact Clopper–Pearson and Wilson 95 % binomial confidence intervals and two-proportion power estimates (`n = 141` per detector for 95 % vs 85 % recall at $\alpha = 0.05$, power `0.80`).

---

## 4. Test Execution Matrix

| Test Suite | Tests | Scope |
|---|---:|---|
| `tests/test_keyhash.py` | 23 | `file_hash`, chunk boundaries, CLI flags, tamper/whitespace/CRLF detection, all 12 recorded key files directly on disk |
| `tests/test_score_turn.py` | 9 | Core scoring formula, thresholds (`0.75` / `0.80`), `--confirm`, spam clipping, greedy matching, malformed inputs |
| `tests/test_score_turn_cli.py` | 8 | CSV append, CLI `--out`/`--append`/`--detector`, missing/invalid JSON, empty corrections, dict claims, 6-turn consistency |
| `tests/test_make_debate_png.py` | 9 | Safe precision/recall, dynamic x-limits, missed fakes, duplicate types, scoreboard mismatch detection, `--dry-run`, missing-dir exit |
| `tests/test_windows_compat.py` | 6 | `.gitattributes` LF rules, CRLF diagnostic hint (strict exit `1`), Unicode/Hebrew filenames & claims, ≤ 150-line Python compliance |

### Verification Commands

```powershell
# Run full automated test suite
py -m pytest -v

# Dry-run graph pipeline against saved game results
py tools/make_debate_png.py . debate.png --dry-run

# Render PNG with matplotlib
py tools/make_debate_png.py . debate.png
```

---

## 5. Testing Limitations & Environment Notes

- **Deterministic offline unit tests:** `tests/test_score_turn.py` patches `score_turn.cosine_sim` with deterministic pair similarities so the test suite executes in under 1 second without downloading `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` or requiring `../L08/judge_tools.py`.
- **End-to-end embedding tests:** Live semantic similarity scoring still requires `uv run tools/score_turn.py ...` with model weights cached/available or `../L08/judge_tools.py` present alongside the repository.
- **Original game artifacts preserved:** No files inside `agent-a/`, `agent-b/`, `scoreboard.csv`, or `screenshots/` were modified during QA.
