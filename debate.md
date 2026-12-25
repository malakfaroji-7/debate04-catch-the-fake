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

## 8. Academic discussion and statistical limitations

Beyond the descriptive summary in §§2–7, interpreting a 30–30 draw requires
quantifying uncertainty, examining construct validity, and separating
protocol-level guarantees from empirical claims.

### 8.1 Statistical uncertainty, confidence intervals, and power

Observing 100 % recall (`18 / 18`) and 0 % false accusations (`0 / 18`) does not
imply zero true error rate. Under a binomial model with small $n$, exact
two-sided **Clopper–Pearson 95 % confidence intervals** (and **Wilson score**
intervals) remain wide:

| Slice | Observed | Clopper–Pearson 95 % CI | Wilson 95 % CI | Interpretation |
|---|---:|---|---|---|
| Per fake type (recall) | `2 / 2` (100 %) | `[0.158, 1.000]` | `[0.342, 1.000]` | Virtually no power to rank fake types |
| Per detector (recall) | `9 / 9` (100 %) | `[0.664, 1.000]` | `[0.701, 1.000]` | True recall could be as low as ~66 % |
| Pooled recall | `18 / 18` (100 %) | `[0.815, 1.000]` | `[0.824, 1.000]` | Wide uncertainty even when pooled |
| Per detector FP rate | `0 / 9` (0 %) | `[0.000, 0.336]` | `[0.000, 0.299]` | Rule of Three upper bound: ≤ 33.3 % |
| Pooled FP rate | `0 / 18` (0 %) | `[0.000, 0.185]` | `[0.000, 0.176]` | Rule of Three upper bound: ≤ 16.7 % |

- **Zero-variance ceiling effect:** Because every turn saturated the maximum
  score (`10.0 / 10.0`), the sample variance of turn scores is strictly zero.
  Standard parametric and non-parametric two-sample tests (e.g., two-proportion
  $z$-test, Fisher's exact test, Mann–Whitney $U$) cannot reject the null
  hypothesis of equal detector capability ($p = 1.0$).
- **Correction cosine dispersion is noise-dominated:** Across the 9 fakes faced
  by each detector, `agent-a` achieved mean correction cosine `0.9961`
  ($\text{SD} = 0.0109$, range `[0.967, 1.000]`) and `agent-b` achieved `0.9968`
  ($\text{SD} = 0.0065$, range `[0.983, 1.000]`; pooled mean `0.9964`,
  $\text{SD} = 0.0087$). The `0.0007` mean gap is less than one-tenth of a
  standard deviation and reflects minor phrasing differences on invented-source
  rewrites rather than superior factual recall.
- **Required sample size (power analysis):** Using a two-sided two-proportion
  power calculation ($\alpha = 0.05$, power $1 - \beta = 0.80$), detecting a
  10-percentage-point difference in recall (95 % vs 85 %) requires roughly
  **141 independent fakes per detector** (~15.7× this game's $n = 9$). Even a
  large 15-percentage-point difference (90 % vs 75 %) requires **100 fakes per
  detector**. Moreover, fakes within the same passage share a topic and context
  (clustered observations), which reduces the *effective* sample size even
  further below $n = 9$.

### 8.2 Model homogeneity and self-play bias

Both sessions ran the same model family (`agent-a` and `agent-b`). In
adversarial evaluation, homogeneous self-play introduces two opposing biases:

1. **Symmetric knowledge calibration:** Any textbook fact easily recalled by the
   faker to synthesize a perturbation is equally accessible to the detector from
   parametric memory. This favors the detector on well-known historical and
   scientific topics ("the solar system", "the Roman Empire", "history of the
   printing press") and drives the observed ceiling effect.
2. **Correlated blind spots (unobserved errors):** Because neither agent had
   access to external verification or web search, a shared pretraining
   misconception would pass unchallenged as a "true" background sentence.
   Evaluating only against the faker's key measures *agreement with the faker's
   label*, not absolute ground truth across all sentences in the passage.

### 8.3 Construct validity of embedding-based scoring

Using `paraphrase-multilingual-MiniLM-L12-v2` cosine similarity (`0.75` claim,
`0.80` correction) makes scoring deterministic and fast, but introduces
well-documented construct-validity limits (a classic **Goodhart / proxy-metric**
mismatch):

- **False negatives on valid paraphrases (paraphrase penalty):** Concise or
  structurally restructured corrections can fall below `0.80` despite being
  factually exact (demonstrated in `tools/samples/sample-answer-spam.json`,
  where `"Atkinson and Shiffrin, 1968."` scored `0.71`). This explains why
  *invented source* produced the lowest correction cosines (`0.967`, `0.983`):
  removing a fabricated authority forces sentence-level rewriting.
- **False positives on subtle factual errors (numerical/polarity insensitivity):**
  Dense sentence embeddings weight topical and lexical overlap heavily. Swapping
  a single digit or comparator while keeping the sentence frame intact (e.g.,
  `"about 50 copies"` vs `"about 49 copies"`, or `"1782"` vs `"1781"`) can
  produce cosine similarity well above `0.80` despite being factually wrong.
- **Implication:** Embedding cosine is well-suited for *claim localization*
  (matching a quoted sentence to a key entry) but is an imperfect standalone
  oracle for *correction veracity*. Combining cosine matching with explicit
  number/entity comparison or natural language inference (NLI) / human audit
  substantially reduces proxy error.

### 8.4 Threats to internal, external, and protocol validity

- **Single-referee design (no inter-rater reliability):** Because one student
  served as the sole referee, inter-rater agreement (e.g., Cohen's $\kappa$) on
  ambiguous appeals or topic difficulty could not be measured.
- **Topic-domain external validity:** All three topics were mainstream
  encyclopedic subjects heavily represented in pretraining corpora. Results do
  not generalize to recent events, niche technical standards, primary-source
  citations, or adversarial multi-sentence inconsistencies.
- **Scope of cryptographic commitment:** SHA-256 hashing (`tools/keyhash.py`)
  guarantees *binding tamper-evidence* after step 2—proving the faker did not
  alter `keys/rR-x.json` after reading the detector's answer. However, a hash
  cannot verify that non-keyed sentences are factually true, that `truth` fields
  are objectively accurate, or that cross-platform line-ending conversions
  (LF vs CRLF on Windows) will not cause false disqualifications unless line
  endings are pinned (see `.gitattributes` and `README.md`).

### 8.5 Recommendations for future replications

1. **Increase statistical power:** Run at least 100–150 fakes per detector across
   diverse topics (with clustered/mixed-effects analysis by passage and topic).
2. **Eliminate self-play homogeneity:** Pair distinct model families or
   capability tiers as faker and detector, and evaluate against an independent,
   externally fact-checked corpus rather than self-authored ground truth alone.
3. **Calibrate difficulty off the ceiling:** Introduce harder perturbation
   classes (plausible non-textbook numbers, subtle temporal shifts, cross-sentence
   contradictions, and realistic near-miss citations) and include zero-fake
   control passages to measure false-positive calibration directly.
4. **Upgrade grading validity:** Retain cosine matching for claim alignment, but
   supplement correction grading with structured entity/numeric verification,
   NLI entailment checks, and blinded dual-referee adjudication on appeals.

## 9. Reproduce

macOS / Linux (bash/zsh):
```bash
uv run tools/make_debate_png.py . debate.png      # rebuilds the figure from saved results
uv run tools/score_turn.py agent-a/keys/r3-a.json agent-a/turns/r3-a-answer.json
uv run tools/keyhash.py agent-a/turns/r3-b-key-received.json --check "$(cat agent-a/turns/r3-b-hash.txt)"
pytest -v
```

Windows (PowerShell):
```powershell
uv run tools/make_debate_png.py . debate.png
uv run tools/score_turn.py agent-a/keys/r3-a.json agent-a/turns/r3-a-answer.json
uv run tools/keyhash.py agent-a/turns/r3-b-key-received.json --check (Get-Content agent-a/turns/r3-b-hash.txt -Raw).Trim()
py -m pytest -v
```
