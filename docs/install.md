# Receiving department · Installation and verification

To build from a checkout, see [Contributing](../CONTRIBUTING.md). The commands
below use [v0.1.0](https://github.com/igor-makarov/do-nothing-cli/releases/tag/v0.1.0).
For another release, substitute its version throughout.

## With mise

A recent version of [mise](https://mise.jdx.dev/dev-tools/backends/github.html)
can select a release archive and put `do-nothing` on your path for a single command.

```sh
mise exec github:igor-makarov/do-nothing-cli@0.1.0 -- do-nothing --explain
```

Pin the version to install it on release day. By default, mise's
`minimum_release_age` excludes releases less than 24 hours old from
`@latest`. For a first release, this can leave no eligible version.

To pin the version and **require** verified GitHub attestations for this and
future releases, put this in your project's `mise.toml`.

```toml
[tools."github:igor-makarov/do-nothing-cli"]
version = "0.1.0"
attestations_since = "0.1.0"
```

Run `mise install` and `mise exec -- do-nothing -v`. For a specific archive,
add an `asset_pattern` to that table, for example
`asset_pattern = "do-nothing-cli-x86_64-unknown-linux-musl.tar.gz"`
for the static Linux x64 build. CI tests the exact asset names listed below.
The static binaries also run on glibc systems.

## With the dist installers

Use a current, authenticated [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify).
Download the script, verify the signing workflow and source tag, then run it.
An unmanaged installation places the executable directly in the directory
you choose and leaves shell profiles alone. Use a new directory to avoid
overwriting another installation.

### Linux (x64 and ARM64) and macOS (Apple silicon)

```sh
set -e
repo=igor-makarov/do-nothing-cli
tag=v0.1.0
script=do-nothing-cli-installer.sh
gh release download "$tag" -R "$repo" -p "$script"
gh attestation verify "$script" -R "$repo" \
  --signer-workflow "$repo/.github/workflows/release.yml" \
  --source-ref "refs/tags/$tag"
DO_NOTHING_CLI_UNMANAGED_INSTALL="$PWD/bin" sh "$script"
./bin/do-nothing --json
```

The shell installer uses `sha256sum` or `shasum -a 256`. On Linux it can
select the static musl archive when the host glibc is too old.

### Windows

```powershell
$repo = "igor-makarov/do-nothing-cli"
$tag = "v0.1.0"
$script = "do-nothing-cli-installer.ps1"
gh release download $tag -R $repo -p $script
if ($LASTEXITCODE) { throw "Download failed" }
gh attestation verify $script -R $repo --signer-workflow "$repo/.github/workflows/release.yml" --source-ref "refs/tags/$tag"
if ($LASTEXITCODE) { throw "Verification failed" }
$env:DO_NOTHING_CLI_UNMANAGED_INSTALL = Join-Path $PWD "bin"
& ".\$script"
.\bin\do-nothing.exe --json
```

The PowerShell installer uses `Get-FileHash`. Each verified installer contains
the expected archive digests. You can also verify any downloaded archive,
`sha256.sum` or `dist-manifest.json` directly with the same `gh attestation verify`
command. In a clean directory containing the full set of assets, verify the
attestation of `sha256.sum` first, then run `sha256sum -c sha256.sum`.

### With a saved attestation

Each release includes the signed `provenance.sigstore.json` bundle. If the
attestation service is inaccessible, download the bundle alongside the asset
and add `--bundle provenance.sigstore.json` to the verification command.
This verifies the certificate's repository name at signing time. Live verification
also checks the current GitHub repository identity. A fully offline environment
needs a separate trusted root as described in the [GitHub CLI manual](https://cli.github.com/manual/gh_attestation_verify).

## What ships where

This inventory follows the [Blood 0.0.23 target profiles](https://github.com/anomalyco/blood/blob/v0.0.23/docs/targets.md).
An archive contains a single CLI executable and its README. The native filename
is `do-nothing-cli-` followed by the archive suffix in the table.

| System | Blood target | Archive suffix |
| --- | --- | --- |
| Linux x64, glibc | `linux-x64` | `x86_64-unknown-linux-gnu.tar.gz` |
| Linux ARM64, glibc | `linux-arm64` | `aarch64-unknown-linux-gnu.tar.gz` |
| Linux x64, static | `x86_64-unknown-linux-musl` | `x86_64-unknown-linux-musl.tar.gz` |
| Linux ARM64, static | `aarch64-unknown-linux-musl` | `aarch64-unknown-linux-musl.tar.gz` |
| macOS 15+ Apple silicon | `macos-arm64` | `aarch64-apple-darwin.tar.gz` |
| Windows x64, experimental | `windows-x64` | `x86_64-pc-windows-msvc.zip` |
| Windows ARM64, experimental | `windows-arm64` | `aarch64-pc-windows-msvc.zip` |
| Android ARM64, API 28+ | `android-arm64` | `aarch64-linux-android.tar.gz` |

On Android, verify the archive on a workstation, extract it, then transfer
`do-nothing` to an executable location on the device. This is an Android
shell executable. There is no APK. An example for a device you control with
ADB enabled follows.

```sh
adb push do-nothing /data/local/tmp/do-nothing
adb shell chmod 755 /data/local/tmp/do-nothing
adb shell /data/local/tmp/do-nothing --json
```

### WebAssembly

Verify and unpack `do-nothing-wasm.tar.gz`. `wasm32-wasip1` provides
`do-nothing.wasi.wasm`, a one-shot command that writes the default JSON
receipt. `wasm32-unknown-unknown` provides `do-nothing.wasm`, a module with no
imports. The embedded interface is `dn_certify(depth)`. It returns `256` on
success and `0` for invalid depth or failed inspection. A WebAssembly trap
must also be treated as a failure. See [the test host](../ci/wasm.mjs).

```js
const { instance } = await WebAssembly.instantiate(bytes)
instance.exports.__wasm_call_ctors?.()
console.log(instance.exports.dn_certify(12)) // 256
```

### Apple applications

Verify and unpack `do-nothing-apple.tar.gz`. Each of the following nine
directories holds a matching `libdo-nothing.a` and `do-nothing.h`. Link the
slice matching the application target. The embedding app supplies the SDK,
system libraries and signing identity.

| Family | Device or application | Simulator |
| --- | --- | --- |
| iOS 17.4+ | `ios-arm64` | `ios-sim-arm64` |
| Mac Catalyst 17.4+ | `maccatalyst-arm64` | — |
| tvOS 17.4+ | `tvos-arm64` | `tvos-sim-arm64` |
| visionOS 1.1+ | `visionos-arm64` | `visionos-sim-arm64` |
| watchOS 26+ device, 10.4+ simulator | `watchos-arm64` | `watchos-sim-arm64` |

Include the generated header and call `uint32_t dn_certify(uint32_t depth)`.
The return convention is the same as WebAssembly. Follow Blood's
[foreign-thread and trap rules](https://github.com/anomalyco/blood/blob/v0.0.23/docs/guide/ffi.md).
The app targets support libraries only. They share the inspection logic and
leave presentation to the host application.
