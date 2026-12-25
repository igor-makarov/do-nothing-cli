# Release engineering · Chain of custody

The department will accept an empty plan. It will reject an empty archive.

[release.yml](../.github/workflows/release.yml) is the tag-build workflow.
[installer.yml](../.github/workflows/installer.yml) is a separate reusable
workflow with a manual entry point for an already published release.

## What gets signed

GitHub Actions uses an OIDC identity and [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations)
to sign build provenance for every file in the staged distribution. Subjects
include the CLI archives, per-archive checksums, two embedding packages, both
installers, `dist-manifest.json` and `sha256.sum`. Verification can require
both the signer workflow and the source tag. The signing job receives no
personal signing key.

This is artifact provenance. Git tags, macOS Developer ID notarization and
Windows Authenticode signatures are separate mechanisms. GitHub also generates
source snapshots automatically. They are outside the release job's set of
signed assets.

## Normal passage of a bill

1. **Plan.** `dist plan` reads [dist.toml](../dist.toml) and
   [dist-workspace.toml](../dist-workspace.toml). The first file declares a
   generic, non-Cargo package. The second pins dist, the native targets,
   build runners, archive formats and installers. The job checks the version
   across all three Blood packages, the CLI and the pushed tag. A stable tag
   must be exactly `vMAJOR.MINOR.PATCH`.
2. **Build.** Eight jobs each run `dist build --artifacts local`. Dist calls
   [ci/build.py](../ci/build.py) with `CARGO_DIST_TARGET`. Blood compiles the CLI
   with `BLOOD_CPU=generic`. The adapter checks the binary format, CPU and Linux
   interpreter policy. Android uses the NDK and the short target `android-arm64`.
   The Linux x64 job also runs the workspace tests with release optimizations
   and guards. The macOS archive targets Apple silicon.
3. **Embed.** [ci/ports.py](../ci/ports.py) runs the two Wasm guests on Node,
   and builds nine Apple library slices with Xcode. The Apple silicon job
   switches to Xcode 26.3 for those libraries and uploads them alongside the
   macOS CLI archive. Each library must have the expected architecture,
   generated header and public symbol. These targets have no desktop installer.
4. **Stage.** The global dist pass receives every local manifest and archive.
   [ci/release.py](../ci/release.py) checks the complete inventory and the
   SHA-256 digests. [ci/installers.py](../ci/installers.py) gives the PowerShell
   installer a required digest table and makes the shell installer require
   `sha256sum` or `shasum`. A change to the expected template stops the build.
   `sha256.sum` covers every payload plus the manifest. The dist manifest
   describes the native distribution. The two embedding archives are added
   alongside it.
5. **Preflight.** The reusable workflow tests the staged distribution. Every
   target must reject a modified archive first. It then downloads the original
   with the generated installer and, independently, with mise's HTTP backend.
   A temporary loopback server exposes only the assets under test. Both
   installations must match the executable in the archive byte for byte.
6. **Sign and publish.** Only a matching tag push to
   `igor-makarov/do-nothing-cli` reaches this job. It downloads the tested
   artifact without checking out or running application code. `actions/attest`
   signs the files. The job verifies the checksum list against the resulting
   attestation, then checks the staged payloads. `gh release create --verify-tag`
   publishes those same files alongside their proof, `provenance.sigstore.json`.
   All other jobs have read-only repository permissions.
7. **Inspect the delivery.** The release job explicitly calls the installer
   workflow again. This avoids depending on another workflow starting from an
   event emitted by `GITHUB_TOKEN`. The inspector fetches the installer, archive
   and checksum list with `gh` and verifies each attestation before using them.
   Mise now uses the GitHub backend with an exact asset name, version, checksum
   and required attestations. Failure at this point leaves the published release
   visible and the workflow red. Investigate before issuing another tag.

The installer checks run on the target desktop OS and CPU. The musl cases
simulate the installer’s libc probe on Ubuntu, then run the real static binaries.
The Android case simulates the OS probe and checks the Android loader and byte
identity. A hosted Linux runner does not execute the Bionic binary. The
[installation guide](install.md) includes the additional ADB device check.

## Rehearsal and promotion

Pull requests, pushes to `main` and a manual run of the build workflow exercise
the build and preflight without publishing. For a release, update the version
in `dist.toml`, `cli/console.blood` and each `package.blood`. Update the pinned
mise example and release link in the [README](../README.md). Review the green
build for the intended commit, then have an authorized maintainer push its
matching version tag. For example, a patch release after v0.1.0 could use
the following commands.

```sh
git tag -a v0.1.1 -m "Maintenance of nothing"
git push origin refs/tags/v0.1.1
```

To recheck the first release, select **Verify installers with mise** in Actions
and supply `v0.1.0`, or use the GitHub CLI.

```sh
gh workflow run installer.yml -f tag=v0.1.0
```

Protect release tags against unreviewed pushes. Consider enabling immutable
releases. Never repair a bad release by moving its existing tag. Issue a new
patch version and preserve the evidence.

## Why the workflow is maintained here

Dist 0.34.0 generates the plan, packages, checksums, installer templates and
release notes. We maintain the GitHub workflow to test the generated installers
**before** granting signing permissions and to package the library-only targets.
`allow-dirty = ["ci"]` tells dist to leave that orchestration in place. The
`github-attestations` setting records the intended policy in the plan. The
explicit attestation action is the step that actually signs files.

When upgrading, review the [pinned tool hashes](../ci/setup.py), action commit
IDs, Blood target table and installer templates together. Run `dist generate
--check`, `python ci/release.py plan` and `actionlint`. Test the complete
distribution again before cutting a tag.
