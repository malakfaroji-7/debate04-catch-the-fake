# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Generate the Catch the Fake summary figure from saved scores and scoreboard.csv.

Usage: uv run tools/make_debate_png.py ROOT OUT.png [--dry-run]
"""
from __future__ import annotations

import argparse, json, os, sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from debate_metrics import (  # noqa: E402
    compute_corr_xlim, compute_turn_metrics, format_ratio, load_game_data, safe_ratio,
)

COLORS = {"agent-a": "#257de0", "agent-b": "#f47230"}
TXT, SEC, GRID, MISSED_COLOR = "#191919", "#666666", "#e5e5e5", "#d64545"
CORR_THRESHOLD = 0.80


def _plot_scores(ax: Any, turn_summaries: list[dict[str, Any]]) -> None:
    rounds = sorted({t["round"] for t in turn_summaries})
    round_n = {t["round"]: t["N"] for t in turn_summaries}
    totals, total_fp, width = {"agent-a": 0.0, "agent-b": 0.0}, 0, 0.36
    for idx, det in enumerate(("agent-a", "agent-b")):
        xs, ys = [], []
        for t in turn_summaries:
            if t["detector"] == det:
                xs.append(t["round"] + (idx - 0.5) * (width + 0.02))
                ys.append(t["score"])
                totals[det] += t["score"]
                total_fp += t["fp"]
        ax.bar(xs, ys, width=width, color=COLORS[det], label=f"{det} (detector)", zorder=2)
        for x, y in zip(xs, ys):
            lbl = f"{y:.0f}" if float(y).is_integer() else f"{y:.1f}"
            ax.text(x, y + 0.2, lbl, ha="center", va="bottom", fontsize=9, color=TXT)
    ax.set_xticks(rounds, [f"Round {r}\nN = {round_n[r]}" for r in rounds])
    ax.set_ylim(0, 11.5)
    ax.set_ylabel("Turn score (0-10)")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right"): ax.spines[spine].set_visible(False)
    ax.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.14))
    max_tot = 10 * len(rounds)
    same = abs(totals["agent-a"] - totals["agent-b"]) < 1e-6
    tot_str = (f"{totals['agent-a']:.0f} / {max_tot} each" if same
               else f"A: {totals['agent-a']:.1f}, B: {totals['agent-b']:.1f} / {max_tot}")
    ax.set_title(f"Detector score per turn: {tot_str}, {total_fp} false accusations",
                 loc="left", fontsize=11, color=TXT)


def _plot_fakes(ax: Any, fake_records: list[dict[str, Any]]) -> None:
    x_min, x_max = compute_corr_xlim(fake_records)
    total = len(fake_records)
    caught = sum(1 for r in fake_records if r["status"] == "caught")
    missed = sum(1 for r in fake_records if r["status"] == "missed")
    labels = []
    for j, rec in enumerate(fake_records):
        y = total - 1 - j
        labels.append(f"R{rec['round']} · {rec['type']}")
        kc = rec["correction_cos"]
        if rec["status"] == "missed" or kc is None:
            mx = x_min + (x_max - x_min) * 0.03
            ax.scatter([mx], [y], s=55, marker="x", color=MISSED_COLOR, linewidth=2, zorder=3)
            ax.annotate("missed", (mx, y), xytext=(6, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=8, color=MISSED_COLOR)
        else:
            mk = "o" if rec["status"] == "caught" else "D"
            ax.scatter([kc], [y], s=60, marker=mk, color=COLORS.get(rec["detector"], SEC),
                       edgecolor="white", linewidth=2, zorder=3)
            if kc < 1.0:
                ax.annotate(f"{kc:.3f}", (kc, y), xytext=(-8, 0), textcoords="offset points",
                            ha="right", va="center", fontsize=8, color=TXT)
    ax.set_yticks(range(total), labels[::-1], fontsize=8.5)
    ax.axvline(CORR_THRESHOLD, color=SEC, linestyle="--", linewidth=1, zorder=1)
    ax.text(CORR_THRESHOLD + 0.002, max(0.0, total - 0.4),
            "0.80 threshold\n(caught)", fontsize=8, color=SEC, va="top")
    ax.set_xlim(x_min, x_max)
    ax.set_xlabel("Cosine(correction, truth)")
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right"): ax.spines[spine].set_visible(False)
    lead = (f"All {total} fakes caught" if caught == total and total > 0
            else f"{caught}/{total} caught ({missed} missed)")
    ax.set_title(f"{lead}; correction similarity per fake (colour = detector)",
                 loc="left", fontsize=11, color=TXT)


def render_figure(
    turn_summaries: list[dict[str, Any]], fake_records: list[dict[str, Any]],
    out_path: str, plt_module: Any = None,
) -> None:
    if plt_module is None:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt_module
    plt_module.rcParams.update({
        "font.size": 10, "text.color": TXT, "axes.labelcolor": SEC,
        "xtick.color": SEC, "ytick.color": SEC, "axes.edgecolor": GRID,
    })
    fig, (a1, a2) = plt_module.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1, 1.5]})
    _plot_scores(a1, turn_summaries)
    _plot_fakes(a2, fake_records)
    fig.suptitle("Catch the Fake: final results (agent-a vs agent-b)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", color=TXT)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent: os.makedirs(parent, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor="white")
    plt_module.close(fig)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Build Catch the Fake results figure.")
    p.add_argument("root", help="Repository root containing scoreboard.csv")
    p.add_argument("out", help="Output PNG file path")
    p.add_argument("--dry-run", action="store_true", help="Validate without plotting")
    args = p.parse_args(argv)
    try:
        turn_summaries, fake_records = load_game_data(args.root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for t in turn_summaries:
        print(f"r{t['round']} {t['faker']}->{t['detector']} N={t['N']} TP={t['tp']} "
              f"FN={t['fn']} FP={t['fp']} P={format_ratio(t['precision'])} "
              f"R={format_ratio(t['recall'])} score={t['score']}")
    for rec in fake_records:
        print((rec["round"], rec["detector"], rec["type"],
               rec["claim_cos"], rec["correction_cos"], rec["status"]))
    if not args.dry_run:
        render_figure(turn_summaries, fake_records, args.out)
        print("saved", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
