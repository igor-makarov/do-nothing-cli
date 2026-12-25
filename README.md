# do-nothing-cli

**Department of Inaction · Office of Change Control · Form 0**

> What does it do?
>
> That's the beauty of it, it doesn't do anything.

The department has received your request to leave things as they are. Twelve offices
have proposed amendments. Each has also filed a withdrawal. An independent inspector
has considered all 256 possible starting conditions. The deployment is approved.

```console
$ do-nothing
What does it do?

  01  Intake         1 change request, 12 departments
  02  Planning       12 amendments, 12 withdrawals
  03  Optimization   24 instructions reduced to 0
  04  Verification   256 of 256 starting states unchanged
  05  Deployment     No changes committed successfully.

That's the beauty of it, it doesn't do anything.
```

On a terminal you see the minutes. In a pipeline you get the product.

```console
$ do-nothing | wc -c
0
```

## Convene a meeting

Install [v0.2.0](https://github.com/igor-makarov/do-nothing-cli/releases/tag/v0.2.0)
with [mise](https://mise.jdx.dev/) and call the meeting to order.

```sh
mise exec github:igor-makarov/do-nothing-cli@0.2.0 -- do-nothing --verbose
```

The CLI runs on Linux and Windows (x64 and ARM64), macOS 15+ (Apple silicon)
and Android (ARM64). The same kernel also runs in WebAssembly and Apple apps.
See [installation and verification](docs/install.md) for all 19 targets, pinned
releases, GitHub attestations and the shell and PowerShell installers.

### Build from source

With [Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23) and
Clang 16 or newer, run these commands from the repository root.

```sh
blood run nothing.main -- --verbose
blood build nothing.main --release -o do-nothing
./do-nothing --depth 3 --audit 42
```

## Follow a file

A file is a single byte held in memory. The departments move it between 256 positions.
Each office must undo its own amendment, in reverse order of seniority. Request a
carbon copy to see which motions would have passed.

```console
$ do-nothing --depth 3 --audit 42
FORM 0-B   /   Routing slip for file 42

  Dept   Motion      Instruction   From    To
    01   file        forward         42    43
    02   file        exchange        43   178
    03   file        backward       178   177
    03   withdraw    forward        177   178
    02   withdraw    exchange       178    43
    01   withdraw    backward        43    42

File 42 returned to its original position. 0 instructions committed.
```

The optimizer cancels adjacent inverse instructions. A separate interpreter runs
both the submitted and optimized programs on **every possible byte**. Even an
identity program fails inspection if a single instruction survives. Blood's linear
types make the approved job settle exactly once, by commit or rollback. The kernel
has an empty capability list.

## Choose the paperwork

Use `--depth N` for 1 to 64 departments and `--dry-run` to rehearse the deployment.
Choose at most one output mode.

| Mode | Service provided |
| --- | --- |
| No flag | Minutes on a terminal, zero bytes when redirected |
| `-q`, `--quiet` | Closed meeting |
| `-v`, `--verbose` | Public minutes, even when redirected |
| `--audit N` | Route of one hypothetical file, numbered 0 through 255 |
| `--json` | One machine-readable [receipt](docs/receipt.schema.json) |
| `--explain` | The two-line joke |

```console
$ do-nothing --dry-run --json
{"schema":1,"status":"rolled_back","depth":12,"proposed":24,"remaining":0,"states_checked":256,"changes":[]}
$ do-nothing 'what does it do?'
That's the beauty of it, it doesn't do anything.
```

`--help`, `--version` and the quoted question stand alone. The program never reads
stdin. It uses CPU time and memory and may write to stdout or stderr. It has no
filesystem, clock, network or random-number capability. There is no account to open,
model to download, or telemetry to opt out of.

## The filing cabinet

| Form | Purpose |
| --- | --- |
| [Historical file](docs/history.md) | Wahlstrom, Simak, Boeing and the wandering punchline |
| [Specification and proof](docs/design.md) | Why the process terminates and why subtraction alone would fail |
| [Operator handbook](docs/operations.md) | Exit codes, service objectives and the procedure for accidental progress |
| [Release engineering](docs/releases.md) | How dist, GitHub and mise establish custody of absolutely nothing |
| [Change request](CONTRIBUTING.md) | How to modify the implementation while preserving its output contract |

The CLI, build scripts and smoke tests are written in Blood. [dist](https://github.com/axodotdev/cargo-dist)
packages the releases. The entire application, including its help desk, runs offline.
