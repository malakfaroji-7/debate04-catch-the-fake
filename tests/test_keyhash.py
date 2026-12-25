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


class TestFileHash:
    def test_matches_hashlib_for_sample_key(self):
        sample = TOOLS_DIR / "samples" / "sample-key.json"
        expected = hashlib.sha256(sample.read_bytes()).hexdigest()
        assert keyhash.file_hash(str(sample)) == expected

    def test_empty_file_hash(self, tmp_path: pathlib.Path):
        empty = tmp_path / "empty.json"
        empty.write_bytes(b"")
        expected = hashlib.sha256(b"").hexdigest()
        assert keyhash.file_hash(str(empty)) == expected

    def test_large_file_across_chunk_boundaries(self, tmp_path: pathlib.Path):
        # Larger than keyhash's 65536-byte read chunk
        payload = (b"debate04-catch-the-fake-chunk-test\n" * 4000)
        assert len(payload) > 65536
        big = tmp_path / "big.json"
        big.write_bytes(payload)
        assert keyhash.file_hash(str(big)) == hashlib.sha256(payload).hexdigest()


class TestKeyhashCLI:
    def test_print_mode_outputs_sha256_prefix(self, tmp_path: pathlib.Path, capsys):
        key_file = tmp_path / "key.json"
        key_file.write_bytes(b'{"round": 1, "fakes": []}\n')
        expected = hashlib.sha256(key_file.read_bytes()).hexdigest()

        rc = keyhash.main([str(key_file)])
        out = capsys.readouterr().out

        assert rc == 0
        assert out.strip() == f"sha256:{expected}  {key_file}"

    @pytest.mark.parametrize("fmt", ["bare", "prefixed", "upper_ws"])
    def test_check_mode_accepts_matching_hash_formats(
        self, tmp_path: pathlib.Path, capsys, fmt: str
    ):
        key_file = tmp_path / "key.json"
        key_file.write_bytes(b'{"round": 1}\n')
        digest = hashlib.sha256(key_file.read_bytes()).hexdigest()

        if fmt == "bare":
            arg = digest
        elif fmt == "prefixed":
            arg = f"sha256:{digest}"
        else:
            arg = f"  SHA256:{digest.upper()}  \n"

        rc = keyhash.main([str(key_file), "--check", arg])
        out = capsys.readouterr().out

        assert rc == 0
        assert f"MATCH sha256:{digest}" in out

    def test_check_detects_single_value_tampering(self, tmp_path: pathlib.Path, capsys):
        orig = tmp_path / "orig.json"
        tampered = tmp_path / "tampered.json"
        orig.write_bytes(b'{"fake": "Short-term memory holds 12 items."}\n')
        tampered.write_bytes(b'{"fake": "Short-term memory holds 9 items."}\n')

        orig_hash = keyhash.file_hash(str(orig))
        rc = keyhash.main([str(tampered), "--check", f"sha256:{orig_hash}"])
        out = capsys.readouterr().out

        assert rc == 1
        assert "MISMATCH" in out
        assert "disqualified" in out

    def test_check_detects_reindentation_and_trailing_newline(
        self, tmp_path: pathlib.Path
    ):
        data = {"round": 1, "faker": "agent-a", "fakes": []}
        compact = tmp_path / "compact.json"
        indented = tmp_path / "indented.json"
        extra_nl = tmp_path / "extra_nl.json"

        compact_bytes = (json.dumps(data) + "\n").encode("utf-8")
        compact.write_bytes(compact_bytes)
        indented.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
        extra_nl.write_bytes(compact_bytes + b"\n")

        digest = keyhash.file_hash(str(compact))
        assert keyhash.main([str(indented), "--check", digest]) == 1
        assert keyhash.main([str(extra_nl), "--check", digest]) == 1

    def test_check_is_sensitive_to_crlf_vs_lf(self, tmp_path: pathlib.Path):
        lf_file = tmp_path / "lf.json"
        crlf_file = tmp_path / "crlf.json"
        lf_file.write_bytes(b'{\n  "round": 1\n}\n')
        crlf_file.write_bytes(b'{\r\n  "round": 1\r\n}\r\n')

        lf_digest = keyhash.file_hash(str(lf_file))
        assert keyhash.main([str(lf_file), "--check", lf_digest]) == 0
        assert keyhash.main([str(crlf_file), "--check", lf_digest]) == 1

    def test_missing_file_returns_exit_code_2(self, tmp_path: pathlib.Path, capsys):
        missing = tmp_path / "does-not-exist.json"
        rc = keyhash.main([str(missing)])
        err = capsys.readouterr().err

        assert rc == 2
        assert "cannot read" in err


class TestCommittedGameHashes:
    """Verify all 6 recorded game turns match their committed SHA-256 hashes.

    Keys were originally committed with LF line endings on macOS. When checked
    out on Windows with git core.autocrlf=true, LF bytes may be converted to
    CRLF in the working tree; normalizing CRLF -> LF verifies the exact
    committed content across platforms.
    """

    @pytest.mark.parametrize(
        "key_rel,hash_rel",
        [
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
        ],
    )
    def test_committed_key_matches_recorded_hash(
        self, tmp_path: pathlib.Path, key_rel: str, hash_rel: str
    ):
        key_bytes = (REPO_ROOT / key_rel).read_bytes().replace(b"\r\n", b"\n")
        expected_hash = (REPO_ROOT / hash_rel).read_text(encoding="utf-8").strip()

        lf_copy = tmp_path / pathlib.Path(key_rel).name
        lf_copy.write_bytes(key_bytes)

        assert keyhash.main([str(lf_copy), "--check", expected_hash]) == 0
