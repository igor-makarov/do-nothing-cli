"""Build the two WebAssembly forms and the nine Apple application libraries."""

import argparse
import json
from pathlib import Path
import subprocess
import tarfile

from smoke import receipt

APPLE = (
    "ios-arm64", "ios-sim-arm64", "maccatalyst-arm64",
    "tvos-arm64", "tvos-sim-arm64", "visionos-arm64", "visionos-sim-arm64",
    "watchos-arm64", "watchos-sim-arm64",
)


def apple(root):
    for target in APPLE:
        directory = root / target
        directory.mkdir(exist_ok=True)
        lib = directory / "libdo-nothing.a"
        header = directory / "do-nothing.h"
        subprocess.run(["blood", "build", "nothing_ports", "--release", "--target", target,
                        "--emit", "staticlib", "--emit-header", header, "-o", lib], check=True)
        subprocess.run(["xcrun", "lipo", lib, "-verify_arch", "arm64"], check=True)
        symbols = subprocess.check_output(["xcrun", "nm", "-gU", lib], text=True)
        if "_dn_certify" not in symbols.split() or "dn_certify(" not in header.read_text():
            raise SystemExit(f"Missing dn_certify export for {target}")


def wasm(root):
    subprocess.run(["blood", "build", "nothing_ports.main", "--release",
                    "--target", "wasm32-wasip1", "-o", root / "do-nothing.wasi.wasm"], check=True)
    subprocess.run(["blood", "build", "nothing_ports", "--release", "--emit", "cdylib",
                    "--target", "wasm32-unknown-unknown", "-o", root / "do-nothing.wasm"], check=True)
    output = subprocess.check_output(["node", "ci/wasm.mjs", root])
    if json.loads(output) != receipt():
        raise SystemExit(f"Invalid WASI receipt: {output!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("family", choices=("apple", "wasm"))
    family = parser.parse_args().family
    root = Path("target/ports") / family
    root.mkdir(parents=True, exist_ok=True)
    {"apple": apple, "wasm": wasm}[family](root)
    path = root.parent / f"do-nothing-{family}.tar.gz"
    with tarfile.open(path, "w:gz") as package:
        package.add(root, arcname=path.name.removesuffix(".tar.gz"))
    print(f"Verified {path}")
