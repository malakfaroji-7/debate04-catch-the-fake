"""Automated tests for tools/make_debate_png.py and graph edge cases."""
from __future__ import annotations

import csv
import json
import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import make_debate_png  # noqa: E402


class _FakeSpine:
    def __init__(self):
        self.visible = True

    def set_visible(self, flag: bool):
        self.visible = flag


class _FakeAxisGrid:
    def grid(self, *args, **kwargs):
        pass


class _FakeAxes:
    """Minimal matplotlib Axes stand-in for deterministic render tests."""

    def __init__(self):
        self.bars = []
        self.scatters = []
        self.annotations = []
        self.texts = []
        self.xticks = None
        self.yticks = None
        self.xlim = None
        self.ylim = None
        self.title = ""
        self.spines = {s: _FakeSpine() for s in ("top", "right", "left", "bottom")}
        self.xaxis = _FakeAxisGrid()
        self.yaxis = _FakeAxisGrid()

    def bar(self, xs, ys, **kwargs):
        self.bars.append((list(xs), list(ys), kwargs))

    def scatter(self, xs, ys, **kwargs):
        self.scatters.append((list(xs), list(ys), kwargs))

    def annotate(self, text, xy, **kwargs):
        self.annotations.append((text, xy, kwargs))

    def text(self, x, y, s, **kwargs):
        self.texts.append((x, y, s, kwargs))

    def axvline(self, x, **kwargs):
        pass

    def set_xticks(self, ticks, labels=None, **kwargs):
        self.xticks = (list(ticks), list(labels) if labels is not None else None)

    def set_yticks(self, ticks, labels=None, **kwargs):
        self.yticks = (list(ticks), list(labels) if labels is not None else None)

    def set_xlim(self, lo, hi):
        self.xlim = (lo, hi)

    def set_ylim(self, lo, hi):
        self.ylim = (lo, hi)

    def set_xlabel(self, label):
        pass

    def set_ylabel(self, label):
        pass

    def set_axisbelow(self, flag):
        pass

    def legend(self, **kwargs):
        pass

    def set_title(self, title, **kwargs):
        self.title = title


class _FakeFigure:
    def __init__(self):
        self.saved_paths = []
        self.suptitle_text = ""

    def suptitle(self, text, **kwargs):
        self.suptitle_text = text

    def tight_layout(self, **kwargs):
        pass

    def savefig(self, path, **kwargs):
        self.saved_paths.append(path)
        pathlib.Path(path).write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNG")


class _FakePlt:
    def __init__(self):
        self.rcParams = {}
        self.fig = _FakeFigure()
        self.a1 = _FakeAxes()
        self.a2 = _FakeAxes()
        self.closed = []

    def subplots(self, *args, **kwargs):
        return self.fig, (self.a1, self.a2)

    def close(self, fig):
        self.closed.append(fig)


def _write_synthetic_game(root: pathlib.Path, rows: list[dict], score_files: dict[str, dict]):
    turns_dir = root / "agent-a" / "turns"
    turns_dir.mkdir(parents=True, exist_ok=True)
    with (root / "scoreboard.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=[
                "round", "faker", "detector", "N", "caught",
                "half", "missed", "fp", "score", "appeal",
            ],
        )
        w.writeheader()
        for r in rows:
            w.writerow(r)
    for fname, payload in score_files.items():
        (turns_dir / fname).write_text(json.dumps(payload), encoding="utf-8")


class TestMetricsAndXLim:
    def test_safe_ratio_handles_zero_denominator(self):
        assert make_debate_png.safe_ratio(0, 0) is None
        assert make_debate_png.format_ratio(None) == "n/a"
        assert make_debate_png.format_ratio(0.5) == "0.50"

    def test_compute_turn_metrics_zero_claims_no_division_by_zero(self):
        metrics = make_debate_png.compute_turn_metrics(
            {"caught": 0, "half": 0, "missed": 3, "fp": 0}
        )
        assert metrics["tp"] == 0
        assert metrics["fn"] == 3
        assert metrics["fp"] == 0
        assert metrics["precision"] is None
        assert metrics["recall"] == 0.0

    def test_compute_corr_xlim_expands_for_low_correction_cosine(self):
        records = [
            {"correction_cos": 0.52},
            {"correction_cos": 0.99},
            {"correction_cos": None},
        ]
        lo, hi = make_debate_png.compute_corr_xlim(records)
        assert lo <= 0.50
        assert hi > 1.0

    def test_compute_corr_xlim_all_missed(self):
        lo, hi = make_debate_png.compute_corr_xlim([{"correction_cos": None}])
        assert lo == 0.0
        assert hi >= 1.0


class TestLoadGameDataAndEdgeCases:
    def test_loads_real_repository_data(self):
        summaries, fakes = make_debate_png.load_game_data(str(REPO_ROOT))
        assert len(summaries) == 6
        assert len(fakes) == 18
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
        _write_synthetic_game(tmp_path, rows, scores)

        summaries, fakes = make_debate_png.load_game_data(str(tmp_path))
        assert len(fakes) == 4
        # Zero-claim turn has precision=None (no ZeroDivisionError)
        assert summaries[1]["precision"] is None

        fake_plt = _FakePlt()
        out_png = tmp_path / "nested" / "out.png"
        make_debate_png.render_figure(summaries, fakes, str(out_png), plt_module=fake_plt)

        assert out_png.is_file()
        assert fake_plt.a2.xlim[0] <= 0.60
        assert "0/4 caught (3 missed)" in fake_plt.a2.title
        assert "A: 0.0, B: 2.5 / 10" in fake_plt.a1.title
        # Missed annotations sit at distinct y coordinates (2, 1, 0)
        missed_ys = [xy[1] for text, xy, _ in fake_plt.a2.annotations if text == "missed"]
        assert len(missed_ys) == 3
        assert len(set(missed_ys)) == 3

    def test_duplicate_low_cosine_types_annotated_at_distinct_rows(self, tmp_path: pathlib.Path):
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
        fake_plt = _FakePlt()
        make_debate_png.render_figure(
            summaries, fakes, str(tmp_path / "dup.png"), plt_module=fake_plt
        )
        ys = [xy[1] for _, xy, _ in fake_plt.a2.annotations]
        assert ys == [1, 0]

    def test_scoreboard_mismatch_raises_value_error(self, tmp_path: pathlib.Path):
        rows = [
            {"round": 1, "faker": "agent-a", "detector": "agent-b", "N": 1,
             "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 9.0, "appeal": "no"},
            {"round": 1, "faker": "agent-b", "detector": "agent-a", "N": 1,
             "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 10.0, "appeal": "no"},
        ]
        scores = {
            "r1-a-score.json": {
                "round": 1, "faker": "agent-a", "N": 1,
                "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 10.0,
                "per_fake": [],
            },
            "r1-b-score-check.json": {
                "round": 1, "faker": "agent-b", "N": 1,
                "caught": 1, "half": 0, "missed": 0, "fp": 0, "score": 10.0,
                "per_fake": [],
            },
        }
        _write_synthetic_game(tmp_path, rows, scores)
        with pytest.raises(ValueError, match="score mismatch"):
            make_debate_png.load_game_data(str(tmp_path))

    def test_cli_dry_run_on_repo_and_error_on_missing_dir(self, tmp_path: pathlib.Path, capsys):
        rc_ok = make_debate_png.main([str(REPO_ROOT), str(tmp_path / "out.png"), "--dry-run"])
        out = capsys.readouterr().out
        assert rc_ok == 0
        assert "r3 agent-b->agent-a N=5 TP=5 FN=0 FP=0 P=1.00 R=1.00 score=10.0" in out

        rc_err = make_debate_png.main([str(tmp_path / "missing"), str(tmp_path / "out.png")])
        err = capsys.readouterr().err
        assert rc_err == 1
        assert "missing scoreboard.csv" in err
