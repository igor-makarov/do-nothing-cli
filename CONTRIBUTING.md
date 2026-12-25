# Change request · Form 0-C

A change to the implementation is welcome. A change to the filing cabinet
requires a separate act of the legislature.

## Work from source

Install [Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23).
Use Clang 16 or later on Linux, Xcode Command Line Tools on Apple silicon,
or LLVM and the MSVC toolchain on [Windows](https://github.com/anomalyco/blood/blob/v0.0.23/docs/windows-bootstrap.md).
Run these commands in the checkout root.

```sh
blood check
blood lint
blood test --engine native --release --guard
blood run nothing.main -- --depth 3 --audit 42
blood build nothing.main --release -o do-nothing
python ci/smoke.py ./do-nothing
```

On Windows, use `do-nothing.exe` as the build output and smoke test argument.
The black-box checks use Python 3.12 or newer and the standard library.
`blood test` also works. An explicit VM-only run cannot exercise the console
tests because they use Blood's test providers for host effects.

The workspace has three packages. Make changes to the pure algorithm in
[kernel](kernel), argument parsing and terminal output in [cli](cli), and the
WebAssembly or foreign calling conventions in [ports](ports). Review the
[proof](docs/design.md) before changing the operation set.

## Inspect a local distribution

Install [dist 0.34.0](https://github.com/axodotdev/cargo-dist/releases/tag/v0.34.0).
From a clean checkout on Linux x64, the following builds only the host archive.
Use a target from [the table](docs/install.md) appropriate to your build host
if it differs. The precise triples are in [dist-workspace.toml](dist-workspace.toml).

```sh
dist generate --check
python ci/release.py plan
TARGET=x86_64-unknown-linux-gnu python ci/release.py local
dist build --artifacts=global --tag v0.1.0
```

The last command renders upstream installer templates for local inspection.
The complete [release process](docs/releases.md) requires every target manifest
before applying the mandatory checksum checks. For a complete unsigned rehearsal,
run **Build, attest and release** manually against a branch. Download its
`distribution` artifact and unpack it into `assets` to repeat an installer test.

```sh
python ci/installer.py --tag v0.1.0 --target x86_64-unknown-linux-gnu --staged assets
```

That test uses mise, a temporary local HTTP listener, and an isolated install
directory. It neither publishes a release nor changes the user's shell profile.
To test the Wasm adapters separately, install LLVM with `wasm-ld` and Node 22+
and run `python ci/ports.py wasm`. For Apple app targets, run
`python ci/ports.py apple` on Apple silicon with the Xcode 26 SDKs installed.

## Reviewer checklist

- Does the new behavior survive all 64 depths, both settlement decisions and
  all 256 starting positions?
- Can the test suite still detect a damaged final position, a dishonest
  optimizer and an identity program that leaves an instruction behind?
- Does a plain pipe receive zero bytes? Does the audience hear the punchline?
- Is the kernel still capability-free? Does the certificate still satisfy
  [its schema](docs/receipt.schema.json)?
- If packaging changed, do both installers reject an altered archive?

For a regression, include the target, version, command, exit status and minimum
reproducing example. A blank attachment alone is insufficient evidence of failure.
