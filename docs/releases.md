# Release engineering · Chain of custody

The department will accept an empty plan. It will reject an empty archive.

[dist](https://github.com/axodotdev/cargo-dist) owns packaging, checksums,
the shell and PowerShell installers, and GitHub Releases. It generates
[release.yml](../.github/workflows/release.yml) from [dist-workspace.toml](../dist-workspace.toml),
[dist.toml](../dist.toml) and [ci/setup.yml](../ci/setup.yml). Edit those inputs
and run `dist generate` to update the workflow.

## What happens to a tag

1. Dist calls [ci/build.blood](../ci/build.blood) for each of the eight native
   targets. The script reads `CARGO_DIST_TARGET`, translates Android's target
   name for Blood and produces `do-nothing` or `do-nothing.exe`.
2. Two build jobs also run [ci/ports.blood](../ci/ports.blood). Linux x64
   tests and packages the two WebAssembly modules. The Apple silicon runner
   builds the nine application libraries with Xcode. The setup steps upload
   these archives under the `artifacts-*` prefix that dist collects.
3. Dist generates the native checksums and installers. At announcement time
   [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations)
   sign the provenance of all release files, including both embedding archives.
   GitHub publishes them under the version tag.
4. After a successful tag run, [installer.yml](../.github/workflows/installer.yml)
   installs each signed native archive through mise. It also runs the generated
   shell and PowerShell installers on the desktop platforms. Ubuntu runs both
   static Linux builds and inspects the Android loader. A device is needed to
   [run the Android executable](install.md#what-ships-where).

These checks run against the public release. A failure leaves it visible.
Investigate before issuing a new patch version. To repeat the checks for an
existing release, run `gh workflow run installer.yml -f tag=v0.2.0`.

## Publishing

Pull requests build the distribution without signing or publishing it.
The [test workflow](../.github/workflows/test.yml) runs the Blood tests and
the 128-case executable check on pull requests and pushes to `main`.

Update the version in `dist.toml`, `cli/console.blood` and the three
`package.blood` files. Update the README and installation examples, then add
release notes to [the changelog](../CHANGELOG.md). Dist uses them on GitHub.
Once the checks pass, tag the intended commit. For example, for version 0.2.1
an authorized maintainer would run

```sh
git tag -a v0.2.1 -m "Maintenance of nothing"
git push origin refs/tags/v0.2.1
```

See [installation and verification](install.md) for the signing identity and
how to verify individual files. The v0.1.0 release predates the move to
dist's stock installers and includes a separate saved provenance bundle.
