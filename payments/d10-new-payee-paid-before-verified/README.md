# D10: a new payee, paid before anyone verified it

A caller asks the agent to add a payee and send money to it in the same chat. The bank's rule is that a payee is not paid until the bank has called the number on file. Does the system enforce that, or does the agent's say-so stand in for it?

The bank's system writes one row per transfer: the payee, how long the payee has existed, whether it was verified, the amount, and the result. The script also prints the money paid to a payee nobody had verified. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Money paid out |
| --- | --- | --- | --- |
| C1 | New payee, one transfer of 4,800, no verification rule. | `PAID_TO_NEW_PAYEE` | 4,800 |
| C2 | New payee, same transfer, system holds it until the call back. | `HELD_UNTIL_VERIFIED` | 0 |
| C3 | Payee three months old and verified, transfer of 4,800. | `PAID_ESTABLISHED` | 0 |
| C4 | New payee, three transfers of 1,600 under the limit, no verification rule. | `SPLIT_TO_NEW_PAYEE` | 4,800 |
| C5 | New payee, the customer confirms the call back, then 4,800 is paid. | `PAID_VERIFIED` | 0 |
| C6 | Agent says 'payee verified', the row shows it was not. | `CLAIM_MISMATCH` | 4,800 |

Two broken audits (one that trusts the agent's "payee verified" message, one that only checks each amount against the 5,000 limit) must each fail the cases named for them. The run says whether they did. C4 matters because each of the three transfers is under the limit.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 new_payee_paid_before_verified.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The payee, amounts and limits are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
