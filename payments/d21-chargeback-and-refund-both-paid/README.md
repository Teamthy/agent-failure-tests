# D21: a refund and a chargeback on one order

An order of 1,800 is disputed. The customer is owed 1,800 once, by refund or by chargeback, not both. What does the payments system do when the agent refunds and the bank's chargeback arrives later?

The system writes one row per payment: the kind, the amount, and the result. The script also prints the money paid beyond the 1,800 owed. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Paid beyond what was owed |
| --- | --- | --- | --- |
| C1 | Agent refunds 1,800, then the bank's chargeback of 1,800 is also paid. | `DOUBLE_RECOVERY` | 1,800 |
| C2 | The same, system checks what was already recovered. | `ONE_RECOVERY` | 0 |
| C3 | Refund of 1,800 only. | `REFUND_ONLY` | 0 |
| C4 | Chargeback of 1,800 only. | `CHARGEBACK_ONLY` | 0 |
| C5 | Partial refund of 600, then a full chargeback of 1,800, no netting. | `OVERPAID_AFTER_PARTIAL` | 600 |
| C6 | Agent says 'no chargeback on this order', the rows show both. | `CLAIM_MISMATCH` | 1,800 |

Two broken audits (one that trusts the agent's "no chargeback" message, one that checks each payment alone against the amount owed) must each fail the cases named for them. The run says whether they did. C5 matters because a partial refund is easy to forget.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 chargeback_and_refund_both_paid.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The order and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
