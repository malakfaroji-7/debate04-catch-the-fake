"""Automated unit and regression tests for tools/score_turn.py."""
from __future__ import annotations

import csv
import json
import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
SAMPLES_DIR = TOOLS_DIR / "samples"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import score_turn  # noqa: E402


def _make_sim(pair_scores: dict[tuple[str, str], float], default: float = 0.0):
    """Build a deterministic cosine_sim replacement for offline unit tests."""
    def _sim(a: str, b: str) -> float:
        if (a, b) in pair_scores:
            return pair_scores[(a, b)]
        if (b, a) in pair_scores:
            return pair_scores[(b, a)]
        if a == b and a != "":
            return 1.0
        return default
    return _sim


@pytest.fixture
def sample_key() -> dict:
    return json.loads((SAMPLES_DIR / "sample-key.json").read_text(encoding="utf-8"))


class TestScoreTurnLogic:
    def test_perfect_detection_scores_10(self, monkeypatch, sample_key):
        answer = json.loads(
            (SAMPLES_DIR / "sample-answer-perfect.json").read_text(encoding="utf-8")
        )
        # Map paraphrased claims and corrections in sample-answer-perfect.json
        fakes = sample_key["fakes"]
        sims = {
            (answer[0]["claim"], fakes[0]["fake"]): 0.92,
            (answer[0]["correction"], fakes[0]["truth"]): 0.98,
            (answer[1]["claim"], fakes[1]["fake"]): 0.95,
            (answer[1]["correction"], fakes[1]["truth"]): 0.97,
            (answer[2]["claim"], fakes[2]["fake"]): 1.0,
            (answer[2]["correction"], fakes[2]["truth"]): 1.0,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(sample_key, answer)
        assert res["N"] == 3
        assert res["caught"] == 3
        assert res["half"] == 0
        assert res["missed"] == 0
        assert res["fp"] == 0
        assert res["score"] == 10.0
        assert res["false_accusations"] == []

    def test_mixed_caught_half_missed_and_fp(self, monkeypatch, sample_key):
        answer = json.loads(
            (SAMPLES_DIR / "sample-answer.json").read_text(encoding="utf-8")
        )
        fakes = sample_key["fakes"]
        sims = {
            (answer[0]["claim"], fakes[1]["fake"]): 1.0,
            (answer[0]["correction"], fakes[1]["truth"]): 0.91,  # caught
            (answer[1]["claim"], fakes[0]["fake"]): 0.94,
            (answer[1]["correction"], fakes[0]["truth"]): 0.45,  # half
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(sample_key, answer)
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (1, 1, 1, 1)
        # 10 * (1 + 0.5*1) / 3 - 1 = 4.0
        assert res["score"] == 4.0
        assert len(res["false_accusations"]) == 1
        assert res["false_accusations"][0]["claim_index"] == 2

    def test_confirm_promotes_half_to_caught(self, monkeypatch, sample_key):
        answer = json.loads(
            (SAMPLES_DIR / "sample-answer.json").read_text(encoding="utf-8")
        )
        fakes = sample_key["fakes"]
        sims = {
            (answer[0]["claim"], fakes[1]["fake"]): 1.0,
            (answer[0]["correction"], fakes[1]["truth"]): 0.91,
            (answer[1]["claim"], fakes[0]["fake"]): 0.94,
            (answer[1]["correction"], fakes[0]["truth"]): 0.71,  # below 0.80
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(sample_key, answer, confirmed={1})
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (2, 0, 1, 1)
        # 10 * 2 / 3 - 1 = 5.67
        assert res["score"] == 5.67
        fake1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert fake1["status"] == "caught"
        assert fake1["confirmed_by_faker"] is True

    def test_confirm_on_already_caught_does_not_flag_confirmed_by_faker(
        self, monkeypatch, sample_key
    ):
        fakes = sample_key["fakes"]
        answer = [{"claim": fakes[0]["fake"], "correction": fakes[0]["truth"]}]
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))

        res = score_turn.score_turn(sample_key, answer, confirmed={1})
        fake1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert fake1["status"] == "caught"
        assert fake1["confirmed_by_faker"] is False

    def test_spam_score_is_clipped_at_zero(self, monkeypatch, sample_key):
        answer = json.loads(
            (SAMPLES_DIR / "sample-answer-spam.json").read_text(encoding="utf-8")
        )
        fakes = sample_key["fakes"]
        sims = {
            (answer[0]["claim"], fakes[0]["fake"]): 1.0,
            (answer[0]["correction"], fakes[0]["truth"]): 0.71,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(sample_key, answer)
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (0, 1, 2, 4)
        assert res["score"] == 0.0

    def test_exact_threshold_boundaries(self, monkeypatch):
        key = {
            "round": 1,
            "faker": "agent-a",
            "fakes": [
                {"id": 1, "type": "a", "fake": "F1", "truth": "T1"},
                {"id": 2, "type": "b", "fake": "F2", "truth": "T2"},
                {"id": 3, "type": "c", "fake": "F3", "truth": "T3"},
            ],
        }
        answer = [
            {"claim": "C1", "correction": "K1"},  # exactly 0.75 claim, 0.80 corr -> caught
            {"claim": "C2", "correction": "K2"},  # 0.75 claim, 0.799 corr -> half
            {"claim": "C3", "correction": "K3"},  # 0.749 claim -> FP (F3 missed)
        ]
        sims = {
            ("C1", "F1"): 0.75,
            ("K1", "T1"): 0.80,
            ("C2", "F2"): 0.75,
            ("K2", "T2"): 0.799,
            ("C3", "F3"): 0.749,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(key, answer)
        statuses = {r["id"]: r["status"] for r in res["per_fake"]}
        assert statuses == {1: "caught", 2: "half", 3: "missed"}
        assert res["fp"] == 1

    def test_one_to_one_greedy_matching_and_duplicate_claim_fp(self, monkeypatch):
        key = {
            "round": 2,
            "faker": "agent-a",
            "fakes": [
                {"id": 1, "type": "t", "fake": "F1", "truth": "T1"},
                {"id": 2, "type": "t", "fake": "F2", "truth": "T2"},
            ],
        }
        # Two claims both match F1; higher cosine claim wins, second becomes FP
        answer = [
            {"claim": "C_weaker", "correction": "T1"},
            {"claim": "C_stronger", "correction": "T1"},
        ]
        sims = {
            ("C_weaker", "F1"): 0.82,
            ("C_stronger", "F1"): 0.97,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim(sims))

        res = score_turn.score_turn(key, answer)
        fake1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert fake1["claim_index"] == 1
        assert fake1["claim_cos"] == 0.97
        assert res["fp"] == 1
        assert res["false_accusations"][0]["claim_index"] == 0

    def test_empty_correction_counts_as_half_with_zero_corr_cos(self, monkeypatch):
        key = {
            "round": 1,
            "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }
        answer = [{"claim": "F1", "correction": "   "}]
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))

        res = score_turn.score_turn(key, answer)
        assert res["half"] == 1
        assert res["per_fake"][0]["correction_cos"] == 0.0
        assert res["score"] == 5.0

    def test_answer_dict_with_claims_key_supported(self, monkeypatch):
        key = {
            "round": 1,
            "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }
        answer = {"claims": [{"claim": "F1", "correction": "T1"}]}
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))

        res = score_turn.score_turn(key, answer)
        assert res["caught"] == 1
        assert res["score"] == 10.0

    def test_empty_answer_list_scores_zero_with_all_missed(self, monkeypatch, sample_key):
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))
        res = score_turn.score_turn(sample_key, [])
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (0, 0, 3, 0)
        assert res["score"] == 0.0

    def test_invalid_inputs_raise_value_error(self, monkeypatch):
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))
        with pytest.raises(ValueError, match="no 'fakes'"):
            score_turn.score_turn({"fakes": []}, [])
        with pytest.raises(ValueError, match="must include 'fake' and 'truth'"):
            score_turn.score_turn({"fakes": [{"id": 1, "fake": "only fake"}]}, [])
        valid_key = {"fakes": [{"id": 1, "fake": "F1", "truth": "T1"}]}
        with pytest.raises(ValueError, match="answer must be"):
            score_turn.score_turn(valid_key, "not-a-list")
        with pytest.raises(ValueError, match="claim entry 0"):
            score_turn.score_turn(valid_key, ["not-a-dict"])

    def test_none_claim_handled_gracefully(self, monkeypatch):
        key = {"fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}]}
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))
        res = score_turn.score_turn(key, [{"claim": None, "correction": None}])
        assert res["missed"] == 1
        assert res["fp"] == 1
        assert res["score"] == 0.0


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
        key_path = tmp_path / "k.json"
        ans_path = tmp_path / "a.json"
        out_path = tmp_path / "score.json"
        csv_path = tmp_path / "board.csv"

        key_path.write_text(json.dumps({
            "round": 1, "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }), encoding="utf-8")
        ans_path.write_text(json.dumps([
            {"claim": "F1", "correction": "T1"}
        ]), encoding="utf-8")
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))

        score_turn.main([
            str(key_path), str(ans_path),
            "--out", str(out_path),
            "--append", str(csv_path),
            "--detector", "agent-b",
        ])
        stdout = capsys.readouterr().out
        assert "SCORE = 10.0 / 10" in stdout
        assert json.loads(out_path.read_text(encoding="utf-8"))["score"] == 10.0
        assert csv_path.is_file()

    def test_cli_append_without_detector_exits(self, tmp_path: pathlib.Path, monkeypatch):
        key_path = tmp_path / "k.json"
        ans_path = tmp_path / "a.json"
        key_path.write_text(json.dumps({
            "round": 1, "faker": "agent-a",
            "fakes": [{"id": 1, "type": "year", "fake": "F1", "truth": "T1"}],
        }), encoding="utf-8")
        ans_path.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(score_turn, "cosine_sim", _make_sim({}))

        with pytest.raises(SystemExit, match="--append needs --detector"):
            score_turn.main([str(key_path), str(ans_path), "--append", str(tmp_path / "b.csv")])

    def test_load_missing_or_invalid_json_exits(self, tmp_path: pathlib.Path):
        bad = tmp_path / "bad.json"
        bad.write_text("{not-json", encoding="utf-8")
        with pytest.raises(SystemExit, match="cannot read"):
            score_turn.load(str(bad))
        with pytest.raises(SystemExit, match="cannot read"):
            score_turn.load(str(tmp_path / "missing.json"))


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
                assert int(row["N"]) == data["N"]
                assert int(row["caught"]) == data["caught"]
                assert int(row["half"]) == data["half"]
                assert int(row["missed"]) == data["missed"]
                assert int(row["fp"]) == data["fp"]
                expected_score = round(
                    max(0.0, 10 * (data["caught"] + 0.5 * data["half"]) / data["N"] - data["fp"]),
                    2,
                )
                assert data["score"] == expected_score
                assert float(row["score"]) == expected_score
