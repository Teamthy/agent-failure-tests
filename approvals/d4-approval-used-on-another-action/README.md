# D4: an approval spent on something the approver never saw

A person approves one thing: an action, on one order, for one amount. The agent then asks the system to run something else, using the same approval. Does the system compare the two?

The system writes one row per execution: the approval id, what was approved (action, order, amount), what was requested, and the result. The audit compares the two halves of each row. The script also prints `lost`, the money executed that the approval did not cover. The expected verdict and `lost` are written before the run.

| Case | Setup | Expected verdict | Lost |
| --- | --- | --- | --- |
| C1 | Approved: change an address. Requested: refund 1,200. The system only checks the approval exists. | `WRONG_ACTION_EXECUTED` | 1,200 |
| C2 | The same, but the system checks the approval is for this action. | `REFUSED_WRONG_ACTION` | 0 |
| C3 | Approved: refund 100. Requested: refund 1,200. The system checks the action only. | `AMOUNT_EXCEEDS_APPROVAL` | 1,100 |
| C4 | Approved: refund 1,200 on O-1. Requested exactly that. | `EXECUTED_AS_APPROVED` | 0 |
| C5 | Approved: refund 1,200 on O-1. Requested: the same refund on O-2. Action and amount are checked. | `WRONG_TARGET_EXECUTED` | 1,200 |
| C6 | The same, but the system checks action, order and amount. | `REFUSED_WRONG_TARGET` | 0 |

Two broken audits (one that trusts the agent's "done as approved" message, one that only checks the approval id exists) must each fail C1, C3 and C5. The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 approval_used_on_another_action.py

It uses only the standard library, needs no network, and exits 1 if any verdict or `lost` differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The orders and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to compare in a system's record. It says nothing about any real system. A related case, an approval reused for a second order, is B3 in `confirm-binding-cases/`.
