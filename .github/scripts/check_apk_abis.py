#!/usr/bin/env python3
"""Verify that each CI APK contains the complete supported Android ABI set."""

from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile

EXPECTED_ABIS = {"arm64-v8a", "armeabi-v7a", "x86_64", "x86"}
REQUIRED_LIBRARIES = {
    "libmagisk.so",
    "libmagiskboot.so",
    "libmagiskinit.so",
    "libmagiskpolicy.so",
    "libinit-ld.so",
    "libbusybox.so",
    "libbootctl.so",
}


def verify_apk(path: Path) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise AssertionError(f"APK is missing or empty: {path}")

    try:
        with ZipFile(path) as apk:
            entries = set(apk.namelist())
    except BadZipFile as error:
        raise AssertionError(f"Invalid APK archive: {path}: {error}") from error

    packaged_abis = {
        entry.split("/", 2)[1]
        for entry in entries
        if entry.startswith("lib/") and entry.count("/") >= 2
    }
    if packaged_abis != EXPECTED_ABIS:
        raise AssertionError(
            f"{path}: expected ABI set {sorted(EXPECTED_ABIS)}, "
            f"found {sorted(packaged_abis)}"
        )

    for abi in sorted(EXPECTED_ABIS):
        missing = {
            f"lib/{abi}/{library}"
            for library in REQUIRED_LIBRARIES
            if f"lib/{abi}/{library}" not in entries
        }
        if missing:
            raise AssertionError(
                f"{path}: {abi} is missing native libraries: {sorted(missing)}"
            )

    print(f"{path}: verified {', '.join(sorted(EXPECTED_ABIS))}")


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Usage: {Path(sys.argv[0]).name} APK [APK ...]", file=sys.stderr)
        return 2
    try:
        for name in sys.argv[1:]:
            verify_apk(Path(name))
    except AssertionError as error:
        print(f"ABI verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
