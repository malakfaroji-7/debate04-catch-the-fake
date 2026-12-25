# Debate04: "Catch the Fake" (תפוס את הזיוף)

The game rules are in [`RULES.md`](RULES.md). Each agent's instructions are in
[`agent-a/CLAUDE.md`](agent-a/CLAUDE.md) and [`agent-b/CLAUDE.md`](agent-b/CLAUDE.md).
Claude Code loads these automatically when a session starts in that folder.

```
Debate04/
├── .gitattributes           enforces LF line endings for cross-OS SHA-256 stability
├── CONTRIBUTING.md          contributor guide, setup, and PR checklist
├── QA_REPORT.md             QA verification report, fixed edge cases, and audit table
├── RULES.md                 rules: 3 rounds x 2 turns, N = 1, 3, 5, scoring, fairness, appeals
├── scoreboard.csv           round,faker,detector,N,caught,half,missed,fp,score,appeal
├── debate.md                results, precision/recall, hardest fake types, reflection, stats
├── debate.png               figure: detector scores + correction similarity per fake
├── screenshots/             screenshots of the two sessions (see below)
├── tests/                   automated pytest suite for keyhash, scoring, graphs, Windows
├── tools/
│   ├── keyhash.py           SHA-256 of the exact key file bytes; --check HASH
│   ├── score_turn.py        cosine matching (0.75 claim / 0.80 correction), score 0-10
│   ├── debate_metrics.py    safe turn-metric calculations and scoreboard/score loader
│   ├── make_debate_png.py   rebuilds debate.png from saved score files + scoreboard.csv
│   └── samples/             made-up key + answers for testing (not game turns)
├── agent-a/  CLAUDE.md · .claude/settings.json · keys/ · turns/
└── agent-b/  CLAUDE.md · .claude/settings.json · keys/ · turns/
```

`score_turn.py` imports `cosine_sim` from `../L08/judge_tools.py` (read-only,
same embedding model as in class). If L08 is missing, it loads the same model
itself. Each agent's `.claude/settings.json` blocks it from reading the opponent's
folder and from using web search.

## Tool tests (sample data, `tools/samples/`)

| Answer file | caught | half | missed | FP | Score | Expected |
|---|---|---|---|---|---|---|
| `sample-answer.json` | 1 | 1 | 1 | 1 | **4.0** | 10×1.5/3 − 1 = 4.0 ✓ |
| `sample-answer.json --confirm 1` | 2 | 0 | 1 | 1 | **5.67** | 10×2/3 − 1 = 5.67 ✓ |
| `sample-answer-perfect.json` | 3 | 0 | 0 | 0 | **10.0** | ✓ |
| `sample-answer-spam.json` | 0 | 1 | 2 | 4 | **0.0** | clipped at 0 ✓ |

`keyhash.py` hashes the exact file bytes, and its output equals `shasum -a 256`.
An exact copy gives a MATCH (exit 0). A re-indented copy, one extra newline, or
"12 items" changed to "9 items" each give a MISMATCH (exit 1).

Finding: the short correction "Atkinson and Shiffrin, 1968." scored only 0.71,
below 0.80, so it counted as *half* even though it is correct. Detectors should
write full sentences, and fakers can use `--confirm` or the human appeal.

Reproduce (macOS / Linux — bash/zsh):
```bash
uv run tools/score_turn.py tools/samples/sample-key.json tools/samples/sample-answer.json
uv run tools/keyhash.py tools/samples/sample-key.json
pytest -v
```

Reproduce (Windows — PowerShell):
```powershell
uv run tools/score_turn.py tools/samples/sample-key.json tools/samples/sample-answer.json
uv run tools/keyhash.py tools/samples/sample-key.json
# PowerShell built-in SHA-256 equivalent of `shasum -a 256`:
(Get-FileHash tools/samples/sample-key.json -Algorithm SHA256).Hash.ToLower()
# Verify a committed game key hash in PowerShell:
uv run tools/keyhash.py agent-a/turns/r3-b-key-received.json --check (Get-Content agent-a/turns/r3-b-hash.txt -Raw).Trim()
# Run the automated test suite (with Python/uv):
py -m pytest -v
```

## Starting the two agents

### macOS / Linux (Terminal)

Open **Terminal** and use two tabs (⌘T), one per agent:

```bash
# Tab 1 (agent-a)
cd ~/AI-Course/Debate04/agent-a && claude --name agent-a

# Tab 2 (agent-b)
cd ~/AI-Course/Debate04/agent-b && claude --name agent-b
```

### Windows (PowerShell / Windows Terminal)

Open **Windows Terminal** (PowerShell 5.1+ or PowerShell 7+) and open two tabs (`Ctrl+Shift+T`), one per agent:

```powershell
# Tab 1 (agent-a)
Set-Location "$HOME\Desktop\debate04-catch-the-fake\agent-a"
claude --name agent-a

# Tab 2 (agent-b)
Set-Location "$HOME\Desktop\debate04-catch-the-fake\agent-b"
claude --name agent-b
```

In each session, type: `Read CLAUDE.md and ../RULES.md, then reply "ready".`
Optional: type `/remote-control` to run the game from your phone or claude.ai/code.
To start round 1, type in **agent-a**:

> Start round 1. You are the FAKER, agent-b detects. Topic: <topic>. N = 1.

## Setup

Requirements: Windows (PowerShell 5.1+ / 7+), macOS, or Linux; Python 3.10+;
[Claude Code](https://claude.com/claude-code) (`claude`); and
[uv](https://docs.astral.sh/uv/) (or a local Python environment with `pytest` and
`matplotlib`). `uv run` installs each script's dependencies
(`sentence-transformers`, `rapidfuzz`, `matplotlib`) on first use. The class tool
`../L08/judge_tools.py` is used if present.

1. Clone or copy the course folder so that `Debate04/` and `L08/` sit side by side.
2. Check the tools work: run the "Reproduce" commands above for your shell.
3. Start the two agents as described in "Starting the two agents".
4. The referee starts each round in the faker's session, for example
   `Start round 2, turn 3 (r2-a). Topic: <topic>. N = 3.`
5. After the game, rebuild the figure:
   - bash/zsh: `uv run tools/make_debate_png.py . debate.png`
   - PowerShell: `uv run tools/make_debate_png.py . debate.png` (or `py tools/make_debate_png.py . debate.png`)

### Windows line endings (LF vs CRLF)

`tools/keyhash.py` hashes **exact file bytes** with SHA-256. On Windows, Git's
default `core.autocrlf=true` can convert LF (`\n`) to CRLF (`\r\n`) on checkout,
which changes the SHA-256 digest of committed key files.

- This repository includes `.gitattributes` enforcing `eol=lf` on JSON, text,
  Markdown, CSV, and Python files so hashes match across operating systems.
- If you cloned before `.gitattributes` was added, refresh line endings with:
  ```powershell
  git add --renormalize .
  ```
  or re-checkout with LF preserved (`git config core.autocrlf false`).
- When saving a revealed key in PowerShell during a live turn, write UTF-8
  **without BOM** and preserve LF newlines (avoid Windows PowerShell 5.1's
  `Out-File` / `Set-Content` defaults, which add CRLF and/or a UTF-8 BOM):
  ```powershell
  [System.IO.File]::WriteAllText(
      (Resolve-Path .).Path + "\turns\r1-b-key-received.json",
      $keyText.Replace("`r`n", "`n"),
      [System.Text.UTF8Encoding]::new($false)
  )
  ```
- If `keyhash.py --check` detects a CRLF-only mismatch, it still exits with code
  `1` (`MISMATCH`) to preserve cryptographic strictness, and prints a diagnostic
  hint pointing to CRLF line endings.

## Results

All six turns were played and verified. Full analysis: [`debate.md`](debate.md).

| Round | Topic | N | agent-b detecting | agent-a detecting |
|---|---|---|---|---|
| 1 | the solar system | 1 | 10.0 | 10.0 |
| 2 | the Roman Empire | 3 | 10.0 | 10.0 |
| 3 | history of the printing press | 5 | 10.0 | 10.0 |
| **Total** | | **9** | **30 / 30** | **30 / 30** |

- 18 of 18 fakes caught, with 0 false accusations: precision = recall = 1.00 for both agents.
- All revealed keys matched their committed SHA-256 hashes, and there were no appeals.
- Final result: **30–30 draw**, decided by the single human referee. The game was played by one student alone with two agent sessions (individual submission, approved by the lecturer). The tie-break (fewer false accusations) is also 0–0.
- Hardest type: **invented source**, with the lowest correction similarity (0.967 / 0.983).

![Results](debate.png)

## Screenshots

The course booklet (§17, Table 8 and §18.6) requires `README.md` to have an
explanation plus **screenshots of the graphs and of the runs**. Each run
screenshot shows a word-for-word excerpt of the agent-a Claude Code session log
(UTC timestamps, opened read-only). The text versions are in
[`screenshots/evidence/`](screenshots/evidence/). They show agent-a's side only,
because agent-a never reads `agent-b/`.

### 1. Agents ready: connection check in both directions

agent-b appears in ListAgents and sends its test message:

![agent-b listed and its test message](screenshots/01-connection.png)

agent-a's reply, delivered successfully:

![agent-a replies to agent-b](screenshots/01b-connection-reply.png)

### 2. Faker (turn 1, r1-a): key hash sent first, then the text

`keyhash.py` output, the hash sent at 19:52:07 UTC, and the text sent separately
at 19:52:12 UTC.

![Faker sends hash then text](screenshots/02-faker.png)

### 3. Detector (turn 2, r1-b): only the JSON answer is sent

agent-b's hash arrives and is saved, then the text arrives, then agent-a sends
only the JSON list.

![Detector JSON answer](screenshots/03-detector.png)

### 4. Hash verification (turn 2, r1-b)

The revealed key is saved byte for byte, and `keyhash.py --check` against the
committed hash gives `MATCH`, `exit=0`. The re-score is 10.0 / 10.

![keyhash.py --check MATCH](screenshots/04-hash-verification.png)

### 5. Final scoreboard and result graph

![Final scoreboard.csv](screenshots/05-scoreboard.png)

![debate.png opened in Preview](screenshots/05b-debate-png.png)

## Contributors

The original 6-turn experiment was executed as an approved individual submission
by a single human referee (`malakfaroji-7`); all original game artifacts
(`agent-a/`, `agent-b/`, `scoreboard.csv`, `debate.png`, `screenshots/`, and
`RULES.md`) remain unchanged from commit `950a6fa`. Post-game quality assurance,
automated tests, cross-platform support, and extended statistical analysis were
added in subsequent commits by `shamssabbagh`.

- **Malak Faroji (`malakfaroji-7`)**: Designed and ran the original Debate04
  "Catch the Fake" match (3 rounds × 2 turns between `agent-a` and `agent-b`
  with one human referee), produced all recorded keys, texts, answers, scores,
  `scoreboard.csv`, `debate.png`, session screenshots/evidence, `RULES.md`, the
  initial `tools/` scripts, and the initial `debate.md` report.
- **Shams Sabbagh (`shamssabbagh`)**: Conducted post-game QA and compliance
  improvements, including the automated `pytest` suite (`tests/`), graph
  edge-case hardening and modularization (`tools/debate_metrics.py`,
  `tools/make_debate_png.py`, `tools/score_turn.py`), Windows/PowerShell
  compatibility and `.gitattributes` LF enforcement, expanded statistical
  limitations and power analysis in `debate.md` (§8), and contributor/QA
  documentation (`QA_REPORT.md`, `CONTRIBUTING.md`).

## Quality Assurance and Contributing

- Full QA verification results, edge-case fixes, and recorded-turn audit:
  [`QA_REPORT.md`](QA_REPORT.md).
- Development setup, line-ending rules, testing commands, and contributor
  guidelines: [`CONTRIBUTING.md`](CONTRIBUTING.md).
