"""Black-box conformance tests. Run against an installed, single-file executable."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

if not __debug__:
    raise SystemExit("Conformance tests require Python assertions")

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "dist.toml").read_text())["package"]["version"]
QUESTION = "What does it do?"
ANSWER = "That's the beauty of it, it doesn't do anything."


def receipt(depth=12, dry=False):
    return {
        "schema": 1, "status": "rolled_back" if dry else "committed", "depth": depth,
        "proposed": 2 * depth, "remaining": 0, "states_checked": 256, "changes": [],
    }


def check(executable, cwd, version=VERSION, exhaustive=True):
    def run(*args, status=0):
        proc = subprocess.run([executable, *args], cwd=cwd, capture_output=True,
                              input=b"this is not a filter\n", timeout=10)
        assert proc.returncode == status, (args, proc)
        if status:
            assert not proc.stdout and proc.stderr.startswith(b"do-nothing: "), proc
        else:
            assert not proc.stderr, proc
        return proc.stdout.decode("utf-8").replace("\r\n", "\n")

    before = list(cwd.iterdir())
    assert run() == run("-q") == run("--dry-run") == ""
    assert run("--version") == f"do-nothing {version}\n"
    assert "Usage: do-nothing" in run("-h")
    assert run("--explain") == f"{QUESTION}\n{ANSWER}\n"
    assert run("what does it do?") == f"{ANSWER}\n"
    assert json.loads(run("--json")) == receipt()
    minutes = run("-v")
    assert minutes.startswith(QUESTION) and minutes.endswith(ANSWER + "\n")
    assert "24 instructions reduced to 0" in minutes
    assert "256 of 256 starting states unchanged" in minutes
    assert "Nothing rolled back successfully." in run("--dry-run", "-v")
    slip = run("--depth", "3", "--audit", "42")
    rows = [line.split() for line in slip.splitlines()[3:9]]
    assert [int(r[0]) for r in rows] == [1, 2, 3, 3, 2, 1]
    path = [42, 43, 178, 177, 178, 43, 42]
    assert [(int(r[3]), int(r[4])) for r in rows] == list(zip(path, path[1:]))
    assert "0 instructions committed." in slip
    for depth in (range(1, 65) if exhaustive else [1, 64]):
        for dry in (True, False):
            args = ["--json", "--depth", str(depth)] + (["--dry-run"] if dry else [])
            assert json.loads(run(*args)) == receipt(depth, dry)
    for args in [
        ["--depth"], ["--depth", "0"], ["--depth", "65"], ["--depth", "-1"],
        ["--depth", "12x"], ["--depth", "18446744073709551616"],
        ["--depth", "3", "--depth", "3"], ["--dry-run", "--dry-run"],
        ["--audit"], ["--audit", "256"], ["-q", "--json"], ["-v", "--quiet"],
        ["--help", "-v"], ["--unexpected"], ["some-file"],
    ]:
        run(*args, status=2)
    if os.name == "posix":
        # A real terminal must select the same minutes as an explicit -v.
        import pty
        master, slave = pty.openpty()
        try:
            subprocess.run([executable], cwd=cwd, stdout=slave, stdin=subprocess.DEVNULL,
                           stderr=subprocess.PIPE, timeout=10, check=True)
            os.set_blocking(master, False)
            data = os.read(master, 4096)
            assert data.replace(b"\r\n", b"\n").decode() == minutes, data
        finally:
            os.close(slave)
            os.close(master)
    assert list(cwd.iterdir()) == before, "the department left paperwork behind"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]).resolve(), Path(tmp))
    print("All 64 depths passed for commit and rollback.")
