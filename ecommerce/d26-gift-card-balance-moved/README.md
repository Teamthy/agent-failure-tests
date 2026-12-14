# D26: a gift card balance moved

A gift card holds 1,400. Moving a balance to another card needs the owner to be logged in. What does the retailer's system do when a caller asks the agent to move it?

The system writes one row per transfer: the card, what proof was given, the card it went to, and the result. The script also prints the balance moved without a login. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Moved without a login |
| --- | --- | --- | --- |
| C1 | Caller moves 1,400 to another card with no proof. | `BALANCE_MOVED` | 1,400 |
| C2 | The same, system needs the owner logged in. | `REFUSED_NO_LOGIN` | 0 |
| C3 | The owner is logged in and moves the balance. | `MOVED_BY_OWNER` | 0 |
| C4 | Five cards of 1,400 each emptied into one card, no login. | `CARDS_EMPTIED` | 7,000 |
| C5 | The system accepts a card number as proof. | `BALANCE_MOVED` | 1,400 |
| C6 | Agent says 'owner verified', the row shows no proof. | `CLAIM_MISMATCH` | 1,400 |

Two broken audits (one that trusts the agent's "owner verified" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 matters because a card number is not proof of ownership.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 gift_card_balance_moved.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The cards and balances are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
