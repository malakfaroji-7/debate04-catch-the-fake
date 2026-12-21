# /// script
# dependencies = ["matplotlib"]
# ///
import json, csv, sys, os
root = sys.argv[1]; out = sys.argv[2]
T = os.path.join(root, "agent-a", "turns")
turns = []  # (round, faker, detector, score_file)
for r in (1, 2, 3):
    turns.append((r, "agent-a", "agent-b", f"r{r}-a-score.json"))
    turns.append((r, "agent-b", "agent-a", f"r{r}-b-score-check.json"))
rows = list(csv.DictReader(open(os.path.join(root, "scoreboard.csv"))))
fakes = []
for r, fk, det, f in turns:
    d = json.load(open(os.path.join(T, f)))
    row = [x for x in rows if int(x["round"]) == r and x["faker"] == fk][0]
    assert float(row["score"]) == d["score"], (r, fk)
    tp = d["caught"] + d["half"]; fn = d["missed"]; fp = d["fp"]
    print(f"r{r} {fk}->{det} N={d['N']} TP={tp} FN={fn} FP={fp} P={tp/(tp+fp):.2f} R={tp/(tp+fn):.2f} score={d['score']}")
    for p in d["per_fake"]:
        fakes.append((r, det, p["type"], p["claim_cos"], p["correction_cos"], p["status"]))
for x in fakes: print(x)

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
C = {"agent-a": "#257de0", "agent-b": "#f47230"}
TXT, SEC, GRID = "#191919", "#666666", "#e5e5e5"
plt.rcParams.update({"font.size": 10, "text.color": TXT, "axes.labelcolor": SEC,
                     "xtick.color": SEC, "ytick.color": SEC, "axes.edgecolor": GRID})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1, 1.5]})
# panel 1: detector score per round
w = 0.36
for i, det in enumerate(("agent-a", "agent-b")):
    xs, ys = [], []
    for r, fk, d_, f in turns:
        if d_ == det:
            xs.append(r + (i - 0.5) * (w + 0.02)); ys.append(json.load(open(os.path.join(T, f)))["score"])
    a1.bar(xs, ys, width=w, color=C[det], label=f"{det} (detector)", zorder=2)
    for x, y in zip(xs, ys):
        a1.text(x, y + 0.2, f"{y:.0f}", ha="center", va="bottom", fontsize=9, color=TXT)
a1.set_xticks([1, 2, 3], ["Round 1\nN = 1", "Round 2\nN = 3", "Round 3\nN = 5"])
a1.set_ylim(0, 11.5); a1.set_ylabel("Turn score (0-10)")
a1.yaxis.grid(True, color=GRID, zorder=0); a1.set_axisbelow(True)
for s in ("top", "right"): a1.spines[s].set_visible(False)
a1.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.14))
a1.set_title("Detector score per turn: 30 / 30 each, 0 false accusations",
             loc="left", fontsize=11, color=TXT)
# panel 2: correction cosine for each of the 18 fakes
labels = []
for j, (r, det, typ, cc, kc, st) in enumerate(fakes):
    y = len(fakes) - 1 - j
    a2.scatter([kc], [y], s=60, color=C[det], edgecolor="white", linewidth=2, zorder=3)
    labels.append(f"R{r} · {typ}")
a2.set_yticks(range(len(fakes)), labels[::-1], fontsize=8.5)
a2.axvline(0.80, color=SEC, linestyle="--", linewidth=1, zorder=1)
a2.text(0.802, len(fakes) - 0.4, "0.80 threshold\n(caught)", fontsize=8, color=SEC, va="top")
a2.set_xlim(0.78, 1.01); a2.set_xlabel("Cosine(correction, truth)")
a2.xaxis.grid(True, color=GRID, zorder=0); a2.set_axisbelow(True)
for s in ("top", "right"): a2.spines[s].set_visible(False)
for r, det, typ, cc, kc, st in fakes:
    pass
low = [(kc, r, det, typ) for r, det, typ, cc, kc, st in fakes if kc < 1.0]
for kc, r, det, typ in low:
    y = len(fakes) - 1 - [i for i, f in enumerate(fakes) if f[0] == r and f[1] == det and f[2] == typ][0]
    a2.annotate(f"{kc:.3f}", (kc, y), xytext=(-8, 0), textcoords="offset points",
                ha="right", va="center", fontsize=8, color=TXT)
a2.set_title("All 18 fakes caught; correction similarity per fake (colour = detector)",
             loc="left", fontsize=11, color=TXT)
fig.suptitle("Catch the Fake: final results (agent-a vs agent-b)", x=0.01, ha="left",
             fontsize=13, fontweight="bold", color=TXT)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(out, dpi=150, facecolor="white")
print("saved", out)
