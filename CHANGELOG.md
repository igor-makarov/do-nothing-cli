# Changelog

## 0.2.0

The Department of Inaction has replaced its entire production line.
Output remains at zero bytes per pipe.

- Blood now builds all 19 targets and runs the CLI smoke tests. Python is no longer required.
- dist generates the native archives, SHA-256 checksums and installers.
- GitHub signs the release files. The installer checks use mise to install all eight native archives after publication.

```sh
mise exec github:igor-makarov/do-nothing-cli@0.2.0 -- do-nothing --verbose
```

[Verify signatures or embed the Apple and WebAssembly libraries](https://github.com/igor-makarov/do-nothing-cli/blob/v0.2.0/docs/install.md)

## 0.1.0

The first successful deployment of nothing.
