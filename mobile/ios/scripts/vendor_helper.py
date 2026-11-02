"""Make the one reviewed quoting repair to a temporary copy of BeeWare's helper."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

UNQUOTED = b'echo "$FRAMEWORK_FOLDER/$FULL_MODULE_NAME" > ${FULL_EXT%.so}.fwork'
QUOTED = b'echo "$FRAMEWORK_FOLDER/$FULL_MODULE_NAME" > "${FULL_EXT%.so}.fwork"'


def corrected_helper(source: bytes, expected_sha256: str) -> bytes:
    if hashlib.sha256(source).hexdigest() != expected_sha256:
        raise ValueError("Vendor build helper no longer matches the pinned runtime; review it before building.")
    if source.count(UNQUOTED) != 1:
        raise ValueError("The reviewed vendor quoting line must occur exactly once; no changes were made.")
    return source.replace(UNQUOTED, QUOTED, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        raise ValueError("Keep the vendor helper intact; use an Xcode temporary destination.")
    lock_path = Path(__file__).resolve().parents[1] / "requirements-runtime.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    repaired = corrected_helper(args.source.read_bytes(), lock["build_helper"]["sha256"])
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_bytes(repaired)


if __name__ == "__main__":
    main()
