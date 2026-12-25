# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Score one turn of "Catch the fake" deterministically.

Usage:
    uv run tools/score_turn.py KEY.json ANSWER.json [--confirm ID ...]
        [--out SCORE.json] [--append scoreboard.csv --detector agent-b]

KEY.json    {"round", "faker", "topic", "fakes": [{"id","type","fake","truth"}]}
ANSWER.json [{"claim": ..., "correction": ...}, ...]

Matching (one-to-one, greedy by highest cosine):
    detected  = cosine(claim, fake) >= 0.75
    caught    = detected and cosine(correction, truth) >= 0.80
                (or the faker confirms the correction in writing: --confirm ID)
    half      = detected, correction wrong or missing
    missed    = fake with no matching claim
    fp        = claim that matches no fake (false accusation)
score = max(0, 10 * (caught + 0.5 * half) / N - fp)
Cosine comes from ../L08/judge_tools.py (read-only import), same model as class.
"""
import argparse
import csv
import json
import os
import sys

CLAIM_T, CORR_T = 0.75, 0.80
HERE = os.path.dirname(os.path.abspath(__file__))
L08 = os.path.normpath(os.path.join(HERE, "..", "..", "L08"))

if os.path.isfile(os.path.join(L08, "judge_tools.py")):
    sys.dont_write_bytecode = True  # never write __pycache__ into L08
    sys.path.insert(0, L08)
    from judge_tools import cosine_sim  # noqa: E402  (L08 is never modified)
else:  # fallback: same model, used only if L08 is not next to this folder
    _m = None

    def cosine_sim(a: str, b: str) -> float:
        global _m
        from sentence_transformers import SentenceTransformer, util
        _m = _m or SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        e = _m.encode([a, b], convert_to_tensor=True, normalize_embeddings=True)
        return float(util.cos_sim(e[0], e[1]).item())


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"error: cannot read {path}: {e}")


def score_turn(key: dict, answer: list, confirmed=()) -> dict:
    if not isinstance(key, dict):
        raise ValueError("key must be a JSON object")
    fakes = key.get("fakes")
    if not isinstance(fakes, list) or not fakes:
        raise ValueError("key has no 'fakes'")
    for idx, f in enumerate(fakes):
        if not isinstance(f, dict) or "fake" not in f or "truth" not in f:
            raise ValueError(f"fake entry {idx} must include 'fake' and 'truth'")

    if isinstance(answer, dict):
        claims = answer.get("claims", [])
    elif isinstance(answer, list):
        claims = answer
    else:
        raise ValueError("answer must be a JSON list or an object with 'claims'")
    if not isinstance(claims, list):
        raise ValueError("'claims' in answer must be a list")
    for idx, c in enumerate(claims):
        if not isinstance(c, dict):
            raise ValueError(f"claim entry {idx} must be a JSON object")

    n = len(fakes)
    pairs = sorted(((cosine_sim((c.get("claim") or "").strip(), f["fake"]), ci, fi)
                    for ci, c in enumerate(claims) for fi, f in enumerate(fakes)),
                   reverse=True)
    match, used = {}, set()  # fake index -> (claim index, cosine)
    for sim, ci, fi in pairs:
        if sim >= CLAIM_T and fi not in match and ci not in used:
            match[fi] = (ci, sim)
            used.add(ci)
    per_fake, caught, half = [], 0, 0
    for fi, f in enumerate(fakes):
        row = {"id": f.get("id", fi + 1), "type": f.get("type", "?")}
        if fi not in match:
            row.update(status="missed")
        else:
            ci, sim = match[fi]
            corr = (claims[ci].get("correction") or "").strip()
            csim = cosine_sim(corr, f["truth"]) if corr else 0.0
            ok = csim >= CORR_T or row["id"] in confirmed
            row.update(status="caught" if ok else "half", claim_index=ci,
                       claim_cos=round(sim, 3), correction_cos=round(csim, 3),
                       confirmed_by_faker=row["id"] in confirmed and csim < CORR_T)
            caught, half = caught + ok, half + (not ok)
        per_fake.append(row)
    fp_list = [{"claim_index": ci, "claim": c.get("claim", "")}
               for ci, c in enumerate(claims) if ci not in used]
    fp = len(fp_list)
    score = max(0.0, 10 * (caught + 0.5 * half) / n - fp)
    return {"round": key.get("round"), "faker": key.get("faker"), "N": n,
            "caught": caught, "half": half, "missed": n - caught - half,
            "fp": fp, "score": round(score, 2), "per_fake": per_fake,
            "false_accusations": fp_list,
            "thresholds": {"claim": CLAIM_T, "correction": CORR_T}}


def append_row(path, res, detector, appeal):
    new = not os.path.isfile(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["round", "faker", "detector", "N", "caught", "half",
                        "missed", "fp", "score", "appeal"])
        w.writerow([res["round"], res["faker"], detector, res["N"], res["caught"],
                    res["half"], res["missed"], res["fp"], res["score"], appeal])


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 output on Windows terminals using legacy code pages."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv=None):
    _configure_utf8_stdio()
    p = argparse.ArgumentParser(description="Score one turn (0-10).")
    p.add_argument("key")
    p.add_argument("answer")
    p.add_argument("--confirm", type=int, nargs="*", default=[],
                   help="fake ids whose correction the faker accepts in writing")
    p.add_argument("--out", help="write the full result JSON here")
    p.add_argument("--append", metavar="CSV", help="append a row to scoreboard")
    p.add_argument("--detector", help="detector name for the scoreboard row")
    p.add_argument("--appeal", default="no", help="appeal column value")
    a = p.parse_args(argv)
    try:
        res = score_turn(load(a.key), load(a.answer), set(a.confirm))
    except ValueError as e:
        sys.exit(f"error: {e}")
    for r in res["per_fake"]:
        extra = (f"  claim_cos={r['claim_cos']} corr_cos={r['correction_cos']}"
                 if r["status"] != "missed" else "")
        print(f"fake {r['id']} [{r['type']}]: {r['status'].upper()}{extra}")
    for f in res["false_accusations"]:
        print(f"FALSE ACCUSATION (-1): {f['claim']}")
    print(f"caught={res['caught']} half={res['half']} missed={res['missed']} "
          f"fp={res['fp']}  SCORE = {res['score']} / 10")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
    if a.append:
        if not a.detector:
            sys.exit("error: --append needs --detector")
        append_row(a.append, res, a.detector, a.appeal)
        print(f"row appended to {a.append}")


if __name__ == "__main__":
    main()
