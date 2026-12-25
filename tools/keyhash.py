# /// script
# requires-python = ">=3.10"
# ///
"""SHA-256 of the exact bytes of a key file (the commit lock of "Catch the fake").

Usage:
    uv run tools/keyhash.py KEY.json                 # print the hash
    uv run tools/keyhash.py KEY.json --check HASH    # exit 0 = MATCH, 1 = MISMATCH

The file is hashed byte for byte, with no parsing or normalization: changing one
character, space or newline changes the hash. The result equals
`shasum -a 256 KEY.json` (macOS/Linux) or
`(Get-FileHash KEY.json -Algorithm SHA256).Hash.ToLower()` (Windows PowerShell).
The detector must therefore save the received key exactly as sent (same
characters, whitespace and final newline).
"""
import argparse
import hashlib
import sys


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 output on Windows terminals using legacy code pages."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def file_hash(path: str) -> str:
    """Hex SHA-256 digest of the file's raw bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def lf_normalized_hash(path: str) -> tuple[bool, str]:
    """Return (had_crlf, sha256_hex_with_crlf_converted_to_lf)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    had_crlf = b"\r\n" in raw
    normalized = raw.replace(b"\r\n", b"\n")
    return had_crlf, hashlib.sha256(normalized).hexdigest()


def main(argv=None) -> int:
    _configure_utf8_stdio()
    p = argparse.ArgumentParser(description="SHA-256 of a key file's exact bytes.")
    p.add_argument("file")
    p.add_argument("--check", metavar="HASH", help="expected hash to verify")
    args = p.parse_args(argv)
    try:
        digest = file_hash(args.file)
    except OSError as e:
        print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
        return 2
    if args.check is None:
        print(f"sha256:{digest}  {args.file}")
        return 0
    expected = args.check.strip().lower().removeprefix("sha256:")
    if digest == expected:
        print(f"MATCH sha256:{digest}")
        return 0
    print(f"MISMATCH expected sha256:{expected}\n         got      sha256:{digest}")
    had_crlf, lf_digest = lf_normalized_hash(args.file)
    if had_crlf and lf_digest == expected:
        print(
            "Note: CRLF line endings detected; LF-normalized bytes match the "
            "expected hash. On Windows, ensure Git checks out LF (see "
            ".gitattributes) and save received keys with LF and no UTF-8 BOM."
        )
    print("The key file differs from the committed one -> the turn is disqualified "
          "(a human referee decides).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
