# Contributing to Debate04: "Catch the Fake"

Thank you for helping improve the tooling, reproducibility, and documentation of
**Debate04: "Catch the Fake"**.

## Contributors

- **Original game execution, protocol, and artifacts:** Malak Faroji (`malakfaroji-7`)
- **Automated testing, graph edge-case hardening, Windows/PowerShell support,
  expanded statistical discussion, and QA documentation:** Shams Sabbagh
  (`shamssabbagh`)

---

## Ground Rules (Preserving Game Integrity)

1. **Do not alter recorded game artifacts:** Files under `agent-a/keys/`,
   `agent-a/turns/`, `agent-b/keys/`, `agent-b/turns/`, `scoreboard.csv`, and
   `screenshots/` are historical evidence of the played 6-turn match. Never edit
   them after the fact.
2. **Preserve Git history:** Add new, focused commits on top of existing
   history. Do not rewrite or squash historical game commits.
3. **Maintain agent isolation during live games:** Follow `RULES.md` and each
   agent's `CLAUDE.md` — neither agent may inspect the opponent's folder or use
   web search.
4. **Keep LF line endings:** `.gitattributes` pins `eol=lf` on text, JSON, CSV,
   Markdown, and Python files so SHA-256 key verification (`tools/keyhash.py`)
   is reproducible across macOS, Linux, and Windows.

---

## Development Setup

### macOS / Linux (bash/zsh)

```bash
# Run the automated test suite
python3 -m pytest -v

# Validate graph data without overwriting debate.png
python3 tools/make_debate_png.py . /tmp/debate.png --dry-run

# Verify a sample key hash
uv run tools/keyhash.py tools/samples/sample-key.json
```

### Windows (PowerShell)

```powershell
# Run the automated test suite
py -m pytest -v

# Validate graph data without overwriting debate.png
py tools/make_debate_png.py . "$env:TEMP\debate.png" --dry-run

# Verify a sample key hash
uv run tools/keyhash.py tools/samples/sample-key.json
```

If you cloned the repository on Windows with `core.autocrlf=true` before
`.gitattributes` took effect, verify that working-tree JSON key files use LF
line endings before running `tools/keyhash.py --check`.

---

## Commit & Pull Request Checklist

Before committing or opening a pull request:

- [ ] Changes are scoped to a single, cohesive topic with a clear commit message.
- [ ] Relevant automated tests have been added or updated under `tests/`.
- [ ] `pytest -v` passes with zero failures.
- [ ] Any modifications to `tools/make_debate_png.py` have been verified with
      both `--dry-run` and real PNG rendering.
- [ ] Documentation (`README.md`, `debate.md`, `QA_REPORT.md`) stays consistent
      with tool behavior and recorded game data.
- [ ] `git status` shows no unintended temporary files, caches, or edits to
      recorded game turns.
