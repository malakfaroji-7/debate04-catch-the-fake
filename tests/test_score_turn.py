"""Core scoring formula, threshold, and validation tests for tools/score_turn.py."""
from __future__ import annotations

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


def make_sim(pair_scores: dict[tuple[str, str], float], default: float = 0.0):
    def _sim(a: str, b: str) -> float:
        if (a, b) in pair_scores:
            return pair_scores[(a, b)]
        if (b, a) in pair_scores:
            return pair_scores[(b, a)]
        return 1.0 if (a == b and a != "") else default
    return _sim


@pytest.fixture
def sample_key() -> dict:
    return json.loads((SAMPLES_DIR / "sample-key.json").read_text(encoding="utf-8"))


class TestScoreTurnLogic:
    def test_perfect_detection_scores_10(self, monkeypatch, sample_key):
        ans = json.loads((SAMPLES_DIR / "sample-answer-perfect.json").read_text(encoding="utf-8"))
        fakes = sample_key["fakes"]
        sims = {
            (ans[0]["claim"], fakes[0]["fake"]): 0.92,
            (ans[0]["correction"], fakes[0]["truth"]): 0.98,
            (ans[1]["claim"], fakes[1]["fake"]): 0.95,
            (ans[1]["correction"], fakes[1]["truth"]): 0.97,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim(sims))
        res = score_turn.score_turn(sample_key, ans)
        assert (res["N"], res["caught"], res["half"], res["missed"], res["fp"]) == (3, 3, 0, 0, 0)
        assert res["score"] == 10.0 and res["false_accusations"] == []

    def test_mixed_caught_half_missed_and_fp(self, monkeypatch, sample_key):
        ans = json.loads((SAMPLES_DIR / "sample-answer.json").read_text(encoding="utf-8"))
        fakes = sample_key["fakes"]
        sims = {
            (ans[0]["claim"], fakes[1]["fake"]): 1.0,
            (ans[0]["correction"], fakes[1]["truth"]): 0.91,
            (ans[1]["claim"], fakes[0]["fake"]): 0.94,
            (ans[1]["correction"], fakes[0]["truth"]): 0.45,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim(sims))
        res = score_turn.score_turn(sample_key, ans)
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (1, 1, 1, 1)
        assert res["score"] == 4.0 and res["false_accusations"][0]["claim_index"] == 2

    def test_confirm_promotes_half_to_caught(self, monkeypatch, sample_key):
        ans = json.loads((SAMPLES_DIR / "sample-answer.json").read_text(encoding="utf-8"))
        fakes = sample_key["fakes"]
        sims = {
            (ans[0]["claim"], fakes[1]["fake"]): 1.0,
            (ans[0]["correction"], fakes[1]["truth"]): 0.91,
            (ans[1]["claim"], fakes[0]["fake"]): 0.94,
            (ans[1]["correction"], fakes[0]["truth"]): 0.71,
        }
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim(sims))
        res = score_turn.score_turn(sample_key, ans, confirmed={1})
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (2, 0, 1, 1)
        assert res["score"] == 5.67
        f1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert f1["status"] == "caught" and f1["confirmed_by_faker"] is True

    def test_confirm_on_already_caught_does_not_flag_confirmed_by_faker(self, monkeypatch, sample_key):
        f = sample_key["fakes"][0]
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim({}))
        res = score_turn.score_turn(sample_key, [{"claim": f["fake"], "correction": f["truth"]}], {1})
        f1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert f1["status"] == "caught" and f1["confirmed_by_faker"] is False

    def test_spam_score_is_clipped_at_zero(self, monkeypatch, sample_key):
        ans = json.loads((SAMPLES_DIR / "sample-answer-spam.json").read_text(encoding="utf-8"))
        fakes = sample_key["fakes"]
        sims = {(ans[0]["claim"], fakes[0]["fake"]): 1.0, (ans[0]["correction"], fakes[0]["truth"]): 0.71}
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim(sims))
        res = score_turn.score_turn(sample_key, ans)
        assert (res["caught"], res["half"], res["missed"], res["fp"]) == (0, 1, 2, 4)
        assert res["score"] == 0.0

    def test_exact_threshold_boundaries(self, monkeypatch):
        key = {"round": 1, "faker": "agent-a", "fakes": [
            {"id": 1, "type": "a", "fake": "F1", "truth": "T1"},
            {"id": 2, "type": "b", "fake": "F2", "truth": "T2"},
            {"id": 3, "type": "c", "fake": "F3", "truth": "T3"},
        ]}
        ans = [{"claim": "C1", "correction": "K1"},
               {"claim": "C2", "correction": "K2"},
               {"claim": "C3", "correction": "K3"}]
        sims = {("C1", "F1"): 0.75, ("K1", "T1"): 0.80,
                ("C2", "F2"): 0.75, ("K2", "T2"): 0.799, ("C3", "F3"): 0.749}
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim(sims))
        res = score_turn.score_turn(key, ans)
        assert {r["id"]: r["status"] for r in res["per_fake"]} == {1: "caught", 2: "half", 3: "missed"}
        assert res["fp"] == 1

    def test_one_to_one_greedy_matching_and_duplicate_claim_fp(self, monkeypatch):
        key = {"round": 2, "faker": "agent-a", "fakes": [
            {"id": 1, "type": "t", "fake": "F1", "truth": "T1"},
            {"id": 2, "type": "t", "fake": "F2", "truth": "T2"},
        ]}
        ans = [{"claim": "C_weaker", "correction": "T1"}, {"claim": "C_stronger", "correction": "T1"}]
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim({("C_weaker", "F1"): 0.82, ("C_stronger", "F1"): 0.97}))
        res = score_turn.score_turn(key, ans)
        f1 = next(r for r in res["per_fake"] if r["id"] == 1)
        assert f1["claim_index"] == 1 and f1["claim_cos"] == 0.97
        assert res["fp"] == 1 and res["false_accusations"][0]["claim_index"] == 0

    def test_empty_correction_and_dict_claims_and_empty_answer(self, monkeypatch, sample_key):
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim({}))
        one = {"round": 1, "faker": "agent-a", "fakes": [{"id": 1, "type": "y", "fake": "F1", "truth": "T1"}]}
        r_half = score_turn.score_turn(one, [{"claim": "F1", "correction": "   "}])
        assert r_half["half"] == 1 and r_half["per_fake"][0]["correction_cos"] == 0.0 and r_half["score"] == 5.0
        r_dict = score_turn.score_turn(one, {"claims": [{"claim": "F1", "correction": "T1"}]})
        assert r_dict["caught"] == 1 and r_dict["score"] == 10.0
        r_empty = score_turn.score_turn(sample_key, [])
        assert (r_empty["caught"], r_empty["half"], r_empty["missed"], r_empty["fp"]) == (0, 0, 3, 0)

    def test_invalid_inputs_and_none_claim(self, monkeypatch):
        monkeypatch.setattr(score_turn, "cosine_sim", make_sim({}))
        with pytest.raises(ValueError, match="no 'fakes'"):
            score_turn.score_turn({"fakes": []}, [])
        with pytest.raises(ValueError, match="must include 'fake' and 'truth'"):
            score_turn.score_turn({"fakes": [{"id": 1, "fake": "only fake"}]}, [])
        valid = {"fakes": [{"id": 1, "fake": "F1", "truth": "T1"}]}
        with pytest.raises(ValueError, match="answer must be"):
            score_turn.score_turn(valid, "not-a-list")
        with pytest.raises(ValueError, match="claim entry 0"):
            score_turn.score_turn(valid, ["not-a-dict"])
        res = score_turn.score_turn(valid, [{"claim": None, "correction": None}])
        assert (res["missed"], res["fp"], res["score"]) == (1, 1, 0.0)
