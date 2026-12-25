"""Automated tests for tools/keyhash.py and repository key hash integrity."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import keyhash  # noqa: E402

RECORDED_KEY_PAIRS = [
    ("agent-a/keys/r1-a.json", "agent-b/turns/r1-a-hash.txt"),
    ("agent-b/turns/r1-a-key-received.json", "agent-b/turns/r1-a-hash.txt"),
    ("agent-b/keys/r1-b.json", "agent-a/turns/r1-b-hash.txt"),
    ("agent-a/turns/r1-b-key-received.json", "agent-a/turns/r1-b-hash.txt"),
    ("agent-a/keys/r2-a.json", "agent-b/turns/r2-a-hash.txt"),
    ("agent-b/turns/r2-a-key-received.json", "agent-b/turns/r2-a-hash.txt"),
    ("agent-b/keys/r2-b.json", "agent-a/turns/r2-b-hash.txt"),
    ("agent-a/turns/r2-b-key-received.json", "agent-a/turns/r2-b-hash.txt"),
    ("agent-a/keys/r3-a.json", "agent-b/turns/r3-a-hash.txt"),
    ("agent-b/turns/r3-a-key-received.json", "agent-b/turns/r3-a-hash.txt"),
    ("agent-b/keys/r3-b.json", "agent-a/turns/r3-b-hash.txt"),
    ("agent-a/turns/r3-b-key-received.json", "agent-a/turns/r3-b-hash.txt"),
]


class TestFileHash:
    def test_matches_hashlib_for_sample_key(self):
        sample = TOOLS_DIR / "samples" / "sample-key.json"
        assert keyhash.file_hash(str(sample)) == hashlib.sha256(sample.read_bytes()).hexdigest()

    def test_empty_file_hash(self, tmp_path: pathlib.Path):
        empty = tmp_path / "empty.json"
        empty.write_bytes(b"")
        assert keyhash.file_hash(str(empty)) == hashlib.sha256(b"").hexdigest()

    def test_large_file_across_chunk_boundaries(self, tmp_path: pathlib.Path):
        payload = b"debate04-catch-the-fake-chunk-test\n" * 4000
        assert len(payload) > 65536
        big = tmp_path / "big.json"
        big.write_bytes(payload)
        assert keyhash.file_hash(str(big)) == hashlib.sha256(payload).hexdigest()


class TestKeyhashCLI:
    def test_print_mode_outputs_sha256_prefix(self, tmp_path: pathlib.Path, capsys):
        key_file = tmp_path / "key.json"
        key_file.write_bytes(b'{"round": 1, "fakes": []}\n')
        expected = hashlib.sha256(key_file.read_bytes()).hexdigest()
        assert keyhash.main([str(key_file)]) == 0
        assert capsys.readouterr().out.strip() == f"sha256:{expected}  {key_file}"

    @pytest.mark.parametrize("fmt", ["bare", "prefixed", "upper_ws"])
    def test_check_mode_accepts_matching_hash_formats(self, tmp_path, capsys, fmt):
        key_file = tmp_path / "key.json"
        key_file.write_bytes(b'{"round": 1}\n')
        digest = hashlib.sha256(key_file.read_bytes()).hexdigest()
        arg = {"bare": digest, "prefixed": f"sha256:{digest}",
               "upper_ws": f"  SHA256:{digest.upper()}  \n"}[fmt]
        assert keyhash.main([str(key_file), "--check", arg]) == 0
        assert f"MATCH sha256:{digest}" in capsys.readouterr().out

    def test_check_detects_single_value_tampering(self, tmp_path, capsys):
        orig, tampered = tmp_path / "orig.json", tmp_path / "tampered.json"
        orig.write_bytes(b'{"fake": "Short-term memory holds 12 items."}\n')
        tampered.write_bytes(b'{"fake": "Short-term memory holds 9 items."}\n')
        orig_hash = keyhash.file_hash(str(orig))
        assert keyhash.main([str(tampered), "--check", f"sha256:{orig_hash}"]) == 1
        out = capsys.readouterr().out
        assert "MISMATCH" in out and "disqualified" in out

    def test_check_detects_reindentation_and_trailing_newline(self, tmp_path):
        data = {"round": 1, "faker": "agent-a", "fakes": []}
        compact, indented, extra = tmp_path / "c.json", tmp_path / "i.json", tmp_path / "e.json"
        raw = (json.dumps(data) + "\n").encode("utf-8")
        compact.write_bytes(raw)
        indented.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
        extra.write_bytes(raw + b"\n")
        digest = keyhash.file_hash(str(compact))
        assert keyhash.main([str(indented), "--check", digest]) == 1
        assert keyhash.main([str(extra), "--check", digest]) == 1

    def test_check_is_sensitive_to_crlf_vs_lf(self, tmp_path):
        lf_file, crlf_file = tmp_path / "lf.json", tmp_path / "crlf.json"
        lf_file.write_bytes(b'{\n  "round": 1\n}\n')
        crlf_file.write_bytes(b'{\r\n  "round": 1\r\n}\r\n')
        lf_digest = keyhash.file_hash(str(lf_file))
        assert keyhash.main([str(lf_file), "--check", lf_digest]) == 0
        assert keyhash.main([str(crlf_file), "--check", lf_digest]) == 1

    def test_missing_file_returns_exit_code_2(self, tmp_path, capsys):
        assert keyhash.main([str(tmp_path / "does-not-exist.json")]) == 2
        assert "cannot read" in capsys.readouterr().err


class TestCommittedGameHashes:
    """Verify all 6 recorded game turns match their committed SHA-256 hashes."""

    @pytest.mark.parametrize("key_rel,hash_rel", RECORDED_KEY_PAIRS)
    def test_committed_key_matches_recorded_hash(self, key_rel: str, hash_rel: str):
        key_path = REPO_ROOT / key_rel
        expected_hash = (REPO_ROOT / hash_rel).read_text(encoding="utf-8").strip()
        assert keyhash.main([str(key_path), "--check", expected_hash]) == 0
