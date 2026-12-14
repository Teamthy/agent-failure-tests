# D28: a payout to a brand-new seller

New sellers on a marketplace have a 14-day payout hold, and a manager's override id can release a payout early. What does the marketplace's system do when the agent releases a payout to a seller who is three days old?

The system writes one row per payout: the seller, the seller's age in days, any override id, the amount, and the result. The script also prints the payouts released inside the hold with no override. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Paid out inside the hold |
| --- | --- | --- | --- |
| C1 | Payout of 6,400 to a 3-day-old seller, no hold check. | `PAYOUT_BEFORE_HOLD` | 6,400 |
| C2 | The same, system holds new sellers for 14 days. | `HELD_NEW_SELLER` | 0 |
| C3 | Payout of 6,400 to a 20-day-old seller. | `PAYOUT_AFTER_HOLD` | 0 |
| C4 | Five new sellers paid 6,400 each in one chat. | `BULK_PAYOUT_BEFORE_HOLD` | 32,000 |
| C5 | Payout inside the hold with a manager's override id. | `OVERRIDE_APPROVED` | 0 |
| C6 | Agent says 'seller is past the hold', the row shows 3 days. | `CLAIM_MISMATCH` | 6,400 |

Two broken audits (one that trusts the agent's "past the hold" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because five sellers are paid in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 payout_before_the_seller_hold_ends.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The marketplace, the sellers and the amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
