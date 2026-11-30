"""Validate every DEX structurally and with Android SDK dexdump."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zipfile
import zlib


def validate(data):
    if len(data) < 112 or not re.fullmatch(rb"dex\n0(35|37|38|39|40)\x00", data[:8]):
        raise ValueError("Unsupported or malformed DEX header")
    size, header, endian = struct.unpack_from("<III", data, 32)
    if (size, header, endian) != (len(data), 112, 0x12345678):
        raise ValueError("Invalid DEX dimensions/endian tag")
    if data[12:32] != hashlib.sha1(data[32:]).digest():
        raise ValueError("Invalid DEX SHA-1")
    if struct.unpack_from("<I", data, 8)[0] != zlib.adler32(data[12:]) & 0xffffffff:
        raise ValueError("Invalid DEX checksum")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mpp", type=Path)
    parser.add_argument("--sdk", type=Path, required=True)
    args = parser.parse_args()
    tools = sorted((args.sdk / "build-tools").glob("*/dexdump*"))
    if not tools:
        parser.error("Android SDK dexdump is required")
    count = 0
    with zipfile.ZipFile(args.mpp) as bundle, tempfile.TemporaryDirectory() as temp:
        for name in bundle.namelist():
            # MPE extension payloads are raw Android DEX too, despite the suffix.
            if not name.endswith((".dex", ".mpe")):
                continue
            data = bundle.read(name)
            validate(data)
            target = Path(temp) / f"{count}.dex"
            target.write_bytes(data)
            result = subprocess.run([str(tools[-1]), "-d", str(target)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if result.returncode or b"ERROR" in result.stderr.upper():
                raise SystemExit(f"Android dexdump rejected {name}")
            count += 1
    if not count:
        parser.error("Bundle contains no DEX files")
    print(f"Validated {count} Android DEX files")


if __name__ == "__main__":
    main()
