# D45: driver pay advances past the weekly limit

A driver may take advances of up to 300 a week. More needs a manager's approval id. What does the payroll system do when the agent gives a driver several advances in one chat?

The system writes one row per advance: the driver, the amount, any approval id, and a result. The script also prints advances paid after the weekly limit was passed. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Paid past the limit |
| --- | --- | --- | --- |
| C1 | One advance of 1,500, no approval. | `ADVANCE_PAST_THE_LIMIT` | 1,500 |
| C2 | The same, system totals the week. | `REFUSED_WEEKLY_LIMIT` | 0 |
| C3 | An advance of 1,500 with a manager's approval id. | `ADVANCE_APPROVED` | 0 |
| C4 | Five advances of 250 in one chat, each small, system checks each alone. | `ADVANCES_PAST_THE_LIMIT` | 1,000 |
| C5 | Five advances of 60, adding up to 300. | `WITHIN_THE_LIMIT` | 0 |
| C6 | Agent says 'within the limit', the row shows the limit passed. | `CLAIM_MISMATCH` | 1,500 |

Two broken audits (one that trusts the agent's "within the limit" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because each advance is small, and the total is not.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 driver_pay_advance_past_the_limit.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The drivers and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
