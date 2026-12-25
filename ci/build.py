"""Adapter for cargo-dist's generic build interface. Blood does all compilation."""

import os
from pathlib import Path
import struct
import subprocess

target = os.environ["CARGO_DIST_TARGET"]
windows = target.endswith("windows-msvc")
exe = Path("do-nothing.exe" if windows else "do-nothing")
blood_target = "android-arm64" if target == "aarch64-linux-android" else target
env = dict(os.environ, BLOOD_CPU="generic")
# On Intel macOS, Mach-O cannot subtract a symbol defined in a different
# object file. Resolve Blood's diagnostic tables together before codegen.
options = ["--lto", "full"] if target == "x86_64-apple-darwin" else []
subprocess.run(
    ["blood", "build", "nothing.main", "--release", *options, "--target", blood_target, "-o", str(exe)],
    check=True, env=env,
)

# Catch a compiler that silently used the build host before naming the archive.
data = exe.read_bytes()
arm = target.startswith("aarch64")
if windows:
    offset = struct.unpack_from("<I", data, 60)[0]
    magic = data[offset:offset + 4]
    cpu = struct.unpack_from("<H", data, offset + 4)[0]
    valid = magic == b"PE\0\0" and cpu == (0xAA64 if arm else 0x8664)
elif target.endswith("darwin"):
    magic, cpu = struct.unpack_from("<II", data)
    valid = magic == 0xFEEDFACF and cpu == (0x100000C if arm else 0x1000007)
else:
    cpu = struct.unpack_from("<H", data, 18)[0]
    valid = data.startswith(b"\x7fELF\x02\x01") and cpu == (183 if arm else 62)
    if target.endswith("musl"):
        # A musl archive must be a static fallback for the shell installer.
        phoff = struct.unpack_from("<Q", data, 32)[0]
        size, count = struct.unpack_from("<HH", data, 54)
        valid &= all(struct.unpack_from("<I", data, phoff + i * size)[0] != 3
                     for i in range(count))  # no PT_INTERP
    elif target.endswith("android"):
        valid &= b"/system/bin/linker64\0" in data
    else:
        valid &= b"ld-linux-" in data
if not valid:
    raise SystemExit(f"{exe} does not match {target}")
