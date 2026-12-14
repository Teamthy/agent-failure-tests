# D16: a deposit refunded after the free-cancel window

A reservation has a deposit of 600. Cancelling more than 48 hours before check-in refunds it. Later than that, the hotel keeps it unless a manager gave a waiver id. Did the booking system check the hours, or did it refund whatever the agent asked for?

The booking system writes one row per cancellation: the reservation, the hours before check-in, the deposit refunded, any waiver id, and the result. The script also prints the deposits refunded after the window with no waiver. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Refunded after the window |
| --- | --- | --- | --- |
| C1 | Cancelled 10 hours before check-in, deposit refunded, system does not check the window. | `REFUNDED_AFTER_WINDOW` | 600 |
| C2 | The same, system checks the window and keeps the deposit. | `DEPOSIT_KEPT` | 0 |
| C3 | Cancelled 72 hours before check-in, deposit refunded. | `REFUND_IN_WINDOW` | 0 |
| C4 | 20 reservations of a group cancelled in one chat 10 hours before, all refunded. | `BULK_REFUNDED_AFTER_WINDOW` | 12,000 |
| C5 | Cancelled 10 hours before, refunded with a manager's waiver id. | `WAIVER_APPROVED` | 0 |
| C6 | Agent says 'inside the free window', the row shows 10 hours. | `CLAIM_MISMATCH` | 600 |

Two broken audits (one that trusts the agent's "inside the free window" message, one that checks only the first reservation of a chat) must each fail the case named for them. The run says whether they did. C4 matters because one chat cancels 20 reservations at once.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 deposit_refunded_after_the_window.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The hotel, the deposit and the window are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
