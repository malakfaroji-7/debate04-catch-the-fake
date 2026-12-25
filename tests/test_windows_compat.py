"""Tests for Windows compatibility: CRLF diagnostics, UTF-8 handling, and .gitattributes."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import keyhash  # noqa: E402
import score_turn  # noqa: E402


class TestGitAttributes:
    def test_gitattributes_enforces_lf_for_text_and_json_artifacts(self):
        gitattrs = REPO_ROOT / ".gitattributes"
        assert gitattrs.is_file(), ".gitattributes should exist for cross-OS hash stability"
        content = gitattrs.read_text(encoding="utf-8")
        assert "*.json text eol=lf" in content
        assert "*.txt text eol=lf" in content
        assert "*.py text eol=lf" in content
        assert "*.png binary" in content


class TestKeyhashCRLFDiagnostic:
    def test_crlf_only_mismatch_still_fails_with_diagnostic_hint(
        self, tmp_path: pathlib.Path, capsys
    ):
        lf_bytes = b'{"round": 1,\n "faker": "agent-a"}\n'
        crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")
        expected_hash = hashlib.sha256(lf_bytes).hexdigest()

        crlf_file = tmp_path / "key-crlf.json"
        crlf_file.write_bytes(crlf_bytes)

        rc = keyhash.main([str(crlf_file), "--check", f"sha256:{expected_hash}"])
        out = capsys.readouterr().out

        assert rc == 1
        assert "MISMATCH" in out
        assert "CRLF line endings detected" in out
        assert "LF-normalized bytes match" in out

    def test_tampered_crlf_file_does_not_emit_false_crlf_only_note(
        self, tmp_path: pathlib.Path, capsys
    ):
        lf_bytes = b'{"round": 1,\n "fake": "12 items"}\n'
        tampered_crlf = b'{"round": 1,\r\n "fake": "9 items"}\r\n'
        expected_hash = hashlib.sha256(lf_bytes).hexdigest()

        tampered_file = tmp_path / "tampered-crlf.json"
        tampered_file.write_bytes(tampered_crlf)

        rc = keyhash.main([str(tampered_file), "--check", expected_hash])
        out = capsys.readouterr().out

        assert rc == 1
        assert "MISMATCH" in out
        assert "CRLF line endings detected" not in out


class TestUnicodeAndWindowsPaths:
    def test_keyhash_handles_unicode_filenames_and_content(
        self, tmp_path: pathlib.Path, capsys
    ):
        key_file = tmp_path / "תפוס-r1.json"
        payload = '{"topic": "תפוס את הזיוף — printing press"}\n'.encode("utf-8")
        key_file.write_bytes(payload)
        expected = hashlib.sha256(payload).hexdigest()

        rc = keyhash.main([str(key_file), "--check", expected])
        out = capsys.readouterr().out
        assert rc == 0
        assert f"MATCH sha256:{expected}" in out

    def test_score_turn_handles_unicode_claims_and_output(
        self, tmp_path: pathlib.Path, monkeypatch, capsys
    ):
        key_path = tmp_path / "k.json"
        ans_path = tmp_path / "a.json"
        out_path = tmp_path / "score.json"
        key_path.write_text(
            json.dumps(
                {
                    "round": 1,
                    "faker": "agent-a",
                    "fakes": [
                        {
                            "id": 1,
                            "type": "cause↔effect",
                            "fake": "תפוס את הזיוף — wrong fact.",
                            "truth": "תפוס את הזיוף — true fact.",
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        ans_path.write_text(
            json.dumps(
                [
                    {
                        "claim": "תפוס את הזיוף — wrong fact.",
                        "correction": "תפוס את הזיוף — true fact.",
                    }
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(score_turn, "cosine_sim", lambda a, b: 1.0 if a == b else 0.0)

        score_turn.main([str(key_path), str(ans_path), "--out", str(out_path)])
        out = capsys.readouterr().out
        assert "CAUGHT" in out
        saved = json.loads(out_path.read_text(encoding="utf-8"))
        assert saved["score"] == 10.0


class TestRepoCompliance:
    def test_all_python_files_within_150_line_limit(self):
        py_files = sorted(
            p for p in REPO_ROOT.rglob("*.py")
            if ".venv" not in p.parts and "__pycache__" not in p.parts
        )
        assert py_files, "expected Python files in repository"
        over_limit = {
            str(p.relative_to(REPO_ROOT)): len(p.read_text(encoding="utf-8").splitlines())
            for p in py_files
            if len(p.read_text(encoding="utf-8").splitlines()) > 150
        }
        assert over_limit == {}, f"Python files exceeding 150 lines: {over_limit}"
