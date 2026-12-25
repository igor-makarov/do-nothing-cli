"""Install known Blood and dist binaries for the build *host* without a shell installer."""

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

BLOOD = "0.0.23"
DIST = "0.34.0"

# These are SHA-256 digests of the upstream release archives.
HOSTS = {
    ("Linux", "x86_64"): (
        "linux-x86_64.tar.gz", "22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a",
        "x86_64-unknown-linux-gnu.tar.xz", "7fee44ff3ff71ed0064b32d4ec62fee6b58bd37c5887b12a86aedddc5af0c7b5",
    ),
    ("Linux", "aarch64"): (
        "linux-arm64.tar.gz", "d91624e00ac7560d213b17b6e0e44bd147710971a15a4fbd6985bf6efb506d7e",
        "aarch64-unknown-linux-gnu.tar.xz", "58efb33edf01342875bfd0c3ce2befa9d73075579ca1b3e5dd75b98c88f92e83",
    ),
    ("Darwin", "arm64"): (
        "macos-arm64.tar.gz", "f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355",
        "aarch64-apple-darwin.tar.xz", "d1eec30e63eed23e5a5bd48fe96eae314799811bffca254ec1d2264638ba1890",
    ),
    ("Windows", "amd64"): (
        "windows-x86_64.zip", "5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc",
        "x86_64-pc-windows-msvc.zip", "7bb53fbc998321f77a3bbb044084a52747c8ed041cf6d6a604802aa57b9c80c6",
    ),
}


def install(name, repo, version, filename, digest):
    root = Path(tempfile.mkdtemp(prefix=name + "-", dir=os.getenv("RUNNER_TEMP")))
    archive = root / filename
    url = f"https://github.com/{repo}/releases/download/v{version}/{filename}"
    subprocess.run([shutil.which("curl") or "curl", "-fsSL", "--retry", "3", "--proto", "=https",
                    "--output", archive, url], check=True)
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise SystemExit(f"Unexpected SHA-256 for {filename}")
    if filename.endswith(".zip"):
        with zipfile.ZipFile(archive) as package:
            package.extractall(root)
    else:
        with tarfile.open(archive) as package:
            package.extractall(root, filter="data")
    binary, = root.rglob(name + (".exe" if os.name == "nt" else ""))
    subprocess.run([binary, "--version"], check=True)
    if "GITHUB_PATH" in os.environ:
        with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as paths:
            print(binary.parent, file=paths)
    else:
        print(binary.parent)


if __name__ == "__main__":
    blood, bhash, dist, dhash = HOSTS[platform.system(), platform.machine().lower()]
    for tool in sys.argv[1:] or ["blood", "dist"]:
        if tool == "blood":
            install(tool, "anomalyco/blood", BLOOD, f"blood-{BLOOD}-{blood}", bhash)
        elif tool == "dist":
            install(tool, "axodotdev/cargo-dist", DIST, f"cargo-dist-{dist}", dhash)
        else:
            raise SystemExit(f"Unknown tool {tool}")
