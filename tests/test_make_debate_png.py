"""Automated tests for tools/make_debate_png.py and tools/debate_metrics.py."""
from __future__ import annotations

import pathlib
import sys

import pytest

TESTS_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
TOOLS_DIR = REPO_ROOT / "tools"
for p in (str(TOOLS_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import make_debate_png  # noqa: E402
from plot_fakes import FakePlt, write_synthetic_game  # noqa: E402


class TestMetricsAndXLim:
    def test_safe_ratio_handles_zero_denominator(self):
        assert make_debate_png.safe_ratio(0, 0) is None
        assert make_debate_png.format_ratio(None) == "n/a"
        assert make_debate_png.format_ratio(0.5) == "0.50"

    def test_compute_turn_metrics_zero_claims_no_division_by_zero(self):
        m = make_debate_png.compute_turn_metrics(
            {"caught": 0, "half": 0, "missed": 3, "fp": 0}
        )
        assert (m["tp"], m["fn"], m["fp"]) == (0, 3, 0)
        assert m["precision"] is None
        assert m["recall"] == 0.0

    def test_compute_corr_xlim_expands_for_low_correction_cosine(self):
        records = [{"correction_cos": 0.52}, {"correction_cos": 0.99}, {"correction_cos": None}]
        lo, hi = make_debate_png.compute_corr_xlim(records)
        assert lo <= 0.50 and hi > 1.0

    def test_compute_corr_xlim_all_missed(self):
        lo, hi = make_debate_png.compute_corr_xlim([{"correction_cos": None}])
        assert lo == 0.0 and hi >= 1.0


class TestLoadGameDataAndEdgeCases:
    def test_loads_real_repository_data(self):
        summaries, fakes = make_debate_png.load_game_data(str(REPO_ROOT))
        assert len(summaries) == 6 and len(fakes) == 18
        assert all(t["score"] == 10.0 for t in summaries)
        assert all(t["precision"] == 1.0 and t["recall"] == 1.0 for t in summaries)

    def test_handles_missed_fakes_and_duplicate_types(self, tmp_path: pathlib.Path):
        rows = [
            {"round": 1, "faker": "agent-a", "detector": "agent-b", "N": 2,
             "caught": 0, "half": 1, "missed": 1, "fp": 0, "score": 2.5, "appeal": "no"},
            {"round": 1, "faker": "agent-b", "detector": "agent-a", "N": 2,
             "caught": 0, "half": 0, "missed": 2, "fp": 0, "score": 0.0, "appeal": "no"},
        ]
        scores = {
            "r1-a-score.json": {
                "round": 1, "faker": "agent-a", "N": 2,
                "caught": 0, "half": 1, "missed": 1, "fp": 0, "score": 2.5,
                "per_fake": [
                    {"id": 1, "type": "number", "status": "half",
                     "claim_index": 0, "claim_cos": 0.91, "correction_cos": 0.62},
                    {"id": 2, "type": "number", "status": "missed"},
                ],
            },
            "r1-b-score-check.json": {
                "round": 1, "faker": "agent-b", "N": 2,
                "caught": 0, "half": 0, "missed": 2, "fp": 0, "score": 0.0,
                "per_fake": [
                    {"id": 1, "type": "name", "status": "missed"},
                    {"id": 2, "type": "name", "status": "missed"},
                ],
            },
        }
        write_synthetic_game(tmp_path, rows, scores)
        summaries, fakes = make_debate_png.load_game_data(str(tmp_path))
        assert len(fakes) == 4 and summaries[1]["precision"] is None

        fake_plt = FakePlt()
        out_png = tmp_path / "nested" / "out.png"
        make_debate_png.render_figure(summaries, fakes, str(out_png), plt_module=fake_plt)

        assert out_png.is_file()
        assert fake_plt.a2.xlim[0] <= 0.60
        assert "0/4 caught (3 missed)" in fake_plt.a2.title
        assert "A: 0.0, B: 2.5 / 10" in fake_plt.a1.title
        missed_ys = [xy[1] for t, xy, _ in fake_plt.a2.annotations if t == "missed"]
        assert len(missed_ys) == 3 and len(set(missed_ys)) == 3

    def test_duplicate_low_cosine_types_annotated_at_distinct_rows(self, tmp_path):
        summaries = [
            {"round": 1, "faker": "agent-a", "detector": "agent-b", "N": 2,
             "score": 10.0, "tp": 2, "fn": 0, "fp": 0, "precision": 1.0, "recall": 1.0},
            {"round": 1, "faker": "agent-b", "detector": "agent-a", "N": 2,
             "score": 10.0, "tp": 2, "fn": 0, "fp": 0, "precision": 1.0, "recall": 1.0},
        ]
        fakes = [
            {"round": 1, "detector": "agent-b", "type": "negation",
             "claim_cos": 1.0, "correction_cos": 0.91, "status": "caught"},
            {"round": 1, "detector": "agent-b", "type": "negation",
             "claim_cos": 1.0, "correction_cos": 0.85, "status": "caught"},
        ]
        fake_plt = FakePlt()
        make_debate_png.render_figure(
            summaries, fakes, str(tmp_path / "dup.png"), plt_module=fake_plt
        )
        assert [xy[1] for _, xy, _ in fake_plt.a2.annotations] == [1, 0]

    def test_scoreboard_mismatch_raises_value_error(self, tmp_path):
        rows = [
            {"round": 1, "faker": "agent-a", "detector": "agent-b", "N": 1,
             "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 9.0, "appeal": "no"},
            {"round": 1, "faker": "agent-b", "detector": "agent-a", "N": 1,
             "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 10.0, "appeal": "no"},
        ]
        scores = {
            "r1-a-score.json": {"round": 1, "faker": "agent-a", "N": 1,
                                "caught": 1, "half": 0, "missed": 0, "fp": 0,
                                "score": 10.0, "per_fake": []},
            "r1-b-score-check.json": {"round": 1, "faker": "agent-b", "N": 1,
                                      "caught": 1, "half": 0, "missed": 0, "fp": 0,
                                      "score": 10.0, "per_fake": []},
        }
        write_synthetic_game(tmp_path, rows, scores)
        with pytest.raises(ValueError, match="score mismatch"):
            make_debate_png.load_game_data(str(tmp_path))

    def test_cli_dry_run_on_repo_and_error_on_missing_dir(self, tmp_path, capsys):
        assert make_debate_png.main([str(REPO_ROOT), str(tmp_path / "o.png"), "--dry-run"]) == 0
        assert "r3 agent-b->agent-a N=5 TP=5 FN=0 FP=0 P=1.00 R=1.00 score=10.0" in capsys.readouterr().out
        assert make_debate_png.main([str(tmp_path / "missing"), str(tmp_path / "o.png")]) == 1
        assert "missing scoreboard.csv" in capsys.readouterr().err
