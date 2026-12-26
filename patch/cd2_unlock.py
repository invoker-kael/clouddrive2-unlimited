#!/usr/bin/env python3
"""Apply the CloudDrive2 v1.2.4 (linux-x86_64) unlimited patch.

Usage:
    python3 cd2_unlock.py <input-clouddrive> [output-clouddrive]

The patch is a pure byte-for-byte in-place rewrite; the output keeps the exact
same length as the official binary. Every site is checked against its original
bytes before anything is written, and both the input and output SHA-256 values
are verified.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "..", "patches", "patch_table.json")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="official clouddrive v1.2.4 linux-x86_64 binary")
    ap.add_argument("output", nargs="?", help="output path (default: in-place)")
    ap.add_argument("--table", default=TABLE)
    args = ap.parse_args()

    table = json.load(open(args.table, encoding="utf-8"))
    data = open(args.input, "rb").read()
    print(f"input  : {args.input}  ({len(data)} bytes)")
    print(f"sha256 : {sha256(data)}")

    if len(data) != table["file_size"]:
        print(f"[!] unexpected size: got {len(data)}, want {table['file_size']}")
        return 2
    if sha256(data) != table["base_sha256"]:
        print("[!] input is not the supported official build; refusing to patch")
        print(f"    expected {table['base_sha256']}")
        return 2

    buf = bytearray(data)
    for p in table["patches"]:
        off = int(p["offset"], 16)
        orig = bytes.fromhex(p["original"])
        new = bytes.fromhex(p["patched"])
        cur = bytes(buf[off:off + len(orig)])
        if cur != orig:
            print(f"[!] 0x{off:x}: bytes differ ({cur.hex()} != {orig.hex()})")
            return 3
        if len(new) > len(orig):
            print(f"[!] 0x{off:x}: replacement longer than original")
            return 3
        buf[off:off + len(orig)] = new + orig[len(new):]
        print(f"  patched 0x{off:x}  {orig.hex()} -> {new.hex()}   ; {p.get('note', '')}")

    out = bytes(buf)
    got = sha256(out)
    print(f"output : {got}")
    expected = table["patched_sha256"]
    if not expected.startswith("__") and got != expected:
        print(f"[!] patched hash differs from table ({expected})")
        return 4

    if args.output and os.path.abspath(args.output) != os.path.abspath(args.input):
        shutil.copyfile(args.input, args.output)
        with open(args.output, "r+b") as f:
            f.truncate(0)
            f.write(out)
        print(f"written: {args.output}")
    else:
        # In-place: write a temp file beside the input and atomically replace.
        fd, tmp = tempfile.mkstemp(prefix="cd2_unlock_", dir=os.path.dirname(os.path.abspath(args.input)))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(out)
            os.chmod(tmp, 0o755)
            os.replace(tmp, args.input)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        print(f"patched in place: {args.input}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
