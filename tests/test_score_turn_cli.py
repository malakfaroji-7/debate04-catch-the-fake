"""CLI, CSV I/O, and saved game consistency tests for tools/score_turn.py."""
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

import score_turn  # noqa: E402


def _exact_sim(a: str, b: str) -> float:
    return 1.0 if (a == b and a != "") else 0.0


class TestScoreTurnIOAndCLI:
    def test_append_row_writes_header_once(self, tmp_path: pathlib.Path):
        csv_path = tmp_path / "scoreboard.csv"
        res1 = {"round": 1, "faker": "agent-a", "N": 1, "caught": 1,
                "half": 0, "missed": 0, "fp": 0, "score": 10.0}
        res2 = {"round": 1, "faker": "agent-b", "N": 1, "caught": 1,
                "half": 0, "missed": 0, "fp": 0, "score": 10.0}

        score_turn.append_row(str(csv_path), res1, "agent-b", "no")
        score_turn.append_row(str(csv_path), res2, "agent-a", "appeal: upheld")

        with csv_path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == 2
        assert rows[0]["detector"] == "agent-b"
        assert rows[1]["appeal"] == "appeal: upheld"

    def test_cli_out_and_append(self, tmp_path: pathlib.Path, monkeypatch, capsys):
        key_path, ans_path = tmp_path / "k.json", tmp_path / "a.json"
        out_path, csv_path = tmp_path / "score.json", tmp_path / "board.csv"

        key_path.write_text(json.dumps({
            "round": 1, "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }), encoding="utf-8")
        ans_path.write_text(json.dumps([{"claim": "F1", "correction": "T1"}]), encoding="utf-8")
        monkeypatch.setattr(score_turn, "cosine_sim", _exact_sim)

        score_turn.main([
            str(key_path), str(ans_path),
            "--out", str(out_path),
            "--append", str(csv_path),
            "--detector", "agent-b",
        ])
        assert "SCORE = 10.0 / 10" in capsys.readouterr().out
        assert json.loads(out_path.read_text(encoding="utf-8"))["score"] == 10.0
        assert csv_path.is_file()

    def test_cli_append_without_detector_exits(self, tmp_path, monkeypatch):
        key_path, ans_path = tmp_path / "k.json", tmp_path / "a.json"
        key_path.write_text(json.dumps({
            "round": 1, "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }), encoding="utf-8")
        ans_path.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(score_turn, "cosine_sim", _exact_sim)

        with pytest.raises(SystemExit, match="--append needs --detector"):
            score_turn.main([str(key_path), str(ans_path), "--append", str(tmp_path / "b.csv")])

    def test_load_missing_or_invalid_json_exits(self, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text("{not-json", encoding="utf-8")
        with pytest.raises(SystemExit, match="cannot read"):
            score_turn.load(str(bad))
        with pytest.raises(SystemExit, match="cannot read"):
            score_turn.load(str(tmp_path / "missing.json"))

    def test_empty_correction_counts_as_half(self, monkeypatch):
        key = {"round": 1, "faker": "agent-a",
               "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}]}
        monkeypatch.setattr(score_turn, "cosine_sim", _exact_sim)
        res = score_turn.score_turn(key, [{"claim": "F1", "correction": "   "}])
        assert res["half"] == 1 and res["per_fake"][0]["correction_cos"] == 0.0
        assert res["score"] == 5.0

    def test_answer_dict_with_claims_key_supported(self, monkeypatch):
        key = {"round": 1, "faker": "agent-a",
               "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}]}
        monkeypatch.setattr(score_turn, "cosine_sim", _exact_sim)
        res = score_turn.score_turn(key, {"claims": [{"claim": "F1", "correction": "T1"}]})
        assert res["caught"] == 1 and res["score"] == 10.0

    def test_none_claim_handled_gracefully(self, monkeypatch):
        key = {"fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}]}
        monkeypatch.setattr(score_turn, "cosine_sim", _exact_sim)
        res = score_turn.score_turn(key, [{"claim": None, "correction": None}])
        assert (res["missed"], res["fp"], res["score"]) == (1, 1, 0.0)


class TestSavedGameScoreConsistency:
    """Verify saved turn JSON scores match scoreboard.csv and the scoring formula."""

    def test_scoreboard_matches_all_six_saved_turns(self):
        with (REPO_ROOT / "scoreboard.csv").open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == 6

        for r in (1, 2, 3):
            for faker, det, fname in (
                ("agent-a", "agent-b", f"r{r}-a-score.json"),
                ("agent-b", "agent-a", f"r{r}-b-score-check.json"),
            ):
                data = json.loads(
                    (REPO_ROOT / "agent-a" / "turns" / fname).read_text(encoding="utf-8")
                )
                row = [x for x in rows if int(x["round"]) == r and x["faker"] == faker][0]
                assert row["detector"] == det
                for field in ("N", "caught", "half", "missed", "fp"):
                    assert int(row[field]) == data[field]
                expected = round(
                    max(0.0, 10 * (data["caught"] + 0.5 * data["half"]) / data["N"] - data["fp"]),
                    2,
                )
                assert data["score"] == expected and float(row["score"]) == expected
