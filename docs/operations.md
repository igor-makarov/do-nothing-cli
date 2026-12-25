# Operator handbook · Incident response for accidental progress

## First boot

Run `do-nothing --explain`. If the answer is familiar, installation is complete.
Run `do-nothing --depth 64 --json` if the purchasing office requires evidence
of maximum capacity.

| Field | Acceptable value |
| --- | --- |
| `schema` | `1` |
| `status` | `committed` or `rolled_back` |
| `depth` | Integer from 1 to 64, default 12 |
| `proposed` | Exactly twice the depth |
| `remaining` | `0` |
| `states_checked` | `256` |
| `changes` | `[]` |

The [schema](receipt.schema.json) checks the fields, constants and ranges.
The relation between `depth` and `proposed` is checked separately. For example,
this verifies a production run without parsing the human-readable minutes.

```sh
do-nothing --json | jq -e '
  .schema == 1 and .status == "committed" and
  .proposed == 2 * .depth and .states_checked == 256 and
  .remaining == 0 and .changes == []
'
```

### Service objectives

| Indicator | Objective | Measurement |
| --- | --- | --- |
| Useful changes deployed | 0 | Length of `changes` |
| Filing errors tolerated | 0 | All 256 positions checked before settlement |
| Unsolicited bytes in a pipe | 0 | `do-nothing \| wc -c` |
| Time from request to useful result | Unbounded | No useful result is scheduled |

The Blood tests cover the first three objectives. The final one has an excellent
forecast and a very small sample of completed observations.

## Exit status

| Status | Interpretation | Operator action |
| --- | --- | --- |
| `0` | Normal completion, information request or closed output pipe | File the receipt if requested |
| `1` | Inspection refused a change or an output error occurred | Preserve stderr and the exact arguments |
| `2` | Invalid request | Correct the flags before resubmitting |

These are application statuses. A signal, a runtime trap or a shell that cannot
start the program has its own rules. A broken pipe is treated as an audience
that has heard enough.

## Runbook for a suspected change

**Severity 1** applies when `changes` contains anything, an instruction survives,
or inspection finds a changed byte. Stop distributing the affected version.
Record its tag, target, archive digest and command line. Reproduce with
`--json` and the original depth. Verify the archive's attestation. If a
verified copy differs from the installed executable, investigate the installation
first. Otherwise, run the three refusal cases in
[acceptance_tests.blood](../kernel/acceptance_tests.blood). Compare the
[proposal](../kernel/proposal.blood) with its [reduction](../kernel/optimizer.blood).

**Severity 2** applies when plain redirected output is nonempty. Confirm that
stdout is redirected and that the caller didn't request `-v`, `--audit`,
`--explain` or `--json`. Check the terminal and pipe tests in
[console_tests.blood](../cli/console_tests.blood). Do not hide a failing
test behind `--quiet`.

**Expected behavior** includes the following reports from the field.

- **“It prints nothing.”** A pipe receives exactly what was ordered. Use `-v`
  for a copy of the minutes.
- **“It ate my input.”** The program never reads stdin. A producer connected to
  it may see a broken pipe. Use a different command to consume or preserve data.
- **“It worked in the dry run.”** Both decisions require inspection. The only
  observable distinction in a receipt is `status`.
- **“Where did it save the audit?”** It wrote to stdout. Redirect the output if
  your retention policy requires a file. The shell owns that decision.

## Rollback

A rollback discards the empty deployment during the same invocation. There is
no persistent application state to restore. To undo an installation, uninstall
the tool through mise or remove the executable from its unmanaged directory.
The minutes of the meeting remain the operator's responsibility.
