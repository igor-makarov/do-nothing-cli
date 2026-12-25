# Change request · Form 0-C

A change to the implementation is welcome. A change to the filing cabinet
requires a separate act of the legislature.

## Work from source

Install [Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23)
directly or run `mise install` in the repository with mise activated. Use Clang
16 or newer on Linux, Xcode Command Line Tools on Apple silicon, or LLVM and
the MSVC toolchain on [Windows](https://github.com/anomalyco/blood/blob/v0.0.23/docs/windows-bootstrap.md).

```sh
blood check
blood lint
blood test --engine native --release --guard
blood run nothing.main -- --depth 3 --audit 42
blood build nothing.main --release -o do-nothing
blood run ci/smoke.blood -- ./do-nothing
```

On Windows, use `do-nothing.exe` as the build output and smoke test argument.
The smoke test launches the binary, checks the silent pipe and reads the
JSON receipt for every depth under both commit and rollback.

Make changes to the pure algorithm in [kernel](kernel), argument parsing and
terminal output in [cli](cli), and the embedding interfaces in [ports](ports).
Review the [proof](docs/design.md) before changing the operation set.

## Build a distribution

Install [dist 0.34.0](https://github.com/axodotdev/cargo-dist/releases/tag/v0.34.0).
For a local build on Linux x64, run

```sh
dist plan
BLOOD_CPU=generic dist build --artifacts=local --target=x86_64-unknown-linux-gnu
```

Find the archive and its checksum in `target/distrib/`. Use the matching target
from [dist-workspace.toml](dist-workspace.toml) on another host.

For WebAssembly, install LLVM with `wasm-ld` and Node 22+ and run
`blood run ci/ports.blood -- wasm`. For Apple libraries, use Xcode 26 on
Apple silicon and run `blood run ci/ports.blood -- apple`. Both commands
write to `target/ports/`.

See [release engineering](docs/releases.md) for the generated workflow
and the published installer checks.

## Reviewer checklist

- Does every approved request return all 256 starting positions unchanged?
- Can the tests still detect a damaged final position, a dishonest optimizer
  and an identity program that leaves an instruction behind?
- Does a plain pipe receive zero bytes? Does the audience hear the punchline?
- Is the kernel still capability-free? Does the receipt satisfy
  [its schema](docs/receipt.schema.json)?

For a regression, include the target, version, command, exit status and minimum
reproducing example. A blank attachment alone is insufficient evidence of failure.
