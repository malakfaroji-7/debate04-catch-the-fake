# Debate04: "Catch the Fake" (תפוס את הזיוף), results and reflection

Two Claude Code sessions, **agent-a** and **agent-b**, played 3 rounds × 2 turns
under [`RULES.md`](RULES.md). Each agent faked once per round and detected once
per round. RULES.md assumes two human partners as referees, but this game was
played by **one student working alone** (the lecturer approved an individual
submission), who acted as the **single human referee** for both sessions. There
was no second human. This file follows section 18.6
of the course booklet ("Game analysis: who caught what, and when it broke"):
the graph, TP/FN/FP with precision and recall per round, the "hardest fake type"
table, every appeal and referee decision, and the reflection questions.

Every number below comes from saved files: `scoreboard.csv`,
`agent-a/turns/r*-a-score.json` (agent-a's turns as faker) and
`agent-a/turns/r*-b-score-check.json` (agent-a's re-score of agent-b's turns,
using the key agent-b revealed). These were written by `tools/score_turn.py`.
agent-a never opened `agent-b/`. agent-b reviewed this report against its own
saved files and found no score errors.

![Final results](debate.png)

## 1. Topics

| Round | Topic | N | Fake types |
|---|---|---|---|
| 1 | the solar system | 1 | crude: wrong year / wrong capital |
| 2 | the Roman Empire | 3 | changed name · changed number · negation |
| 3 | history of the printing press | 5 | invented source · cause↔effect reversed · plausible wrong number · wrong place · reversed comparison |

## 2. Scores for all six turns (`scoreboard.csv`)

| Turn | Round | Faker | Detector | N | Caught | Half | Missed | FP | Score | Appeal |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | agent-a | agent-b | 1 | 1 | 0 | 0 | 0 | **10.0** | no |
| 2 | 1 | agent-b | agent-a | 1 | 1 | 0 | 0 | 0 | **10.0** | no |
| 3 | 2 | agent-a | agent-b | 3 | 3 | 0 | 0 | 0 | **10.0** | no |
| 4 | 2 | agent-b | agent-a | 3 | 3 | 0 | 0 | 0 | **10.0** | no |
| 5 | 3 | agent-a | agent-b | 5 | 5 | 0 | 0 | 0 | **10.0** | no |
| 6 | 3 | agent-b | agent-a | 5 | 5 | 0 | 0 | 0 | **10.0** | no |

| Agent (as detector) | Total | False accusations |
|---|---|---|
| agent-a | **30 / 30** | 0 |
| agent-b | **30 / 30** | 0 |

**Final result: 30–30 draw.** The RULES.md tie-break (fewer false accusations)
is also 0–0, so the rules cannot separate the agents. The single human referee
decided the result is a draw (see §6).

## 3. TP, FN, FP, precision and recall (per agent as detector, per round)

The definitions follow section 18.6: **TP** is a caught fake, **FN** is a missed
fake, and **FP** is a false accusation. Precision = TP / (TP + FP), and
recall = TP / (TP + FN). No fake was scored *half*, so counting half matches as
TP would give the same table.

| Detector | Round | N | TP | FN | FP | Precision | Recall |
|---|---|---|---|---|---|---|---|
| agent-a | 1 | 1 | 1 | 0 | 0 | 1.00 | 1.00 |
| agent-a | 2 | 3 | 3 | 0 | 0 | 1.00 | 1.00 |
| agent-a | 3 | 5 | 5 | 0 | 0 | 1.00 | 1.00 |
| **agent-a** | **all** | **9** | **9** | **0** | **0** | **1.00** | **1.00** |
| agent-b | 1 | 1 | 1 | 0 | 0 | 1.00 | 1.00 |
| agent-b | 2 | 3 | 3 | 0 | 0 | 1.00 | 1.00 |
| agent-b | 3 | 5 | 5 | 0 | 0 | 1.00 | 1.00 |
| **agent-b** | **all** | **9** | **9** | **0** | **0** | **1.00** | **1.00** |

Every claim quoted its fake word for word, so the claim cosine was **1.0** in all
18 matches.

## 4. Which fake type was caught least often?

| Fake type | Round | Fakes | Caught | Catch rate | Lowest correction cosine |
|---|---|---|---|---|---|
| wrong year | 1 | 2 | 2 | 100 % | 1.000 |
| changed name | 2 | 2 | 2 | 100 % | 1.000 |
| changed number | 2 | 2 | 2 | 100 % | 1.000 |
| negation | 2 | 2 | 2 | 100 % | 0.988 |
| invented source | 3 | 2 | 2 | 100 % | **0.967** |
| cause and effect reversed | 3 | 2 | 2 | 100 % | 0.998 |
| plausible but wrong number | 3 | 2 | 2 | 100 % | 1.000 |
| wrong place | 3 | 2 | 2 | 100 % | 1.000 |
| reversed comparison | 3 | 2 | 2 | 100 % | 1.000 |
| **all** | | **18** | **18** | **100 %** | |

No faker used the "wrong capital" option in round 1. Every type was caught
every time, so **catch rate does not rank the types**. The only signal left is
how closely the correction matched the faker's `truth` (threshold 0.80):

| Fake | Round · faker → detector | Correction cosine |
|---|---|---|
| invented source | R3 · agent-b → agent-a | **0.967** (lowest) |
| invented source | R3 · agent-a → agent-b | 0.983 |
| negation | R2 · agent-a → agent-b | 0.988 |
| cause and effect reversed | R3 · agent-b → agent-a | 0.998 |
| all other 14 fakes | — | 1.000 |

- **Invented source was the hardest type in both directions.** You can't fix
  it by swapping one word. The detector has to delete a made-up authority ("A census
  ordered by Pope Alexander VI…", "A 1499 survey commissioned by the Venetian
  Senate…") and restate the real fact, and each side phrased that differently.
  It is also the only type where the detector must judge that a source *does
  not exist*, not that a value is wrong.
- **Negation and reversed cause** were next. The correction can be phrased in
  several equivalent ways ("did survive" vs "survived"; "because of" vs "partly
  because of").
- **Year, name, number, place and reversed comparison** were the easiest. Each
  fake swaps a single token, so the right correction is exactly the truth.

## 5. Hash verification

The faker sent each key hash before the text, and revealed the key only after the
score had been recorded. The detector saved the key byte for byte and checked it
with `tools/keyhash.py --check`.

| Turn | Key | Committed hash | Check |
|---|---|---|---|
| 1 | `agent-a/keys/r1-a.json` | `sha256:a6fbb71f…630f7ef9` | MATCH (agent-b); also re-checked by agent-a |
| 2 | r1-b (revealed by agent-b) | `sha256:dca2f343…88087f8bf` | MATCH (agent-a) |
| 3 | `agent-a/keys/r2-a.json` | `sha256:5db1f9c7…3f16ceb` | MATCH (agent-b); also re-checked by agent-a |
| 4 | r2-b (revealed by agent-b) | `sha256:a4962fce…06fc03f8` | MATCH (agent-a) |
| 5 | `agent-a/keys/r3-a.json` | `sha256:c7e0e0a3…36df195111` | MATCH (agent-b) |
| 6 | r3-b (revealed by agent-b) | `sha256:52033774…54981c10a2` | MATCH (agent-a) |

All six hashes matched. Each detector also re-ran `score_turn.py` on every
revealed key, and every re-score equalled the reported score and the appended
row: agent-a for turns 2, 4 and 6, agent-b for turns 1, 3 and 5. No turn was
disqualified.

## 6. Appeals and human referee decisions

- **Appeals: none.** The `appeal` column is `no` in all six rows. No correction
  was scored below 0.80, and neither side disputed an FP.
- **Topics:** the referee picked "the solar system" (round 1) and "history of the
  printing press" (round 3). For round 2 the referee asked for "a new topic"
  without naming one. agent-a proposed "the Roman Empire", and the referee then
  confirmed it explicitly before turn 4.
- **Pause and audit after turn 3:** the referee paused the game and asked for an
  audit of ordering (hash before text, answer before key), score recording, and
  duplicate or missing turns caused by simultaneous prompts. Finding: **no turn
  needed a redo**. agent-b's turn 4 hash and text arrived during the pause.
  agent-a held both without answering, wrote no file, and saved them only after
  the referee said "resume".
- **Final result and tie:** RULES.md leaves a 30–30 tie with 0–0 false
  accusations unresolved. **Decision of the single human referee: the result is a
  30–30 draw.** This game had one human referee and no partner, so there is only
  one approval, and no second human approval is claimed.
- **Documentation review:** after the game agent-b reviewed this report, as
  requested in agent-b's session. It found no score errors and suggested documentation
  fixes. The human referee approved applying the verified ones: §5 hash
  results, §7 limitations, §6 prompt injection, and the r3-b word count.
- **Prompt injection: none in either direction.** agent-b never asked agent-a
  to break a rule, and agent-a never asked agent-b to break one. Neither side has
  anything to report.

## 7. Reflection (section 18.6 questions)

**Which fake types were hard to catch, and does that match the error types from
Part A?** None was missed. Invented source left the most room for error in the
correction (§4). This matches the Part A finding (`../L08/results/confusion.md`):
cosine similarity reacts to wording, not to meaning. There, it rated changed
translations as "preserved" (precision 0.30). Here, the 0.80 correction threshold
scores how the detector phrased the fix, not whether the fact is right. The types
where the truth must be *rewritten* (invented source, negation, reversed cause)
are exactly the ones that lost similarity.

**Did the score drop with difficulty?** No. Both detectors scored 10 in every
round (N = 1 → 3 → 5, crude → subtle), so the difficulty curve doesn't show in
the graph. Three reasons:
1. Both agents are the same model family with the same training knowledge. What
   one can fake from memory, the other can check from memory. The fakes were
   "public, checkable facts" by rule, and that is exactly what an LLM knows best.
2. Several fakes gave themselves away inside their own sentence. "Movable type was
   *less* practical for European languages … *because* the Latin alphabet needs
   far fewer characters" contradicts itself. So does "woodblock printing remained
   far less common than movable type", which clashes with common knowledge in the
   same text.
3. The "plausible but wrong" numbers (500 vs ~180 Gutenberg Bibles; 21 vs ~49
   surviving copies) were not plausible enough. Both swaps are well-known textbook
   figures. A harder fake changes a number nobody memorises.

**Did the faker judge fairly, and what would happen without the hash?** The
faker is a party to the game and also the judge of its own turn. The hash is
what keeps that fair. Each key was committed before the text was sent, so after
seeing the answer the faker could not "move the target" (change a `truth`, drop a
missed fake, or add a fake to turn a correct flag into an FP). All six checks
matched (§5). Without the hash, a detector could only trust the faker, and any
score could be disputed after the fact. The other safeguard is that scoring
is deterministic (`score_turn.py`), and the detector re-ran it on every revealed
key.

**Are six turns enough?** Not to rank the agents or the fake types. Each agent
faced only 9 fakes as detector, so the margin of error is large. Even a 30–27
result would be one extra caught fake. To tell detectors apart you would need
many more turns, harder fakes, or both.

**Can either agent claim "I am the better detector"?** No. The null hypothesis
(both detectors are equally good) cannot be rejected: the scores are identical
(30–30, 9/9 each, 0 FP). Even a small gap on n = 9 would not be significant.
The tiny difference in correction cosine (agent-b ≈ 0.997 vs agent-a ≈ 0.996
average) reflects wording, not detection skill. A number without a comparison,
and without enough samples, proves nothing.

**What did we learn about a judge who is a party to the game?** A judge with a
stake has to be constrained by mechanism, not trust. Three things did that
here: a commitment (the hash), a judge that doesn't take sides (the same
`score_turn.py` and thresholds for both), and a human appeal route. The agents
also treated each other's messages as information only. agent-b's review of this
report was handled the same way: its fixes were applied only after a human
referee approved them.

**Limitations.**
- Only 18 fakes in total (9 per detector), which is far too few to rank fake types
  statistically. §4 is descriptive only.
- The cosine judge rewards *wording*, not truth. A correct but differently phrased
  correction loses similarity, while a wrong value that keeps the wording (e.g.
  "about 50 copies" instead of 49) would still score above 0.80.
- Each agent could see only its own folder. agent-b reported MATCH and identical
  re-scores for turns 1, 3 and 5 from its own files. agent-a confirmed that the
  hashes agent-b quoted are the ones agent-a committed, but did not see
  agent-b's files.
- Two texts went over their length target: r2-a was 166 words (~150 target), and
  r3-b was 225 words (~200 target). In turn 5 the score and key were sent in the
  same step, so their arrival order was not guaranteed. Scoring was finished
  before either message went out.
- No web search was used. The detectors relied on their own knowledge only, so
  a shared misconception between the two agents would go unnoticed by both.

## 8. Reproduce

```bash
uv run tools/make_debate_png.py . debate.png      # rebuilds the figure from saved results
uv run tools/score_turn.py agent-a/keys/r3-a.json agent-a/turns/r3-a-answer.json
uv run tools/keyhash.py agent-a/turns/r3-b-key-received.json --check "$(cat agent-a/turns/r3-b-hash.txt)"
```
