# Standard DN-1 · The conservation of nothing

**Status** Approved unanimously, following the withdrawal of all objections.

A request contains a depth `d` and a choice of commit or rollback. It authorizes
the department to propose a change to a single byte and to prove the change
could never matter. The number on the filing cabinet runs from 0 to 255. A
“file” is one such position. There are no paths to open.

## Separation of duties

```mermaid
flowchart LR
    A["Request"] --> B["Intake<br/>1 ≤ d ≤ 64"]
    B --> C["Planning<br/>2d instructions"]
    C --> D["Local cancellation"]
    C --> E["Run on 256 inputs"]
    D --> F["Run on 256 inputs"]
    E --> G{"Unchanged, equal<br/>and empty?"}
    F --> G
    D --> G
    G -- yes --> H["Prepared"]
    H -- commit --> I["Execute empty list"]
    H -- roll back --> J["Discard empty list"]
    I --> K["Receipt"]
    J --> K
    G -- no --> L["Refuse deployment"]
```

| Office | Implementation | Authority |
| --- | --- | --- |
| Intake | [options.blood](../cli/options.blood) | Admit bounded requests and select one reporting mode |
| Planning | [proposal.blood](../kernel/proposal.blood) | Draft a program and its withdrawal |
| Efficiency | [optimizer.blood](../kernel/optimizer.blood) | Cancel neighboring inverse instructions |
| Inspection | [assurance.blood](../kernel/assurance.blood) | Reject an observable change, a disagreement or unfinished work |
| Deployment | [transaction.blood](../kernel/transaction.blood) | Consume exactly one approved job |
| Records | [report.blood](../kernel/report.blood), [audit.blood](../kernel/audit.blood) | Serialize a receipt or reconstruct one route |
| Public affairs | [console.blood](../cli/console.blood) | Deliver the minutes to stdout, complaints to stderr |
| Overseas correspondence | [adapters.blood](../ports/adapters.blood) | Expose the same check to an embedding application |

## The four motions

| Instruction | Effect on `x` | Withdrawal |
| --- | --- | --- |
| Forward | Add 1, wrapping 255 to 0 | Backward |
| Exchange | Swap the high and low four bits | Exchange |
| Backward | Subtract 1, wrapping 0 to 255 | Forward |
| Reflect | `255 − x` | Reflect |

The first `d` instructions repeat the order in the table. The second `d`
withdraw them from newest to oldest. Order matters. Starting at 0, forward
then exchange lands on 16. Exchange then forward lands on 1. Merely counting
motions and counting withdrawals could certify the wrong program.

## Why nothing gets through

Write `p q` for “run `p`, then `q`.” Each row is a permutation. For exchange,
write `x = 16a + b` with both digits below 16. Two exchanges give
`16a + b` again. Two reflections also restore `x`. The wrap cases make
forward and backward inverses at the boundaries.

Let `P` be the list of amendments. The submitted program is `P P⁻¹`.
An empty list has the identity effect. If `P = Q a`, the middle pair of
`Q a a⁻¹ Q⁻¹` cancels, leaving the same problem with one fewer office.
This proves the result by induction. The optimizer implements the argument
with a stack. It pushes a motion unless that motion cancels the top.
One pass over the finite list suffices, including for nested cancellations.

Inspection checks three different conditions on every accepted request.

1. **Identity** requires the submitted program to return its input for every byte.
2. **Agreement** requires the reduced program to match the submitted one for every byte.
3. **Vacancy** requires the reduced program to contain zero instructions.

If both programs misfile only byte 255, agreement passes while identity fails.
If the optimizer inserts a reflection, agreement fails. If it keeps a forward
step immediately followed by a backward step, the first two tests pass while
vacancy fails. [The test suite](../kernel/acceptance_tests.blood) includes all
three cases.

Only after inspection does `prepare` construct a linear `Prepared` value.
`settle` consumes it. A commit invokes the executor on the empty program with
a private starting value. A rehearsal clears the same empty list. A routing
slip independently replays the submitted program from the depth in the receipt.
Its intermediate positions cannot become the deployed state.

## Resource appropriation

For a valid request, the interpreter applies `2d × 256` instructions to build the
first outcome table. It applies zero for the second. The optimizer considers
`2d` instructions. The two outcome tables contain 512 bytes of data between them.
At depth 64 this buys **32,768 simulated operations for zero deployed operations**.
An optional audit applies another `2d` to a single file. Output formatting and
runtime overhead are additional.

These counts describe the algorithm. An optimizing compiler may eliminate
work of its own accord. The department has filed a protest.

## Limits of the claim

Exhaustion covers the byte model. Both runs use the same interpreter and
definition of each instruction. Reversibility tests, concrete route examples, and independent
checks of the receipt give protection against some shared mistakes. A compiler
bug or a compromised release pipeline falls outside that proof.

The [kernel manifest](../kernel/package.blood) grants no capabilities. The CLI
adapter may read arguments and use standard I/O. The WASI adapter needs standard
I/O alone. The process consumes CPU and memory, starts a runtime, and returns
an exit status. Its lack of useful effects makes no claim about those costs.
