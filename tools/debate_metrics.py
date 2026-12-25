"""Data loading and safe metric helpers for Catch the Fake result graphs."""
from __future__ import annotations

import csv
import json
import os
from typing import Any


def safe_ratio(numerator: int, denominator: int) -> float | None:
    """Return numerator / denominator, or None when denominator is zero."""
    return None if denominator <= 0 else numerator / denominator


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
    turn_specs = [
        spec for r in rounds for spec in (
            (r, "agent-a", "agent-b", f"r{r}-a-score.json"),
            (r, "agent-b", "agent-a", f"r{r}-b-score-check.json"),
        )
    ]

    turn_summaries: list[dict[str, Any]] = []
    fake_records: list[dict[str, Any]] = []
    for r, fk, det, fname in turn_specs:
        matches = [x for x in rows if int(x["round"]) == r and x["faker"] == fk]
        if not matches:
            raise ValueError(f"scoreboard.csv missing row for round={r}, faker={fk}")
        score_path = os.path.join(turns_dir, fname)
        if not os.path.isfile(score_path):
            raise FileNotFoundError(f"missing score file: {score_path}")
        with open(score_path, encoding="utf-8") as fh:
            data = json.load(fh)
        if abs(float(matches[0]["score"]) - float(data["score"])) > 1e-6:
            raise ValueError(
                f"score mismatch for round {r} ({fk}): "
                f"scoreboard={matches[0]['score']} vs {fname}={data['score']}"
            )
        turn_summaries.append({
            "round": r, "faker": fk, "detector": det,
            "N": int(data["N"]), "score": float(data["score"]),
            **compute_turn_metrics(data),
        })
        for p in data.get("per_fake", []):
            fake_records.append({
                "round": r, "detector": det, "type": p.get("type", "unknown"),
                "claim_cos": p.get("claim_cos"),
                "correction_cos": p.get("correction_cos"),
                "status": p.get("status", "missed"),
            })
    return turn_summaries, fake_records


def compute_corr_xlim(fake_records: list[dict[str, Any]]) -> tuple[float, float]:
    """Choose an x-axis range showing the 0.80 threshold and all valid scores."""
    valid = [
        float(rec["correction_cos"]) for rec in fake_records
        if rec["correction_cos"] is not None
    ]
    if not valid:
        return (0.0, 1.02)
    return (max(0.0, round(min(0.78, min(valid) - 0.04), 2)), 1.015)
