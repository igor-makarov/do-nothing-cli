"""Exercise dist's real installer and a second, independent mise installation."""

import argparse
from contextlib import contextmanager
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from threading import Thread
import zipfile

from smoke import check, receipt

REPO = "igor-makarov/do-nothing-cli"


@contextmanager
def serve(directory):
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def download(tag, assets, names):
    for name in names:
        subprocess.run(["gh", "release", "download", tag, "-R", REPO, "-p", name,
                        "--dir", assets], check=True)
        subprocess.run(["gh", "attestation", "verify", assets / name, "-R", REPO,
                        "--signer-workflow", f"{REPO}/.github/workflows/release.yml",
                        "--source-ref", f"refs/tags/{tag}"], check=True)


def archive_binary(archive, exe):
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as package:
            member, = [m for m in package.namelist() if Path(m).name == exe]
            return package.read(member)
    with tarfile.open(archive) as package:
        member, = [m for m in package if m.isfile() and Path(m.name).name == exe]
        return package.extractfile(member).read()


def dist_install(root, script, url, target, exe, *, reject=False):
    destination = root / "unmanaged"
    env = dict(os.environ, DO_NOTHING_CLI_UNMANAGED_INSTALL=str(destination),
               DO_NOTHING_CLI_DOWNLOAD_URL=url, NO_PROXY="127.0.0.1")
    # The generated PowerShell script sets an explicit proxy even for loopback.
    env.pop("HTTPS_PROXY", None)
    env.pop("ALL_PROXY", None)
    # Hosted Linux runs glibc. Exercise the installer's platform detection
    # for musl and Android as well, using narrow replacements for the OS probes.
    if target.endswith(("musl", "android")):
        probes = root / "probes"
        probes.mkdir()
        if target.endswith("musl"):
            probe = probes / "ldd"
            probe.write_text('#!/bin/sh\necho "musl libc"\n')
        else:
            probe = probes / "uname"
            probe.write_text('#!/bin/sh\ncase "$1" in\n  -o) echo Android ;;\n'
                             '  -m) echo aarch64 ;;\n  *) exec /usr/bin/uname "$@" ;;\nesac\n')
        probe.chmod(0o755)
        env["PATH"] = str(probes) + os.pathsep + env["PATH"]
    command = ["pwsh", "-NoProfile", "-NonInteractive", "-File"] if os.name == "nt" else ["sh"]
    result = subprocess.run([*command, script], check=not reject, cwd=root, env=env,
                            timeout=120, capture_output=reject)
    if reject:
        log = (result.stdout + result.stderr).lower()
        if result.returncode == 0 or b"checksum mismatch" not in log or (destination / exe).exists():
            raise SystemExit(f"Installer failed to reject a damaged archive: {log!r}")
        print("Installer rejected a changed archive before extraction")
    return destination / exe


def mise_install(root, url, name, version, digest, published, credentials):
    root.mkdir()
    env = dict(os.environ, MISE_YES="1", MISE_MINIMUM_RELEASE_AGE="0", NO_PROXY="127.0.0.1")
    for key in ("DATA", "CACHE", "CONFIG", "STATE"):
        env[f"MISE_{key}_DIR"] = str(root / key.lower())
    config = root / "mise.toml"
    backend = f"github:{REPO}" if published else "http:do-nothing"
    source = (f'asset_pattern = "{name}"\nattestations_since = "0.1.0"\n' if published
              else f'url = "{url}/{name}"\n')
    config.write_text(f'[tools."{backend}"]\nversion = "{version}"\n'
                      f'checksum = "sha256:{digest}"\n' + source, encoding="utf-8")

    def mise(*args):
        return subprocess.check_output(["mise", *args], env=env, cwd=root, text=True, timeout=120)

    mise("trust")
    if published:
        env.update(credentials)
    mise("install")
    for key in credentials:
        env.pop(key, None)
    return Path(mise("which", "do-nothing").strip()), mise


def test(args, root):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.tag):
        raise SystemExit("Expected vMAJOR.MINOR.PATCH")
    windows = args.target.endswith("windows-msvc")
    exe = "do-nothing.exe" if windows else "do-nothing"
    name = "do-nothing-cli-" + args.target + (".zip" if windows else ".tar.gz")
    installer = "do-nothing-cli-installer." + ("ps1" if windows else "sh")
    assets = root / "artifacts"
    assets.mkdir()
    names = [installer, name, "sha256.sum"]
    if args.staged:
        for filename in names:
            shutil.copyfile(args.staged / filename, assets / filename)
    else:
        download(args.tag, assets, names)
    # Only gh and the published mise download need read access to GitHub.
    credentials = {key: os.environ.pop(key) for key in ("GH_TOKEN", "GITHUB_TOKEN")
                   if key in os.environ}
    script = assets / installer
    archive = assets / name
    if f"https://github.com/{REPO}/releases/download/{args.tag}" not in script.read_text(encoding="utf-8"):
        raise SystemExit("Unexpected installer origin or release tag")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if f"{digest} *{name}" not in (assets / "sha256.sum").read_text().splitlines():
        raise SystemExit(f"Missing or invalid checksum for {name}")
    expected = archive_binary(archive, exe)
    # Isolate the installer from other assets and leave shell profiles alone.
    with serve(assets) as url:
        if args.staged:
            # Trailing data preserves a readable archive. Only integrity checks should reject it.
            damaged = root / "damaged"
            damaged.mkdir()
            original = archive.read_bytes()
            archive.write_bytes(original + b"unauthorized progress")
            dist_install(damaged, script, url, args.target, exe, reject=True)
            archive.write_bytes(original)
        native = dist_install(root, script, url, args.target, exe)
        managed, mise = mise_install(root / "mise", url, name, args.tag[1:], digest,
                                     not args.staged, credentials)
        for installed in (native, managed):
            if not installed.resolve().is_relative_to(root) or installed.read_bytes() != expected:
                raise SystemExit(f"{installed} did not match {name}")
        if args.target.endswith("android"):
            if b"/system/bin/linker64\0" not in expected:
                raise SystemExit("Android executable missing Bionic interpreter")
            print("Android installer selection and extraction passed. No Android runtime on host.")
            return
        if json.loads(mise("exec", "--", "do-nothing", "--json")) != receipt():
            raise SystemExit("Unexpected mise receipt")
        work = root / "empty"
        work.mkdir()
        check(native, work, args.tag[1:], exhaustive=False)
        check(managed, work, args.tag[1:])
    print(f"{args.target} passed through dist and mise")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--staged", type=Path, help="local assets instead of an attested GitHub release")
    with tempfile.TemporaryDirectory() as temp:
        test(parser.parse_args(), Path(temp).resolve())
