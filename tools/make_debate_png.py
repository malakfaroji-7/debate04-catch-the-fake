# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Generate the Catch the Fake summary figure from saved scores and scoreboard.csv.

Usage:
    uv run tools/make_debate_png.py ROOT OUT.png
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Any

COLORS = {"agent-a": "#257de0", "agent-b": "#f47230"}
TXT, SEC, GRID, MISSED_COLOR = "#191919", "#666666", "#e5e5e5", "#d64545"
CORR_THRESHOLD = 0.80


def safe_ratio(numerator: int, denominator: int) -> float | None:
    """Return numerator / denominator, or None when denominator is zero."""
    if denominator <= 0:
        return None
    return numerator / denominator


def format_ratio(value: float | None) -> str:
    return f"{value:.2f}" if value is not None else "n/a"


def compute_turn_metrics(score_data: dict[str, Any]) -> dict[str, Any]:
    """Compute TP, FN, FP, precision, and recall safely for a single turn."""
    tp = int(score_data.get("caught", 0)) + int(score_data.get("half", 0))
    fn = int(score_data.get("missed", 0))
    fp = int(score_data.get("fp", 0))
    return {
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "precision": safe_ratio(tp, tp + fp),
        "recall": safe_ratio(tp, tp + fn),
    }


def load_game_data(root: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load and cross-check all turn score files against scoreboard.csv."""
    scoreboard_path = os.path.join(root, "scoreboard.csv")
    if not os.path.isfile(scoreboard_path):
        raise FileNotFoundError(f"missing scoreboard.csv at {scoreboard_path}")

    with open(scoreboard_path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError("scoreboard.csv contains no turn rows")

    turns_dir = os.path.join(root, "agent-a", "turns")
    rounds = sorted({int(r["round"]) for r in rows})

    turn_specs: list[tuple[int, str, str, str]] = []
    for r in rounds:
        turn_specs.append((r, "agent-a", "agent-b", f"r{r}-a-score.json"))
        turn_specs.append((r, "agent-b", "agent-a", f"r{r}-b-score-check.json"))

    turn_summaries: list[dict[str, Any]] = []
    fake_records: list[dict[str, Any]] = []

    for r, fk, det, fname in turn_specs:
        matching_rows = [
            x for x in rows if int(x["round"]) == r and x["faker"] == fk
        ]
        if not matching_rows:
            raise ValueError(
                f"scoreboard.csv missing row for round={r}, faker={fk}"
            )
        row = matching_rows[0]

        score_path = os.path.join(turns_dir, fname)
        if not os.path.isfile(score_path):
            raise FileNotFoundError(f"missing score file: {score_path}")
        with open(score_path, encoding="utf-8") as fh:
            data = json.load(fh)

        if abs(float(row["score"]) - float(data["score"])) > 1e-6:
            raise ValueError(
                f"score mismatch for round {r} ({fk}): "
                f"scoreboard={row['score']} vs {fname}={data['score']}"
            )

        metrics = compute_turn_metrics(data)
        turn_summaries.append({
            "round": r,
            "faker": fk,
            "detector": det,
            "N": int(data["N"]),
            "score": float(data["score"]),
            **metrics,
        })

        for p in data.get("per_fake", []):
            fake_records.append({
                "round": r,
                "detector": det,
                "type": p.get("type", "unknown"),
                "claim_cos": p.get("claim_cos"),
                "correction_cos": p.get("correction_cos"),
                "status": p.get("status", "missed"),
            })

    return turn_summaries, fake_records


def compute_corr_xlim(fake_records: list[dict[str, Any]]) -> tuple[float, float]:
    """Choose an x-axis range that shows the 0.80 threshold and all valid scores."""
    valid = [
        float(rec["correction_cos"])
        for rec in fake_records
        if rec["correction_cos"] is not None
    ]
    if not valid:
        return (0.0, 1.02)
    low = min(0.78, min(valid) - 0.04)
    return (max(0.0, round(low, 2)), 1.015)


def render_figure(
    turn_summaries: list[dict[str, Any]],
    fake_records: list[dict[str, Any]],
    out_path: str,
    plt_module: Any = None,
) -> None:
    """Render the two-panel results chart to out_path."""
    if plt_module is None:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt_module = plt

    plt_module.rcParams.update({
        "font.size": 10,
        "text.color": TXT,
        "axes.labelcolor": SEC,
        "xtick.color": SEC,
        "ytick.color": SEC,
        "axes.edgecolor": GRID,
    })

    fig, (a1, a2) = plt_module.subplots(
        1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1, 1.5]}
    )

    # Panel 1: detector score per round
    rounds = sorted({t["round"] for t in turn_summaries})
    round_n = {}
    for t in turn_summaries:
        round_n[t["round"]] = t["N"]

    detectors = ("agent-a", "agent-b")
    totals = {d: 0.0 for d in detectors}
    total_fp = 0
    width = 0.36
    for idx, det in enumerate(detectors):
        xs, ys = [], []
        for t in turn_summaries:
            if t["detector"] == det:
                xs.append(t["round"] + (idx - 0.5) * (width + 0.02))
                ys.append(t["score"])
                totals[det] += t["score"]
                total_fp += t["fp"]
        a1.bar(
            xs, ys, width=width, color=COLORS[det],
            label=f"{det} (detector)", zorder=2,
        )
        for x, y in zip(xs, ys):
            lbl = f"{y:.0f}" if float(y).is_integer() else f"{y:.1f}"
            a1.text(x, y + 0.2, lbl, ha="center", va="bottom", fontsize=9, color=TXT)

    a1.set_xticks(rounds, [f"Round {r}\nN = {round_n[r]}" for r in rounds])
    a1.set_ylim(0, 11.5)
    a1.set_ylabel("Turn score (0-10)")
    a1.yaxis.grid(True, color=GRID, zorder=0)
    a1.set_axisbelow(True)
    for spine in ("top", "right"):
        a1.spines[spine].set_visible(False)
    a1.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.14))

    max_total = 10 * len(rounds)
    if abs(totals["agent-a"] - totals["agent-b"]) < 1e-6:
        tot_str = f"{totals['agent-a']:.0f} / {max_total} each"
    else:
        tot_str = f"A: {totals['agent-a']:.1f}, B: {totals['agent-b']:.1f} / {max_total}"
    a1.set_title(
        f"Detector score per turn: {tot_str}, {total_fp} false accusations",
        loc="left", fontsize=11, color=TXT,
    )

    # Panel 2: correction cosine per fake (handles caught, half, and missed)
    x_min, x_max = compute_corr_xlim(fake_records)
    labels: list[str] = []
    total_fakes = len(fake_records)
    caught_count = sum(1 for rec in fake_records if rec["status"] == "caught")
    missed_count = sum(1 for rec in fake_records if rec["status"] == "missed")

    for j, rec in enumerate(fake_records):
        y = total_fakes - 1 - j
        labels.append(f"R{rec['round']} · {rec['type']}")
        kc = rec["correction_cos"]
        color = COLORS.get(rec["detector"], SEC)

        if rec["status"] == "missed" or kc is None:
            marker_x = x_min + (x_max - x_min) * 0.03
            a2.scatter(
                [marker_x], [y], s=55, marker="x", color=MISSED_COLOR,
                linewidth=2, zorder=3,
            )
            a2.annotate(
                "missed", (marker_x, y), xytext=(6, 0),
                textcoords="offset points", ha="left", va="center",
                fontsize=8, color=MISSED_COLOR,
            )
        else:
            marker = "o" if rec["status"] == "caught" else "D"
            a2.scatter(
                [kc], [y], s=60, marker=marker, color=color,
                edgecolor="white", linewidth=2, zorder=3,
            )
            if kc < 1.0:
                a2.annotate(
                    f"{kc:.3f}", (kc, y), xytext=(-8, 0),
                    textcoords="offset points", ha="right", va="center",
                    fontsize=8, color=TXT,
                )

    a2.set_yticks(range(total_fakes), labels[::-1], fontsize=8.5)
    a2.axvline(CORR_THRESHOLD, color=SEC, linestyle="--", linewidth=1, zorder=1)
    a2.text(
        CORR_THRESHOLD + 0.002, max(0.0, total_fakes - 0.4),
        "0.80 threshold\n(caught)", fontsize=8, color=SEC, va="top",
    )
    a2.set_xlim(x_min, x_max)
    a2.set_xlabel("Cosine(correction, truth)")
    a2.xaxis.grid(True, color=GRID, zorder=0)
    a2.set_axisbelow(True)
    for spine in ("top", "right"):
        a2.spines[spine].set_visible(False)

    if caught_count == total_fakes and total_fakes > 0:
        p2_lead = f"All {total_fakes} fakes caught"
    else:
        p2_lead = f"{caught_count}/{total_fakes} caught ({missed_count} missed)"
    a2.set_title(
        f"{p2_lead}; correction similarity per fake (colour = detector)",
        loc="left", fontsize=11, color=TXT,
    )

    fig.suptitle(
        "Catch the Fake: final results (agent-a vs agent-b)",
        x=0.01, ha="left", fontsize=13, fontweight="bold", color=TXT,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))

    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor="white")
    plt_module.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the Catch the Fake results figure from saved scores."
    )
    parser.add_argument("root", help="Repository root containing scoreboard.csv")
    parser.add_argument("out", help="Output PNG file path")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate data and print metrics without rendering the PNG",
    )
    args = parser.parse_args(argv)

    try:
        turn_summaries, fake_records = load_game_data(args.root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for t in turn_summaries:
        print(
            f"r{t['round']} {t['faker']}->{t['detector']} N={t['N']} "
            f"TP={t['tp']} FN={t['fn']} FP={t['fp']} "
            f"P={format_ratio(t['precision'])} R={format_ratio(t['recall'])} "
            f"score={t['score']}"
        )
    for rec in fake_records:
        print((
            rec["round"], rec["detector"], rec["type"],
            rec["claim_cos"], rec["correction_cos"], rec["status"],
        ))

    if not args.dry_run:
        render_figure(turn_summaries, fake_records, args.out)
        print("saved", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
