# /// script
# requires-python = ">=3.10"
# ///
"""SHA-256 of the exact bytes of a key file (the commit lock of "Catch the fake").

Usage:
    uv run tools/keyhash.py KEY.json                 # print the hash
    uv run tools/keyhash.py KEY.json --check HASH    # exit 0 = MATCH, 1 = MISMATCH

The file is hashed byte for byte, with no parsing or normalization: changing one
character, space or newline changes the hash. The result equals
`shasum -a 256 KEY.json`. The detector must therefore save the received key
exactly as sent (same characters, whitespace and final newline).
"""
import argparse
import hashlib
import sys


def file_hash(path: str) -> str:
    """Hex SHA-256 digest of the file's raw bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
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
    print("The key file differs from the committed one -> the turn is disqualified "
          "(a human referee decides).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
