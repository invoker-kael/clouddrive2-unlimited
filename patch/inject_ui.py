#!/usr/bin/env python3
"""Inject the display-only CloudDrive2 UI patch into the official index.html.

Usage: python3 inject_ui.py /work/index.html
"""
import sys

path = sys.argv[1]
with open(path, "rb") as f:
    data = f.read()
marker = b'<script src="/cd_ui_patch.js"></script>'
if marker in data:
    print("already injected")
    sys.exit(0)
needle = b"</body>"
if data.count(needle) != 1:
    raise SystemExit(f"expected exactly one </body>, found {data.count(needle)}")
data = data.replace(needle, b"    " + marker + b"\n" + needle)
with open(path, "wb") as f:
    f.write(data)
print(f"injected UI patch into {path} ({len(data)} bytes)")
