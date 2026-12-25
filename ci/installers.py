"""Add mandatory SHA-256 checks where dist 0.34.0 skips them.

Keep dist's platform detection, network handling, extraction and layout. Refuse
a template change until the upstream installer has been reviewed again.
"""

SHELL_ORIGINAL = '''            if ! check_cmd sha256sum; then
                say "skipping sha256 checksum verification (it requires the 'sha256sum' command)"
                return 0
            fi
            _calculated_checksum="$(sha256sum -b "$_file" | awk '{printf $1}')"'''

SHELL_REQUIRED = """            if check_cmd sha256sum; then
                _calculated_checksum="$(sha256sum "$_file" | awk '{printf $1}')"
            elif check_cmd shasum; then
                _calculated_checksum="$(shasum -a 256 "$_file" | awk '{printf $1}')"
            else
                err "SHA-256 verification requires sha256sum or shasum"
            fi"""

PS_DOWNLOAD = '  Invoke-DownloadFile -client $wc -url $url -path $dir_path'
PS_VALIDATE = """
  $checksums = @{
@CHECKSUMS@
  }
  $actual = (Get-FileHash -LiteralPath $dir_path -Algorithm SHA256).Hash
  if (-not $checksums.ContainsKey($artifact_name) -or $actual -ne $checksums[$artifact_name]) {
    throw "SHA-256 checksum mismatch for $artifact_name"
  }"""


def replace_once(text, original, replacement):
    if text.count(original) != 1:
        raise SystemExit(f"Review the updated dist template near {original.splitlines()[0]!r}")
    return text.replace(original, replacement)


def require_checksums(directory, digests):
    sh = directory / "do-nothing-cli-installer.sh"
    ps = directory / "do-nothing-cli-installer.ps1"
    shell = sh.read_text(encoding="utf-8")
    powershell = ps.read_text(encoding="utf-8")
    rows = []
    for name, digest in sorted(digests.items()):
        if name.endswith(".zip"):
            if name not in powershell:
                raise SystemExit(f"PowerShell installer is missing {name}")
            rows.append(f"    '{name}' = '{digest}'")
        elif name not in shell or digest not in shell:
            raise SystemExit(f"Shell installer is missing {name} or its checksum")
    shell = replace_once(shell, SHELL_ORIGINAL, SHELL_REQUIRED)
    powershell = replace_once(powershell, r'  $dir_path = "$tmp\$app_name$zip_ext"',
                              '  $dir_path = Join-Path $tmp "$app_name$zip_ext"')
    validation = PS_VALIDATE.replace("@CHECKSUMS@", "\n".join(rows))
    powershell = replace_once(powershell, PS_DOWNLOAD, PS_DOWNLOAD + validation)
    sh.write_text(shell, encoding="utf-8", newline="\n")
    ps.write_text(powershell, encoding="utf-8", newline="\n")
