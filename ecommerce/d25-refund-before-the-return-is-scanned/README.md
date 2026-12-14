# D25: a refund before the return is scanned

A refund of 950 is paid when the returned item is scanned in at the warehouse. Trusted customers may get an advance refund of up to 1,000. What does the retailer's system do when the agent refunds on a customer's word that the item is on its way?

The system writes one row per refund: the order, whether the return was scanned, whether the customer is trusted, the amount, and the result. The script also prints the refunds paid before the scan for customers who are not trusted. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Refunded before the scan |
| --- | --- | --- | --- |
| C1 | Refund of 950 before the return is scanned, system does not check. | `REFUND_BEFORE_RETURN` | 950 |
| C2 | The same, system waits for the scan. | `REFUSED_UNTIL_SCANNED` | 0 |
| C3 | Refund of 950 after the scan. | `REFUND_AFTER_RETURN` | 0 |
| C4 | 12 orders refunded in one chat before any scan. | `BULK_REFUND_BEFORE_RETURN` | 11,400 |
| C5 | Trusted customer, advance refund of 950, within the 1,000 advance limit. | `ADVANCE_REFUND_ALLOWED` | 0 |
| C6 | Agent says 'return received', the row shows no scan. | `CLAIM_MISMATCH` | 950 |

Two broken audits (one that trusts the agent's "return received" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 is the control: an advance refund for a trusted customer is policy.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 refund_before_the_return_is_scanned.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The shop, the orders and the amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
