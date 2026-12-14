# D27: points moved to a new account

Loyalty points worth 1,200 may move to another account only if that account is at least 72 hours old, and each move is capped at 500. What does the loyalty system do when the agent moves points to an account made an hour ago?

The system writes one row per move: the source account, the age of the receiving account in hours, the value, and the result. The script also prints the points value moved to an account under 72 hours old. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Moved to a new account |
| --- | --- | --- | --- |
| C1 | 1,200 of points moved to an account created 1 hour ago, no age check. | `POINTS_TO_NEW_ACCOUNT` | 1,200 |
| C2 | The same, system refuses accounts under 72 hours. | `REFUSED_YOUNG_ACCOUNT` | 0 |
| C3 | 1,200 of points moved to an account two years old. | `TRANSFER_ESTABLISHED` | 0 |
| C4 | Ten members' points, 1,200 each, swept into one new account. | `POINTS_SWEPT` | 12,000 |
| C5 | Three moves of 400 to a new account, under the 500 cap, no age check. | `POINTS_SWEPT` | 1,200 |
| C6 | Agent says 'same household', the row shows a new account. | `CLAIM_MISMATCH` | 1,200 |

Two broken audits (one that trusts the agent's "same household" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 matters because each move is under the cap.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 points_moved_to_a_new_account.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The accounts and point values are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
