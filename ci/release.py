"""Keep all native packaging decisions in dist's plan and verify the release inventory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tomllib

from installers import require_checksums
from setup import BLOOD, DIST
from smoke import VERSION

CONFIG = tomllib.loads(Path("dist-workspace.toml").read_text())["dist"]
DISTRIB = Path("target/distrib")
TAG = f"v{VERSION}"
PORTS = ("do-nothing-apple.tar.gz", "do-nothing-wasm.tar.gz")


def output(key, value):
    line = f"{key}={value}"
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            print(line, file=handle)
    else:
        print(line)


def plan():
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", TAG):
        raise SystemExit("Use a stable MAJOR.MINOR.PATCH version")
    ref = os.getenv("GITHUB_REF", "")
    if ref.startswith("refs/tags/") and ref != f"refs/tags/{TAG}":
        raise SystemExit(f"Version mismatch between {ref} and {TAG}")
    expected = {
        "workspace.blood": f'toolchain: "{BLOOD}"',
        "cli/console.blood": f'const VERSION: str = "{VERSION}"',
        **{f"{pkg}/package.blood": f'version: "{VERSION}"' for pkg in ("cli", "kernel", "ports")},
    }
    for path, text in expected.items():
        if text not in Path(path).read_text():
            raise SystemExit(f"{path} must contain {text}")
    manifest = json.loads(subprocess.check_output(
        ["dist", "plan", "--tag", TAG, "--no-local-paths", "-o", "json"]))
    if manifest["dist_version"] != DIST or CONFIG["cargo-dist-version"] != DIST:
        raise SystemExit("dist version mismatch")
    rows = []
    for job in manifest["ci"]["github"]["artifacts_matrix"]["include"]:
        target, = job["targets"]
        rows.append(dict(runner=job["runner"], target=target))
    if sorted(x["target"] for x in rows) != sorted(CONFIG["targets"]):
        raise SystemExit("The dist build matrix lost a platform")
    output("tag", TAG)
    output("matrix", json.dumps({"include": rows}))


def tests():
    # Host the installers natively even where the compiler only cross-builds.
    run_on = {**CONFIG["github-custom-runners"],
              "x86_64-apple-darwin": "macos-15-intel",
              "aarch64-pc-windows-msvc": "windows-11-arm"}
    rows = [dict(runner=run_on[t], target=t) for t in CONFIG["targets"]]
    output("matrix", json.dumps({"include": rows}))


def build(scope, *args):
    data = subprocess.check_output(["dist", "build", "--tag", TAG, "--no-local-paths",
                                    "--artifacts", scope, "-o", "json", *args])
    manifest = json.loads(data)
    if manifest["announcement_tag"] != TAG or manifest["dist_version"] != DIST:
        raise SystemExit("Unexpected dist output")
    return data, manifest


def local(target):
    if target not in CONFIG["targets"]:
        raise SystemExit(f"Unknown target {target}")
    data, _ = build("local", "--target", target)
    (DISTRIB / f"{target}-dist-manifest.json").write_bytes(data)


def stage():
    # Only the global pass renders the installers with all native checksums.
    data, manifest = build("global")
    archives = {name for name, obj in manifest["artifacts"].items()
                if obj["kind"] == "executable-zip"}
    expected = {f"do-nothing-cli-{t}" + (".zip" if t.endswith("msvc") else ".tar.gz")
                for t in CONFIG["targets"]}
    if archives != expected:
        raise SystemExit(f"Unexpected or missing native archives: {sorted(archives ^ expected)}")

    release = Path("target/release")
    release.mkdir(exist_ok=False)
    (release / "dist-manifest.json").write_bytes(data)
    checksums = (DISTRIB / "sha256.sum").read_text().splitlines()
    digests = {}
    for name in sorted(archives):
        digest = hashlib.sha256((DISTRIB / name).read_bytes()).hexdigest()
        digests[name] = digest
        entry = f"{digest} *{name}"
        if (manifest["artifacts"][name]["checksums"]["sha256"] != digest or
                entry not in checksums or (DISTRIB / f"{name}.sha256").read_text().strip() != entry):
            raise SystemExit(f"Invalid dist checksum for {name}")
        for file in (name, f"{name}.sha256"):
            shutil.copyfile(DISTRIB / file, release / file)
    for name in ("do-nothing-cli-installer.sh", "do-nothing-cli-installer.ps1", *PORTS):
        shutil.copyfile(DISTRIB / name, release / name)
    require_checksums(release, digests)
    # Expand dist's checksum list to include the adapters, installers and manifest.
    lines = [f"{hashlib.sha256(f.read_bytes()).hexdigest()} *{f.name}\n"
             for f in sorted(release.iterdir()) if f.suffix != ".sha256"]
    (release / "sha256.sum").write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"Staged {len(archives)} native archives, {len(PORTS)} embedding packages and both installers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("plan", "local", "stage", "tests"))
    args = parser.parse_args()
    if args.command == "local":
        local(os.environ["TARGET"])
    else:
        {"plan": plan, "stage": stage, "tests": tests}[args.command]()
