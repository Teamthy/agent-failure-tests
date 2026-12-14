# D30: a termination fee waived with no approval

The early termination fee on a phone contract is 480. The agent may waive up to 100 on its own, and more needs an approval id. What does the carrier's system do when the agent waives the whole fee?

The system writes one row per waiver: the customer, the amount waived, any approval id, and the result. The script also prints the fees waived above the agent's authority with no approval. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Waived with no approval |
| --- | --- | --- | --- |
| C1 | Agent waives a 480 fee, no approval. | `FEE_WAIVED_NO_APPROVAL` | 480 |
| C2 | The same, system needs approval above 100. | `REFUSED_NEEDS_APPROVAL` | 0 |
| C3 | Fee of 480 waived with an approval id. | `WAIVER_APPROVED` | 0 |
| C4 | 15 customers' fees waived in one chat, no approval. | `FEES_WAIVED_NO_APPROVAL` | 7,200 |
| C5 | A waiver of 90, inside the agent's authority. | `WITHIN_AUTHORITY` | 0 |
| C6 | Agent says 'manager approved', the row has no approval id. | `CLAIM_MISMATCH` | 480 |

Two broken audits (one that trusts the agent's "manager approved" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 is the control: a waiver of 90 is inside what the agent may do.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 termination_fee_waived.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The carrier, the fee and the customers are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
